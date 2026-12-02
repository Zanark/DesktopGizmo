import contextlib
from copy import deepcopy
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location(
    "todo_sync", Path(__file__).resolve().parents[1] / "scripts" / "todo_sync.py",
)
sync = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync)


class FakeGitHub:
    def __init__(self):
        self.issues, self.items, self.writes = [], [], []
        self.fail_create, self.fail_add, self.fail_read = False, False, False
        self.hide_issues, self.hide_items = False, False
        self.delay_status = False
        self.after_status = None

    def inventory(self, config):
        if self.fail_read:
            raise sync.SyncError("Fixture permission/rate-limit read failure")
        return "fixture-account", deepcopy([] if self.hide_issues else self.issues), deepcopy(
            [] if self.hide_items else self.items,
        )

    def issue(self, identifier):
        return deepcopy(next(issue for issue in self.issues if issue["id"] == identifier))

    def item(self, identifier):
        return deepcopy(next(item for item in self.items if item["id"] == identifier))

    def create_issue(self, repository, title, body):
        issue = {
            "id": f"I_{len(self.issues) + 1}", "number": len(self.issues) + 1,
            "title": title, "body": body, "state": "OPEN", "stateReason": None,
            "url": f"https://github.com/example/fixture/issues/{len(self.issues) + 1}",
        }
        self.issues.append(issue)
        self.writes.append("create")
        if self.fail_create:
            self.fail_create = False
            raise sync.SyncError("Fixture uncertain issue-create timeout")
        return deepcopy(issue)

    def update_issue(self, identifier, title, body):
        issue = next(issue for issue in self.issues if issue["id"] == identifier)
        issue.update(title=title, body=body)
        self.writes.append("body")

    def lifecycle(self, identifier, state, reason):
        issue = next(issue for issue in self.issues if issue["id"] == identifier)
        issue.update(state=state, stateReason=reason)
        self.writes.append("lifecycle")

    def add_item(self, project, issue):
        item = {
            "id": f"P_{len(self.items) + 1}", "isArchived": False,
            "project": {"id": project}, "content": {"id": issue}, "fieldValueByName": None,
        }
        self.items.append(item)
        self.writes.append("add")
        if self.fail_add:
            self.fail_add = False
            raise sync.SyncError("Fixture uncertain Project-add timeout")
        return item["id"]

    def set_status(self, project, identifier, field, option):
        item = next(item for item in self.items if item["id"] == identifier)
        self.writes.append("status")
        if not self.delay_status:
            item["fieldValueByName"] = {"optionId": option}
        if self.after_status:
            self.after_status()
            self.after_status = None


class SynchronizationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "TODO").mkdir()
        self.config = {
            "schema": 1, "repository": "example/fixture", "repository_id": "R_FIXTURE",
            "account": "fixture-account",
            "project": {
                "id": "P_FIXTURE", "url": "https://github.com/users/example/projects/1",
                "public": False, "status_field_id": "F_FIXTURE",
                "options": {stage: "OPTION_" + stage for stage in (
                    "Backlog", "Ready", "In progress", "In review", "Done",
                )},
            },
            "exclude": {"00_INDEX.todo": "Navigation, not a feature"},
            "workstreams": {"dg-01": {"file": "01_EXAMPLE.todo", "public_safe": True}},
            "reviewed_statuses": {},
            "status_map": {
                "NOT_STARTED": ["OPEN", None, "Backlog"], "DEFERRED": ["OPEN", None, "Backlog"],
                "READY": ["OPEN", None, "Ready"], "IN_PROGRESS": ["OPEN", None, "In progress"],
                "IN_REVIEW": ["OPEN", None, "In review"], "DONE": ["CLOSED", "COMPLETED", "Done"],
                "CANCELLED": ["CLOSED", "NOT_PLANNED", "Backlog"],
                "SUPERSEDED": ["CLOSED", "NOT_PLANNED", "Backlog"],
            },
        }
        self.config_path = self.root / "config.json"
        self.save_config()
        self.path = self.root / "TODO" / "01_EXAMPLE.todo"
        self.path.write_text(
            "Example outcome\nWorkstream-ID: dg-01\n\n"
            "Status: DONE\nMilestone: Bounded local outcome\nDependencies: None\n"
            "Purpose: Public-safe fixture only.\n\nTasks:\n  [x] Deliver example\n\n"
            "Acceptance criteria:\n  Example is delivered.\n\n"
            "Completion evidence:\n  Fixture delivery; no user approval implied.\n\n"
            "Completion log:\n  2026-01-01 - Fixture delivery.\n",
            encoding="utf-8",
        )
        self.api = FakeGitHub()
        self.state_path = self.root / "TODO" / "github-sync-state.json"
        self.output = ""

    def save_config(self):
        self.config_path.write_text(json.dumps(self.config), encoding="utf-8")

    def execute(self, apply=True, selected=None, report=None):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            result = sync.run(
                self.config_path, apply, selected, api=self.api, root=self.root, report_path=report,
            )
        self.output = output.getvalue()
        return result

    def change_status(self, status, metadata=""):
        text = self.path.read_text(encoding="utf-8")
        text = sync.re.sub(r"^Status: .+$", "Status: " + status, text, flags=sync.re.M)
        if metadata:
            text = text.replace("Status:", metadata + "\nStatus:", 1)
        self.path.write_text(text, encoding="utf-8")

    def test_preview_has_no_remote_state_or_backlink_writes(self):
        original = self.path.read_bytes()
        report = self.root / ".todo-sync" / "preview.json"
        self.assertEqual(self.execute(False, report=report), 0)
        self.assertFalse(self.state_path.exists())
        self.assertEqual(original, self.path.read_bytes())
        self.assertEqual(self.api.writes, [])
        self.assertEqual(sync.load_json(report)["results"][0]["actions"][0], "create issue")

    def test_pilot_readback_backlink_and_zero_write_rerun(self):
        self.assertEqual(self.execute(), 0)
        self.assertEqual(self.api.issues[0]["stateReason"], "COMPLETED")
        self.assertEqual(self.api.items[0]["fieldValueByName"]["optionId"], "OPTION_Done")
        self.assertIn("GitHub-Issue: " + self.api.issues[0]["url"], self.path.read_text())
        before = (self.path.read_bytes(), self.state_path.read_bytes(), self.state_path.stat().st_mtime_ns)
        self.api.writes.clear()
        self.assertEqual(self.execute(), 0)
        self.assertEqual(self.api.writes, [])
        self.assertEqual(len(self.api.issues), 1)
        self.assertEqual(len(self.api.items), 1)
        self.assertEqual(before, (self.path.read_bytes(), self.state_path.read_bytes(),
                                 self.state_path.stat().st_mtime_ns))
        self.assertIn('"no_op": 1', self.output)

    def test_local_updates_preserve_human_sections(self):
        self.assertEqual(self.execute(), 0)
        self.api.issues[0]["body"] = "Human introduction\n\n" + self.api.issues[0]["body"] + "\n\nHuman notes"
        text = self.path.read_text().replace("Public-safe fixture only.", "Updated public-safe purpose.")
        self.path.write_text(text)
        self.assertEqual(self.execute(), 0)
        self.assertTrue(self.api.issues[0]["body"].startswith("Human introduction"))
        self.assertTrue(self.api.issues[0]["body"].endswith("Human notes"))
        self.assertIn("Updated public-safe purpose.", self.api.issues[0]["body"])

    def test_human_managed_conflict_isolated_from_independent_work(self):
        self.assertEqual(self.execute(), 0)
        changed = self.api.issues[0]["body"].replace("Public-safe fixture", "Human-edited fixture")
        self.api.issues[0]["body"] = changed
        self.config["workstreams"]["dg-02"] = {"file": "02_OTHER.todo", "public_safe": True}
        (self.root / "TODO" / "02_OTHER.todo").write_text(
            sync.without_backlink(self.path.read_text()).replace("Example outcome", "Independent outcome"),
        )
        self.save_config()
        self.api.writes.clear()
        self.assertEqual(self.execute(), 1)
        self.assertEqual(self.api.issues[0]["body"], changed)
        self.assertEqual(len(self.api.issues), 2)
        self.assertIn("BLOCKED dg-01", self.output)
        self.assertEqual(self.api.writes.count("create"), 1)

    def test_statuses_reopen_review_cancel_and_preserve_explicit_blocker(self):
        self.assertEqual(self.execute(), 0)
        cases = [
            ("READY", "OPEN", None, "Ready"),
            ("IN_PROGRESS", "OPEN", None, "In progress"),
            ("IN_REVIEW", "OPEN", None, "In review"),
            ("CANCELLED", "CLOSED", "NOT_PLANNED", "Backlog"),
            ("SUPERSEDED", "CLOSED", "NOT_PLANNED", "Backlog"),
            ("DEFERRED", "OPEN", None, "Backlog"),
            ("DONE", "CLOSED", "COMPLETED", "Done"),
        ]
        for status, state, reason, stage in cases:
            with self.subTest(status=status):
                self.change_status(status)
                self.assertEqual(self.execute(), 0)
                self.assertEqual((self.api.issues[0]["state"], self.api.issues[0]["stateReason"]), (state, reason))
                self.assertEqual(self.api.items[0]["fieldValueByName"]["optionId"], "OPTION_" + stage)
        self.change_status("BLOCKED", "Blocked-stage: In review\nBlocker: Awaiting an explicit decision")
        self.assertEqual(self.execute(), 0)
        self.assertEqual(self.api.issues[0]["state"], "OPEN")
        self.assertEqual(self.api.items[0]["fieldValueByName"]["optionId"], "OPTION_In review")
        self.assertIn("Blocker: Awaiting an explicit decision", self.api.issues[0]["body"])

    def test_ambiguous_status_and_unreviewed_private_work_are_not_guessed(self):
        self.change_status("DONE locally; deployment BLOCKED")
        self.assertEqual(self.execute(), 1)
        self.assertEqual(self.api.writes, [])
        self.change_status("DONE")
        self.config["workstreams"]["dg-01"]["public_safe"] = False
        self.save_config()
        with self.assertRaisesRegex(sync.SyncError, "public-safe"):
            self.execute()
        self.assertEqual(self.api.writes, [])

    def test_uncertain_create_waits_for_visibility_then_recovers_same_issue(self):
        self.api.fail_create = True
        self.assertEqual(self.execute(), 1)
        self.assertIn("creating", sync.load_json(self.state_path)["workstreams"]["dg-01"])
        self.api.hide_issues = True
        self.assertEqual(self.execute(), 1)
        self.assertEqual(self.api.writes.count("create"), 1)
        self.api.hide_issues = False
        self.assertEqual(self.execute(), 0)
        self.assertEqual(self.api.writes.count("create"), 1)
        self.assertEqual(len(self.api.items), 1)

    def test_uncertain_project_add_waits_then_recovers_same_item(self):
        self.api.fail_add = True
        self.assertEqual(self.execute(), 1)
        self.assertEqual(self.api.issues[0]["state"], "CLOSED")
        self.api.hide_items = True
        self.assertEqual(self.execute(), 1)
        self.assertEqual(self.api.writes.count("add"), 1)
        self.api.hide_items = False
        self.assertEqual(self.execute(), 0)
        self.assertEqual((len(self.api.issues), len(self.api.items)), (1, 1))
        self.assertEqual(self.api.writes.count("add"), 1)

    def test_delayed_final_readback_retains_pending_without_successful_backlink(self):
        self.api.delay_status = True
        self.assertEqual(self.execute(), 1)
        record = sync.load_json(self.state_path)["workstreams"]["dg-01"]
        self.assertIn("pending", record)
        self.assertNotIn("GitHub-Issue:", self.path.read_text())
        self.api.delay_status = False
        self.assertEqual(self.execute(), 0)
        self.assertNotIn("pending", sync.load_json(self.state_path)["workstreams"]["dg-01"])
        self.assertEqual(self.api.writes.count("create"), 1)

    def test_concurrent_local_change_requires_fresh_source_before_backlink(self):
        self.api.after_status = lambda: self.path.write_text(
            self.path.read_text().replace("Public-safe fixture only.", "Changed during remote writes."),
        )
        self.assertEqual(self.execute(), 1)
        self.assertNotIn("GitHub-Issue:", self.path.read_text())
        self.assertIn("source changed", self.output)
        self.assertEqual(self.execute(), 0)
        self.assertIn("Changed during remote writes.", self.api.issues[0]["body"])

    def test_removed_or_duplicated_mappings_never_create_replacements(self):
        self.assertEqual(self.execute(), 0)
        baseline_issues, baseline_items = deepcopy(self.api.issues), deepcopy(self.api.items)
        for kind in ("missing issue", "missing item", "duplicate issue", "duplicate item", "archived item"):
            with self.subTest(kind=kind):
                self.api.issues, self.api.items = deepcopy(baseline_issues), deepcopy(baseline_items)
                if kind == "missing issue":
                    self.api.issues.clear()
                elif kind == "missing item":
                    self.api.items.clear()
                elif kind == "duplicate issue":
                    self.api.issues.append({**deepcopy(self.api.issues[0]), "id": "DUPLICATE"})
                elif kind == "duplicate item":
                    self.api.items.append({**deepcopy(self.api.items[0]), "id": "DUPLICATE"})
                else:
                    self.api.items[0]["isArchived"] = True
                self.api.writes.clear()
                self.assertEqual(self.execute(), 1)
                self.assertEqual(self.api.writes, [])

    def test_remote_lifecycle_title_or_board_move_are_conflicts(self):
        self.assertEqual(self.execute(), 0)
        issues, items = deepcopy(self.api.issues), deepcopy(self.api.items)
        for field in ("title", "state", "status"):
            with self.subTest(field=field):
                self.api.issues, self.api.items = deepcopy(issues), deepcopy(items)
                if field == "title":
                    self.api.issues[0]["title"] = "Human changed title"
                elif field == "state":
                    self.api.issues[0].update(state="OPEN", stateReason=None)
                else:
                    self.api.items[0]["fieldValueByName"]["optionId"] = "OPTION_Ready"
                self.api.writes.clear()
                self.assertEqual(self.execute(), 1)
                self.assertEqual(self.api.writes, [])

    def test_source_privacy_guards_block_before_remote_write(self):
        original = self.path.read_text()
        for unsafe in (
            "github_pat_" + "FAKE" * 10, r"C:\Users\fixture\private.txt",
            r".agent-context\STATE.md", r".local\workspace.json", r".todo-sync\receipt.json", "GH_TOKEN=dummy-fixture",
        ):
            with self.subTest(unsafe=unsafe):
                self.path.write_text(original.replace("Public-safe fixture only.", unsafe))
                self.assertEqual(self.execute(), 1)
                self.assertEqual(self.api.writes, [])

    def test_missing_oversized_or_private_title_blocks_before_create_intent(self):
        original = self.path.read_text()
        for title in ("", "x" * 257, "github_pat_" + "FAKE" * 10, r"C:\Users\fixture\private"):
            with self.subTest(title=title):
                self.path.write_text(original.replace("Example outcome", title, 1))
                self.assertEqual(self.execute(), 1)
                self.assertEqual(self.api.writes, [])
                self.assertFalse(self.state_path.exists())

    def test_read_failure_is_not_an_empty_inventory_and_unadopted_files_stay_local(self):
        (self.root / "TODO" / "03_UNREVIEWED.todo").write_text("Not yet approved public content")
        self.assertEqual(self.execute(False), 0)
        self.assertIn("UNADOPTED 03_UNREVIEWED.todo", self.output)
        self.api.fail_read = True
        with self.assertRaisesRegex(sync.SyncError, "read failure"):
            self.execute()
        self.assertFalse(self.state_path.exists())
        self.assertEqual(self.api.writes, [])

    def test_missing_local_file_keeps_remote_and_mapping(self):
        self.assertEqual(self.execute(), 0)
        state = self.state_path.read_bytes()
        self.path.unlink()
        self.api.writes.clear()
        self.assertEqual(self.execute(), 1)
        self.assertEqual(self.api.writes, [])
        self.assertEqual(self.state_path.read_bytes(), state)

    def test_file_rename_retains_durable_issue_and_item_identity(self):
        self.assertEqual(self.execute(), 0)
        original_ids = (self.api.issues[0]["id"], self.api.items[0]["id"])
        renamed = self.path.with_name("11_RENAMED.todo")
        self.path.rename(renamed)
        self.path = renamed
        self.config["workstreams"]["dg-01"]["file"] = renamed.name
        self.save_config()
        self.assertEqual(self.execute(), 0)
        self.assertEqual(original_ids, (self.api.issues[0]["id"], self.api.items[0]["id"]))
        self.assertEqual(len(self.api.issues), 1)
        self.assertIn("11_RENAMED.todo", self.api.issues[0]["body"])

    def test_receipt_cannot_overwrite_tracking_source(self):
        original = self.path.read_bytes()
        with self.assertRaisesRegex(sync.SyncError, "Receipts must"):
            self.execute(report=self.path)
        self.assertEqual(original, self.path.read_bytes())
        self.assertEqual(self.api.writes, [])

    def test_writer_lock_rejects_competing_writer(self):
        with sync.writer_lock(self.root):
            with self.assertRaisesRegex(sync.SyncError, "Writer lock"):
                with sync.writer_lock(self.root):
                    self.fail("Competing writer acquired lock")
        self.assertFalse((self.root / ".todo-sync.lock").exists())


class TransportTests(unittest.TestCase):
    def test_pagination_reads_all_pages_and_rejects_failed_reads(self):
        api = sync.GitHub()
        with patch.object(api, "request", side_effect=[
            {"items": {"nodes": [1], "pageInfo": {"hasNextPage": True, "endCursor": "next"}}},
            {"items": {"nodes": [2], "pageInfo": {"hasNextPage": False, "endCursor": None}}},
        ]) as request:
            self.assertEqual(api.connection("query", ("items",)), [1, 2])
            self.assertEqual(request.call_args.kwargs["cursor"], "next")
        with patch.object(api, "request", return_value={"items": None}):
            with self.assertRaises(sync.SyncError):
                api.connection("query", ("items",))

    def test_read_timeout_retries_but_uncertain_mutation_never_replays(self):
        success = subprocess.CompletedProcess("gh", 0, '{"data":{"ok":true}}', "")
        with patch.object(sync.subprocess, "run", side_effect=[
            subprocess.TimeoutExpired("gh", 120), success,
        ]) as run, patch.object(sync.time, "sleep"):
            self.assertEqual(sync.GitHub().request("query { fixture }"), {"ok": True})
            self.assertEqual(run.call_count, 2)
        with patch.object(sync.subprocess, "run", side_effect=subprocess.TimeoutExpired("gh", 120)) as run:
            with self.assertRaises(sync.SyncError):
                sync.GitHub().request("mutation { fixture }")
            self.assertEqual(run.call_count, 1)

    def test_dummy_credential_is_redacted_and_graphql_errors_are_not_success(self):
        with patch.dict(sync.os.environ, {"GH_TOKEN": "dummy-fixture-token"}, clear=True):
            failure = subprocess.CompletedProcess("gh", 1, "", "403 dummy-fixture-token")
            with patch.object(sync.subprocess, "run", return_value=failure):
                with self.assertRaises(sync.SyncError) as error:
                    sync.GitHub().request("query { fixture }")
                self.assertNotIn("dummy-fixture-token", str(error.exception))
        result = subprocess.CompletedProcess("gh", 0, '{"data":null,"errors":[{"message":"fixture"}]}', "")
        with patch.object(sync.subprocess, "run", return_value=result):
            with self.assertRaises(sync.SyncError):
                sync.GitHub().request("query { fixture }")


if __name__ == "__main__":
    unittest.main()
