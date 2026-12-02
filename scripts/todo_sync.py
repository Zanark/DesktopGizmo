"""Explicit local TODO -> GitHub issue -> Project synchronization; preview by default."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]
FIELDS = (
    "Status", "Milestone", "Dependencies", "Purpose", "Tasks",
    "Acceptance criteria", "Completion evidence", "Completion log",
)
ISSUE_FIELDS = "id number title body state stateReason url"
ITEM_FIELDS = """
id isArchived project { id } content { ... on Issue { id } }
fieldValueByName(name:"Status") {
  ... on ProjectV2ItemFieldSingleSelectValue { optionId }
}
"""


class SyncError(Exception):
    pass


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_json(path):
    with path.open(encoding="utf-8") as source:
        return json.load(source)


def write_atomic(path, text):
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=path.name + ".", suffix=".tmp", delete=False,
        ) as target:
            temporary = Path(target.name)
            target.write(text)
            target.flush()
            os.fsync(target.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def save_json(path, value):
    write_atomic(path, json.dumps(value, indent=2, ensure_ascii=True) + "\n")


@contextmanager
def writer_lock(root):
    path = root / ".todo-sync.lock"
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as error:
        raise SyncError("Writer lock exists; inspect its PID before manual recovery.") from error
    try:
        with os.fdopen(descriptor, "w") as target:
            target.write(str(os.getpid()))
        yield
    finally:
        path.unlink()


class GitHub:
    def request(self, query, **variables):
        mutation = query.lstrip().startswith("mutation")
        for attempt in range(3):
            try:
                result = subprocess.run(
                    ["gh", "api", "graphql", "--input", "-"],
                    input=json.dumps({"query": query, "variables": variables}),
                    capture_output=True, text=True, encoding="utf-8", timeout=120,
                )
            except subprocess.TimeoutExpired as error:
                if mutation or attempt == 2:
                    raise SyncError(
                        "GitHub timeout; reconcile a mutation's uncertain outcome before retrying."
                    ) from error
                time.sleep(attempt + 1)
                continue
            if result.returncode:
                message = result.stderr.strip()
                for key in ("GH_TOKEN", "TODO_SYNC_GITHUB_TOKEN"):
                    if os.environ.get(key):
                        message = message.replace(os.environ[key], "[redacted]")
                transient = any(word in message.lower() for word in (
                    "timeout", "timed out", "502", "503", "rate limit", "connection",
                ))
                if not mutation and transient and attempt < 2:
                    time.sleep(attempt + 1)
                    continue
                raise SyncError("GitHub request failed: " + message[:800])
            value = json.loads(result.stdout)
            if value.get("errors") or value.get("data") is None:
                raise SyncError("GraphQL errors or missing data; no empty baseline assumed.")
            return value["data"]
        raise SyncError("GitHub read retries exhausted.")

    def connection(self, query, route, **variables):
        nodes, seen, cursor = [], set(), None
        while True:
            value = self.request(query, cursor=cursor, **variables)
            for key in route:
                if value is None:
                    raise SyncError("Missing or inaccessible GitHub connection.")
                value = value[key]
            if value is None:
                raise SyncError("Missing GitHub connection.")
            nodes.extend(value["nodes"])
            page = value["pageInfo"]
            if not page["hasNextPage"]:
                return nodes
            cursor = page["endCursor"]
            if not cursor or cursor in seen:
                raise SyncError("Invalid GitHub pagination cursor.")
            seen.add(cursor)

    def inventory(self, config):
        owner, name = config["repository"].split("/")
        metadata = self.request("""
query($owner:String!,$name:String!,$project:ID!) {
  viewer { login }
  repository(owner:$owner,name:$name) { id nameWithOwner isPrivate viewerPermission }
  node(id:$project) { ... on ProjectV2 {
    id title url public viewerCanUpdate owner { ... on User { login } ... on Organization { login } }
    repositories(first:100) { nodes { id } pageInfo { hasNextPage } }
    fields(first:100) { nodes {
      ... on ProjectV2SingleSelectField { id name options { id name } }
    } pageInfo { hasNextPage } }
  } }
}""", owner=owner, name=name, project=config["project"]["id"])
        repo, project = metadata["repository"], metadata["node"]
        if metadata["viewer"]["login"].casefold() != config["account"].casefold():
            raise SyncError("Authenticated account differs from the reviewed account; no automatic switch.")
        if not repo or repo["id"] != config["repository_id"]:
            raise SyncError("Repository identity changed or is inaccessible.")
        if repo["nameWithOwner"] != config["repository"] or repo["isPrivate"]:
            raise SyncError("Repository rename/visibility needs reviewed configuration.")
        if (not project or project["public"] != config["project"]["public"]
                or project["owner"]["login"] != owner):
            raise SyncError("Project identity/owner/visibility needs review.")
        if not project["viewerCanUpdate"] or repo["viewerPermission"] not in ("WRITE", "MAINTAIN", "ADMIN"):
            raise SyncError("Issue/Project write permission unavailable.")
        if project["fields"]["pageInfo"]["hasNextPage"] or project["repositories"]["pageInfo"]["hasNextPage"]:
            raise SyncError("Project metadata exceeds bounded read; extend pagination before applying.")
        if config["repository_id"] not in [node["id"] for node in project["repositories"]["nodes"]]:
            raise SyncError("Configured Project is no longer linked to this repository.")
        status = [field for field in project["fields"]["nodes"]
                  if field.get("id") == config["project"]["status_field_id"]]
        if len(status) != 1 or status[0]["name"] != "Status":
            raise SyncError("Configured Status field missing or renamed.")
        options = {option["id"]: option["name"] for option in status[0]["options"]}
        for stage, identifier in config["project"]["options"].items():
            if options.get(identifier) != config["project"]["option_names"][stage]:
                raise SyncError("Status option changed: " + stage)
        issues = self.connection("""
query($owner:String!,$name:String!,$cursor:String) {
 repository(owner:$owner,name:$name) {
   issues(first:100,after:$cursor,states:[OPEN,CLOSED]) {
     nodes { """ + ISSUE_FIELDS + """ } pageInfo { hasNextPage endCursor }
   }
 }
}""", ("repository", "issues"), owner=owner, name=name)
        items = self.connection("""
query($project:ID!,$cursor:String) { node(id:$project) { ... on ProjectV2 {
 items(first:100,after:$cursor) { nodes { """ + ITEM_FIELDS + """ }
 pageInfo { hasNextPage endCursor } }
} } }""", ("node", "items"), project=project["id"])
        return metadata["viewer"]["login"], issues, items

    def issue(self, identifier):
        value = self.request(
            "query($id:ID!) { node(id:$id) { ... on Issue { " + ISSUE_FIELDS + " } } }",
            id=identifier,
        )["node"]
        if not value:
            raise SyncError("Mapped issue disappeared or became inaccessible.")
        return value

    def item(self, identifier):
        value = self.request(
            "query($id:ID!) { node(id:$id) { ... on ProjectV2Item { " + ITEM_FIELDS + " } } }",
            id=identifier,
        )["node"]
        if not value:
            raise SyncError("Mapped Project item disappeared or became inaccessible.")
        return value

    def create_issue(self, repository, title, body):
        return self.request("""
mutation($repo:ID!,$title:String!,$body:String!) {
 createIssue(input:{repositoryId:$repo,title:$title,body:$body}) { issue {
""" + ISSUE_FIELDS + """ } } }""", repo=repository, title=title, body=body)["createIssue"]["issue"]

    def update_issue(self, issue, title, body):
        self.request("""
mutation($id:ID!,$title:String!,$body:String!) {
 updateIssue(input:{id:$id,title:$title,body:$body}) { issue { id } }
}""", id=issue, title=title, body=body)

    def lifecycle(self, issue, state, reason):
        self.request("""mutation($id:ID!,$state:IssueState!,$reason:IssueClosedStateReason) {
 updateIssue(input:{id:$id,stateInput:{value:$state,stateReason:$reason}}) { issue { id } }
}""", id=issue, state=state, reason=reason)

    def add_item(self, project, issue):
        return self.request("""mutation($project:ID!,$issue:ID!) {
 addProjectV2ItemById(input:{projectId:$project,contentId:$issue}) { item { id } }
}""", project=project, issue=issue)["addProjectV2ItemById"]["item"]["id"]

    def set_status(self, project, item, field, option):
        self.request("""mutation($project:ID!,$item:ID!,$field:ID!,$option:String!) {
 updateProjectV2ItemFieldValue(input:{
 projectId:$project,itemId:$item,fieldId:$field,value:{singleSelectOptionId:$option}
 }) { projectV2Item { id } }
}""", project=project, item=item, field=field, option=option)


def markers(identifier, config):
    identity = f"todo-sync:{config['repository_id']}:{identifier}"
    return f"<!-- {identity}:begin -->", f"<!-- {identity}:end -->"


def managed_section(body, identifier, config):
    begin, end = markers(identifier, config)
    if body.count(begin) != 1 or body.count(end) != 1:
        raise SyncError("Managed issue markers missing or duplicated.")
    start = body.index(begin)
    if body.index(end) < start:
        raise SyncError("Managed issue markers out of order.")
    return body[start:body.index(end) + len(end)]


def without_backlink(text):
    return re.sub(r"^(Workstream-ID|GitHub-Issue):[^\n]*\n", "", text, flags=re.M)


def check_public_text(text):
    if re.search(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})", text):
        raise SyncError("Token-shaped content blocked; review without publishing it.")
    if re.search(r"(?<!\w)(?:[A-Za-z]:[\\/]|\\\\[^\\\s]+\\)", text):
        raise SyncError("Absolute filesystem path blocked; author an explicit public-safe projection.")
    if re.search(r"\.(?:agent-context|local|todo-sync)[\\/]", text, re.I):
        raise SyncError("Private workspace/context reference blocked.")
    if re.search(r"\b(?:GH_TOKEN|TODO_SYNC_GITHUB_TOKEN|PASSWORD|SECRET)\s*[:=]\s*\S+", text, re.I):
        raise SyncError("Credential-shaped assignment blocked.")
    if len(text) > 60000:
        raise SyncError("Managed body exceeds safe GitHub size.")


def workstream_path(root, filename):
    if Path(filename).name != filename or not re.fullmatch(r"\d{2}_[A-Z0-9_]+\.todo", filename):
        raise SyncError("Invalid workstream filename.")
    path = root / "TODO" / filename
    if path.resolve().parent != (root / "TODO").resolve() or not path.resolve().is_relative_to(root.resolve()):
        raise SyncError("Workstream path escapes this repository.")
    return path


def parse_workstream(path, identifier, config):
    text = path.read_text(encoding="utf-8")
    identities = re.findall(r"^Workstream-ID: (.+)$", text, re.M)
    if identities and identities != [identifier]:
        raise SyncError("Local stable identity mismatch: " + path.name)
    clean = without_backlink(text)
    headings = list(re.finditer(
        r"^(" + "|".join(re.escape(field) for field in FIELDS) + r"):[ \t]*(.*)$",
        clean, re.M,
    ))
    if [match[1] for match in headings] != list(FIELDS):
        raise SyncError("All eight fields must occur once, in contract order: " + path.name)
    values = {}
    for index, match in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(clean)
        values[match[1]] = (match[2] + "\n" + clean[match.end():end]).strip()
        if not values[match[1]]:
            raise SyncError("Empty required field: " + match[1])
    status_text = values["Status"]
    status = config["reviewed_statuses"].get(status_text, status_text)
    if status == "BLOCKED":
        stage = re.search(r"^Blocked-stage: (.+)$", text, re.M)
        blocker = re.search(r"^Blocker: (\S.*)$", text, re.M)
        if not stage or not blocker or stage[1] not in ("Backlog", "Ready", "In progress", "In review"):
            raise SyncError("BLOCKED needs explicit Blocked-stage and Blocker metadata before Status.")
        state, reason, stage = "OPEN", None, stage[1]
    elif status in config["status_map"]:
        state, reason, stage = config["status_map"][status]
    else:
        raise SyncError("Unreviewed exact Status value: " + status_text)
    title_lines = clean[:headings[0].start()].strip().splitlines()
    if not title_lines or re.match(r"^(?:Blocked-stage|Blocker):", title_lines[0]):
        raise SyncError("Missing workstream title before metadata/Status: " + path.name)
    title = f"[{identifier}] {title_lines[0]}"
    if len(title) > 256:
        raise SyncError("Issue title exceeds 256 characters: " + path.name)
    begin, end = markers(identifier, config)
    sections = [
        begin, f"Local source: `TODO/{path.name}`. Repository: https://github.com/{config['repository']}.",
        "The reviewed local workstream owns this section; human notes belong outside its markers. "
        "Local tracking sources are not published until a separately authorized commit/push. "
        "Historical dates below are source evidence, not backdated GitHub metadata. "
        "Completion does not by itself establish user approval or deployment.",
    ]
    sections.extend(f"### {field}\n{values[field]}" for field in FIELDS)
    if status == "BLOCKED":
        sections.append(f"Blocked stage: {stage}\nBlocker: {blocker[1]}")
    sections.append(end)
    body = "\n\n".join(sections)
    check_public_text(title + "\n" + body)
    return {
        "title": title, "body": body, "managed": digest(body),
        "lifecycle": [state, reason], "status": config["project"]["options"][stage],
        "stage": stage, "source_hash": digest(clean),
    }


def snapshot(issue, item, identifier, config):
    return {
        "title": issue["title"],
        "managed": digest(managed_section(issue["body"], identifier, config)),
        "lifecycle": [issue["state"], issue["stateReason"] if issue["state"] == "CLOSED" else None],
        "status": item["fieldValueByName"]["optionId"] if item and item["fieldValueByName"] else None,
    }


def desired_snapshot(work):
    return {key: work[key] for key in ("title", "managed", "lifecycle", "status")}


def check_conflicts(current, record):
    baseline = record.get("baseline")
    if baseline is None:
        raise SyncError("No verified baseline; explicit reconciliation required.")
    pending = record.get("pending", {})
    for key, value in current.items():
        if value != baseline[key] and value != pending.get(key, baseline[key]):
            raise SyncError("Remote human edit conflicts with managed " + key + ".")


def assert_source(path, work):
    if digest(without_backlink(path.read_text(encoding="utf-8"))) != work["source_hash"]:
        raise SyncError("Local source changed during synchronization; rerun from its new contents.")


def write_backlink(path, identifier, url, work):
    assert_source(path, work)
    text = path.read_text(encoding="utf-8")
    for key, value in (("Workstream-ID", identifier), ("GitHub-Issue", url)):
        matches = re.findall(rf"^{key}: (.+)$", text, re.M)
        if matches and matches != [value]:
            raise SyncError("Conflicting local " + key + ".")
    clean = without_backlink(text)
    first, rest = clean.split("\n", 1)
    write_atomic(path, first + f"\nWorkstream-ID: {identifier}\nGitHub-Issue: {url}\n" + rest)
    updated = path.read_text(encoding="utf-8")
    if (re.findall(r"^GitHub-Issue: (.+)$", updated, re.M) != [url]
            or re.findall(r"^Workstream-ID: (.+)$", updated, re.M) != [identifier]):
        raise SyncError("Persistent local backlink verification failed.")
    assert_source(path, work)


def find_issue(issues, identifier, record, config):
    begin, _ = markers(identifier, config)
    matches = [issue for issue in issues if begin in (issue["body"] or "")]
    if len(matches) > 1:
        raise SyncError("Duplicate stable issue identity; reconcile without deleting.")
    if record.get("issue_id"):
        if len(matches) != 1 or matches[0]["id"] != record["issue_id"]:
            raise SyncError("Mapped issue/marker disappeared or changed; no replacement created.")
    elif matches and not record.get("creating"):
        raise SyncError("Unmapped stable marker exists; explicit adoption required.")
    return matches[0] if matches else None


def validate_item(item, issue, config):
    if (item["isArchived"] or not item.get("content") or item["content"].get("id") != issue["id"]
            or item["project"]["id"] != config["project"]["id"]):
        raise SyncError("Project membership changed or item was archived.")


def find_item(items, issue, record, config):
    matches = [item for item in items if item.get("content") and item["content"].get("id") == issue["id"]]
    if len(matches) > 1:
        raise SyncError("Duplicate Project membership.")
    item = matches[0] if matches else None
    if record.get("item_id") and (not item or item["id"] != record["item_id"]):
        raise SyncError("Mapped Project item removed/changed; no replacement created.")
    if item:
        validate_item(item, issue, config)
    return item


def plan(identifier, work, issue, item, record, path, config):
    assert_source(path, work)
    local_text = path.read_text(encoding="utf-8")
    links = re.findall(r"^GitHub-Issue: (.+)$", local_text, re.M)
    if not issue:
        if links:
            raise SyncError("Local backlink has no discovered mapped issue; reconcile before creating.")
        if record.get("creating"):
            raise SyncError("Uncertain issue create not visible yet; inspect before retrying.")
        actions = ["create issue", "add Project item", "set " + work["stage"],
                   "close/" + work["lifecycle"][1] if work["lifecycle"][0] == "CLOSED" else "keep open"]
    else:
        current = snapshot(issue, item, identifier, config)
        if record.get("creating") and not record.get("baseline"):
            expected = record["creating"]
            if current["title"] != expected["title"] or current["managed"] != expected["managed"]:
                raise SyncError("Recovered create differs from saved intent.")
            if current["lifecycle"] != ["OPEN", None]:
                raise SyncError("Recovered new issue has unexpected lifecycle.")
        else:
            check_conflicts(current, record)
        target = desired_snapshot(work)
        actions = ["update " + key for key in target if current[key] != target[key]]
        if not item:
            if record.get("adding_item"):
                raise SyncError("Uncertain Project add not visible yet; inspect before retrying.")
            actions.append("add Project item")
    if issue:
        if links and links != [issue["url"]]:
            raise SyncError("Conflicting local backlink.")
        if not links or re.findall(r"^Workstream-ID: (.+)$", local_text, re.M) != [identifier]:
            actions.append("write backlink")
    else:
        actions.append("write backlink")
    return actions


def synchronize(api, config, state, persist, identifier, path, work, issue, item, issues, items):
    record = state["workstreams"].setdefault(identifier, {})
    if issue:
        issue = api.issue(issue["id"])
        item = api.item(item["id"]) if item else None
        if item:
            validate_item(item, issue, config)
        actions = plan(identifier, work, issue, item, record, path, config)
    else:
        actions = ["create"]
        assert_source(path, work)
        record["creating"] = {"title": work["title"], "managed": work["managed"]}
        persist()
        issue = api.create_issue(config["repository_id"], work["title"], work["body"])
        issues.append(issue)
    if actions:
        if not record.get("baseline"):
            record["baseline"] = snapshot(issue, item, identifier, config)
        record.update(issue_id=issue["id"], number=issue["number"], url=issue["url"])
        record.pop("creating", None)
        record["pending"] = desired_snapshot(work)
        persist()
        current = snapshot(issue, item, identifier, config)
        if current["title"] != work["title"] or current["managed"] != work["managed"]:
            old = managed_section(issue["body"], identifier, config)
            body = issue["body"].replace(old, work["body"], 1)
            api.update_issue(issue["id"], work["title"], body)
        if current["lifecycle"] != work["lifecycle"]:
            api.lifecycle(issue["id"], *work["lifecycle"])
        if not item:
            record["adding_item"] = True
            persist()
            item_id = api.add_item(config["project"]["id"], issue["id"])
            record["item_id"] = item_id
            record.pop("adding_item", None)
            persist()
            item = api.item(item_id)
            items.append(item)
        else:
            record["item_id"] = item["id"]
            record.pop("adding_item", None)
            persist()
        if item["fieldValueByName"] is None or item["fieldValueByName"]["optionId"] != work["status"]:
            api.set_status(config["project"]["id"], item["id"],
                           config["project"]["status_field_id"], work["status"])
    verified_issue, verified_item = api.issue(issue["id"]), api.item(item["id"])
    validate_item(verified_item, verified_issue, config)
    actual = snapshot(verified_issue, verified_item, identifier, config)
    if actual != desired_snapshot(work):
        raise SyncError("Read-back differs; preserve pending intent and rerun after visibility settles.")
    write_backlink(path, identifier, verified_issue["url"], work)
    record["baseline"] = actual
    record.pop("pending", None)
    persist()
    return verified_issue, verified_item


def validate_config(config, root):
    if config["schema"] != 1 or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", config["repository"]):
        raise SyncError("Unsupported configuration or repository identity.")
    names = [entry["file"] for entry in config["workstreams"].values()]
    if len(names) != len(set(names)) or set(names) & set(config["exclude"]):
        raise SyncError("Duplicate or excluded configured workstream.")
    for identifier, entry in config["workstreams"].items():
        if not re.fullmatch(r"dg-\d{2}", identifier) or entry["public_safe"] is not True:
            raise SyncError("Stable dg-NN identity and explicit public-safe review required.")
        workstream_path(root, entry["file"])
    stages = {"Backlog", "Ready", "In progress", "In review", "Done"}
    if set(config["project"]["options"]) != stages:
        raise SyncError("All five Project stage mappings required.")
    expected = {
        "NOT_STARTED": ["OPEN", None, "Backlog"], "DEFERRED": ["OPEN", None, "Backlog"],
        "READY": ["OPEN", None, "Ready"], "IN_PROGRESS": ["OPEN", None, "In progress"],
        "IN_REVIEW": ["OPEN", None, "In review"], "DONE": ["CLOSED", "COMPLETED", "Done"],
        "CANCELLED": ["CLOSED", "NOT_PLANNED", "Backlog"],
        "SUPERSEDED": ["CLOSED", "NOT_PLANNED", "Backlog"],
    }
    if config["status_map"] != expected:
        raise SyncError("Lifecycle mapping changed; review runtime and tests before adoption.")


def run(config_path, apply=False, selected=None, api=None, root=ROOT, report_path=None):
    if report_path and (
        report_path.suffix != ".json"
        or not report_path.resolve().is_relative_to((root / ".todo-sync").resolve())
    ):
        raise SyncError("Receipts must be JSON files inside this repository's ignored .todo-sync directory.")
    config = load_json(config_path)
    validate_config(config, root)
    selected = list(config["workstreams"]) if selected is None else selected
    if not selected or len(selected) != len(set(selected)) or set(selected) - set(config["workstreams"]):
        raise SyncError("Unknown, empty or duplicate selected workstream.")
    state_path = root / "TODO" / "github-sync-state.json"
    state = load_json(state_path) if state_path.exists() else {
        "schema": 1, "repository_id": config["repository_id"],
        "project_id": config["project"]["id"], "workstreams": {},
    }
    if (state["schema"] != 1 or state["repository_id"] != config["repository_id"]
            or state["project_id"] != config["project"]["id"]):
        raise SyncError("Mapping identity mismatch.")
    api = api or GitHub()
    viewer, issues, items = api.inventory(config)
    print(f"{'APPLY' if apply else 'PREVIEW'} {config['repository']} as {viewer}; {config['project']['url']}")
    print(f"Inventory: {len(issues)} issues, {len(items)} Project items; {len(selected)} selected.")
    unadopted = sorted(path.name for path in (root / "TODO").glob("*.todo")
                       if path.name not in set(entry["file"] for entry in config["workstreams"].values())
                       and path.name not in config["exclude"])
    orphaned = sorted(set(state["workstreams"]) - set(config["workstreams"]))
    for name, why in config["exclude"].items():
        print(f"EXCLUDED {name}: {why}")
    for name in unadopted:
        print(f"UNADOPTED {name}: public-content and exact-status review required; no writes.")
    for identifier in orphaned:
        print(f"ORPHANED {identifier}: mapping retained; no remote deletion.")
    counts = {"created": 0, "reused": 0, "open": 0, "closed": 0, "verified": 0, "no_op": 0}
    results, errors = [], 0
    for identifier in selected:
        entry = config["workstreams"][identifier]
        result = {"id": identifier, "file": "TODO/" + entry["file"]}
        try:
            path = workstream_path(root, entry["file"])
            work = parse_workstream(path, identifier, config)
            record = state["workstreams"].get(identifier, {})
            issue = find_issue(issues, identifier, record, config)
            item = find_item(items, issue, record, config) if issue else None
            actions = plan(identifier, work, issue, item, record, path, config)
            result.update(actions=actions, lifecycle=work["lifecycle"], stage=work["stage"])
            print(f"{identifier} {entry['file']}: {', '.join(actions) if actions else 'no-op'} "
                  f"-> {work['lifecycle']} / {work['stage']}")
            if apply:
                existed = bool(issue)
                issue, item = synchronize(
                    api, config, state, lambda: save_json(state_path, state),
                    identifier, path, work, issue, item, issues, items,
                )
                counts["reused" if existed else "created"] += 1
                counts["open" if issue["state"] == "OPEN" else "closed"] += 1
                counts["verified"] += 1
                counts["no_op"] += not actions
                result.update(verified=True, issue=issue["url"], issue_id=issue["id"], item_id=item["id"])
        except (SyncError, OSError, ValueError, KeyError) as error:
            errors += 1
            result["error"] = str(error)
            print(f"BLOCKED {identifier}: {error}", file=sys.stderr)
        results.append(result)
    report = {
        "schema": 1, "timestamp": datetime.now(timezone.utc).isoformat(),
        "mode": "apply" if apply else "preview", "repository": config["repository"],
        "project": config["project"]["url"], "inventory": {"issues": len(issues), "items": len(items)},
        "results": results, "counts": counts, "blocked": errors,
        "excluded": config["exclude"], "unadopted": unadopted, "orphaned": orphaned,
    }
    if report_path:
        save_json(report_path, report)
    print(json.dumps({"results": counts, "blocked": errors}, sort_keys=True))
    return 1 if errors else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "scripts" / "todo-sync.json")
    parser.add_argument("--apply", action="store_true", help="Allow issue/Project/backlink writes")
    parser.add_argument("--only", action="append", help="Stable workstream ID; repeat to select multiple")
    parser.add_argument("--report", type=Path, help="Optional credential-free JSON receipt")
    args = parser.parse_args()
    try:
        if args.apply:
            with writer_lock(ROOT):
                return run(args.config, True, args.only, report_path=args.report)
        return run(args.config, False, args.only, report_path=args.report)
    except (SyncError, OSError, ValueError, KeyError) as error:
        print(f"BLOCKED: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
