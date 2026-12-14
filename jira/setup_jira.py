"""
Load the project backlog (jira/backlog.json) into Jira Cloud.

Creates - idempotently, safe to re-run:
  * 9 WBS epics, 36 stories/tasks linked to their epic (parent), with
    user-story text, acceptance criteria, owner, WBS code, priority, labels
  * story points (board estimation field)
  * 4 sprints with goals, each issue placed in its sprint
  * 2 releases (fix versions): R1 - MVP (sprints 1-3), R2 - DevOps & Release (sprint 4)
  * optional: assignees, Done-transition of finished sprints, start of the current sprint

Credentials - .secrets/jira.env (git-ignored):
    JIRA_URL=https://<your-site>.atlassian.net
    JIRA_EMAIL=<atlassian account email>
    JIRA_API_TOKEN=<token from https://id.atlassian.com/manage-profile/security/api-tokens>
    JIRA_PROJECT_KEY=SCTG
    # optional - assign issues; n = order of "team" in backlog.json
    # (1 Shiven Kumar, 2 Suyash Pandey, 3 Vishal, 4 Vikas); members must already be in the Jira site
    MEMBER_1_EMAIL=
    MEMBER_2_EMAIL=
    MEMBER_3_EMAIL=
    MEMBER_4_EMAIL=

Usage
  python jira/setup_jira.py                      # create/update everything
  python jira/setup_jira.py --csv                # just write jira/jira-import.csv (no credentials needed)
  python jira/setup_jira.py --complete-sprints 1,2,3 --start-sprint 4
                                                 # mark work already delivered as Done, close
                                                 # those sprints, start the current sprint
"""
from __future__ import annotations

import argparse
import base64
import csv
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKLOG = json.loads((ROOT / "jira" / "backlog.json").read_text(encoding="utf-8"))
REF_LABEL = "ref-"          # every issue carries label ref-<backlog ref> for idempotency
RELEASES = {"R1 - MVP": [1, 2, 3], "R2 - DevOps & Release": [4]}


# ------------------------------------------------------------------------------ helpers
def load_env() -> dict:
    env_file = ROOT / ".secrets" / "jira.env"
    if not env_file.exists():
        env_file.parent.mkdir(exist_ok=True)
        env_file.write_text(
            "JIRA_URL=https://YOUR-SITE.atlassian.net\nJIRA_EMAIL=\nJIRA_API_TOKEN=\nJIRA_PROJECT_KEY=SCTG\n"
            "MEMBER_1_EMAIL=\nMEMBER_2_EMAIL=\nMEMBER_3_EMAIL=\nMEMBER_4_EMAIL=\n")
        sys.exit(f"Created {env_file} - fill it in and re-run.")
    cfg = {k.strip(): v.strip() for k, v in
           (l.split("=", 1) for l in env_file.read_text().splitlines() if "=" in l and not l.startswith("#"))}
    missing = [k for k in ("JIRA_URL", "JIRA_EMAIL", "JIRA_API_TOKEN", "JIRA_PROJECT_KEY")
               if not cfg.get(k) or "YOUR-SITE" in cfg.get(k, "")]
    if missing:
        sys.exit(f"Fill in {', '.join(missing)} in {env_file}")
    return cfg


class Jira:
    def __init__(self, url: str, email: str, token: str) -> None:
        self.url = url.rstrip("/")
        self.auth = "Basic " + base64.b64encode(f"{email}:{token}".encode()).decode()

    def call(self, method: str, path: str, body=None, ok=(200, 201, 204)):
        data = json.dumps(body).encode() if body is not None else None
        for attempt in range(5):
            req = urllib.request.Request(self.url + path, data=data, method=method)
            req.add_header("Authorization", self.auth)
            req.add_header("Accept", "application/json")
            if data is not None:
                req.add_header("Content-Type", "application/json")
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    raw = r.read()
                    return json.loads(raw) if raw else {}
            except urllib.error.HTTPError as e:
                if e.code == 429 and attempt < 4:          # rate limited
                    time.sleep(int(e.headers.get("Retry-After", "3")))
                    continue
                detail = e.read().decode("utf-8", "replace")[:800]
                raise RuntimeError(f"{method} {path} -> {e.code}: {detail}") from None
        raise RuntimeError(f"{method} {path}: retries exhausted")

    def get(self, path):
        return self.call("GET", path)

    def post(self, path, body):
        return self.call("POST", path, body)

    def put(self, path, body):
        return self.call("PUT", path, body)


def adf(issue: dict, epic_wbs: str, index: int) -> dict:
    """Atlassian Document Format description: story, acceptance criteria, metadata."""
    def para(text, bold_prefix=None):
        content = []
        if bold_prefix:
            content.append({"type": "text", "text": bold_prefix, "marks": [{"type": "strong"}]})
        content.append({"type": "text", "text": text})
        return {"type": "paragraph", "content": content}

    doc = [para(issue["story"])]
    if issue.get("acceptance"):
        doc.append({"type": "heading", "attrs": {"level": 3},
                    "content": [{"type": "text", "text": "Acceptance criteria"}]})
        doc.append({"type": "bulletList", "content": [
            {"type": "listItem", "content": [para(a)]} for a in issue["acceptance"]]})
    doc.append(para(f" {issue['owner']}   |   WBS: {epic_wbs}.{index}   |   Backlog ref: {issue['ref']}",
                    bold_prefix="Owner:"))
    return {"type": "doc", "version": 1, "content": doc}


def epic_adf(epic: dict) -> dict:
    return {"type": "doc", "version": 1, "content": [
        {"type": "paragraph", "content": [{"type": "text", "text": epic["description"]}]},
        {"type": "paragraph", "content": [{"type": "text", "text": f"WBS {epic['wbs']}", "marks": [{"type": "strong"}]}]}]}


def wbs_codes() -> dict:
    """ref -> WBS code like 3.2 (epic number . position within epic)."""
    codes, counters = {}, {}
    epics = {e["ref"]: e for e in BACKLOG["epics"]}
    for issue in BACKLOG["issues"]:
        counters[issue["epic"]] = counters.get(issue["epic"], 0) + 1
        codes[issue["ref"]] = (epics[issue["epic"]]["wbs"], counters[issue["epic"]])
    return codes


# ------------------------------------------------------------------------------ CSV
def write_csv() -> Path:
    out = ROOT / "jira" / "jira-import.csv"
    sprints = {s["id"]: s["name"] for s in BACKLOG["sprints"]}
    codes = wbs_codes()
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Issue Id", "Parent Id", "Issue Type", "Summary", "Description", "Priority",
                    "Story Points", "Sprint", "Labels", "Labels", "Labels", "Fix Version"])
        for i, e in enumerate(BACKLOG["epics"], start=1):
            w.writerow([i, "", "Epic", e["summary"], f"{e['description']}\n\nWBS {e['wbs']}", "High",
                        "", "", f"wbs-{e['wbs']}", REF_LABEL + e["ref"], "", ""])
        epic_ids = {e["ref"]: i for i, e in enumerate(BACKLOG["epics"], start=1)}
        for n, it in enumerate(BACKLOG["issues"], start=100):
            wbs, idx = codes[it["ref"]]
            desc = (it["story"] + "\n\nh3. Acceptance criteria\n" + "\n".join(f"* {a}" for a in it["acceptance"])
                    + f"\n\n*Owner:* {it['owner']} | WBS {wbs}.{idx} | ref {it['ref']}")
            release = next(r for r, sp in RELEASES.items() if it["sprint"] in sp)
            labels = it["labels"][:1] + [REF_LABEL + it["ref"], it["owner"].lower().replace(" ", "-")]
            w.writerow([n, epic_ids[it["epic"]], it["type"], it["summary"], desc, it["priority"],
                        it["points"], sprints[it["sprint"]], *labels, release])
    return out


# ------------------------------------------------------------------------------ Jira
def existing_refs(j: Jira, key: str) -> dict:
    refs, token = {}, None
    while True:
        q = {"jql": f"project = {key}", "fields": "labels,summary", "maxResults": "100"}
        if token:
            q["nextPageToken"] = token
        page = j.get("/rest/api/3/search/jql?" + urllib.parse.urlencode(q))
        for iss in page.get("issues", []):
            for lab in iss["fields"].get("labels", []):
                if lab.startswith(REF_LABEL):
                    refs[lab[len(REF_LABEL):]] = iss["key"]
        token = page.get("nextPageToken")
        if not token or page.get("isLast", True):
            return refs


def field_ids(j: Jira, key: str, type_id: str) -> dict:
    """name(lower) -> {id, required} for the create screen of an issue type."""
    out, start = {}, 0
    while True:
        page = j.get(f"/rest/api/3/issue/createmeta/{key}/issuetypes/{type_id}?startAt={start}&maxResults=100")
        for f in page.get("fields", page.get("values", [])):
            out[f["name"].lower()] = {"id": f["fieldId"], "required": f.get("required", False)}
        start += 100
        if start >= page.get("total", 0):
            return out


def setup(args) -> None:
    cfg = load_env()
    key = cfg["JIRA_PROJECT_KEY"].upper()
    j = Jira(cfg["JIRA_URL"], cfg["JIRA_EMAIL"], cfg["JIRA_API_TOKEN"])
    me = j.get("/rest/api/3/myself")
    print(f"[ok] authenticated as {me.get('displayName')}")

    project = j.get(f"/rest/api/3/project/{key}")
    print(f"[ok] project {key}: {project['name']} ({project.get('style', 'classic')})")

    type_meta = j.get(f"/rest/api/3/issue/createmeta/{key}/issuetypes?maxResults=50")
    types = {t["name"].lower(): t["id"] for t in type_meta.get("issueTypes", type_meta.get("values", []))}
    for needed in ("epic", "story", "task"):
        if needed not in types:
            sys.exit(f"Issue type '{needed}' missing in {key} - create a Scrum software project. Found: {list(types)}")
    meta = {t: field_ids(j, key, types[t]) for t in ("epic", "story", "task")}

    # Board (for sprints + estimation)
    boards = j.get(f"/rest/agile/1.0/board?projectKeyOrId={key}").get("values", [])
    board = next((b for b in boards if b.get("type") == "scrum"), boards[0] if boards else None)
    if not board:
        sys.exit("No board found for the project - create it as a Scrum project.")
    board_id = board["id"]
    print(f"[ok] board {board['name']} (id {board_id}, {board.get('type')})")

    # Releases / fix versions
    versions = {}
    if "fix versions" in meta["story"]:
        have = {v["name"]: v["id"] for v in j.get(f"/rest/api/3/project/{key}/versions")}
        for name in RELEASES:
            if name not in have:
                have[name] = j.post("/rest/api/3/version", {"name": name, "projectId": int(project["id"]),
                                    "description": "Sprints " + ", ".join(map(str, RELEASES[name]))})["id"]
        versions = have
        print(f"[ok] releases: {', '.join(RELEASES)}")
    else:
        print("[skip] Fix versions not on the create screen (enable 'Releases' in project features to use them)")

    # Assignees: MEMBER_<n>_EMAIL maps to the n-th member of backlog.json "team"
    accounts = {}
    for n, member in enumerate(BACKLOG["team"], start=1):
        email = cfg.get(f"MEMBER_{n}_EMAIL", "")
        if email:
            found = j.get("/rest/api/3/user/search?" + urllib.parse.urlencode({"query": email}))
            if found:
                accounts[member] = found[0]["accountId"]
            else:
                print(f"[warn] no Jira user for MEMBER_{n}_EMAIL ({member}) - invite them to the site first")

    refs = existing_refs(j, key)
    codes = wbs_codes()

    # Epics
    epic_keys = {}
    for e in BACKLOG["epics"]:
        if e["ref"] in refs:
            epic_keys[e["ref"]] = refs[e["ref"]]
            continue
        fields = {"project": {"key": key}, "issuetype": {"id": types["epic"]}, "summary": e["summary"],
                  "description": epic_adf(e), "labels": [REF_LABEL + e["ref"], f"wbs-{e['wbs']}"]}
        epic_name = meta["epic"].get("epic name")
        if epic_name:
            fields[epic_name["id"]] = e["summary"]
        epic_keys[e["ref"]] = j.post("/rest/api/3/issue", {"fields": fields})["key"]
        print(f"  + {epic_keys[e['ref']]}  [Epic] WBS {e['wbs']} {e['summary']}")

    # Stories / tasks
    issue_keys = {}
    for it in BACKLOG["issues"]:
        t = it["type"].lower()
        wbs, idx = codes[it["ref"]]
        if it["ref"] in refs:
            issue_keys[it["ref"]] = refs[it["ref"]]
            continue
        fields = {"project": {"key": key}, "issuetype": {"id": types[t]}, "summary": it["summary"],
                  "description": adf(it, wbs, idx), "parent": {"key": epic_keys[it["epic"]]},
                  "labels": it["labels"] + [REF_LABEL + it["ref"], it["owner"].lower().replace(" ", "-")]}
        if "priority" in meta[t]:
            fields["priority"] = {"name": it["priority"]}
        if versions and "fix versions" in meta[t]:
            release = next(r for r, sp in RELEASES.items() if it["sprint"] in sp)
            fields["fixVersions"] = [{"id": versions[release]}]
        if it["owner"] in accounts and "assignee" in meta[t]:
            fields["assignee"] = {"accountId": accounts[it["owner"]]}
        issue_keys[it["ref"]] = j.post("/rest/api/3/issue", {"fields": fields})["key"]
        print(f"  + {issue_keys[it['ref']]}  [{it['type']}] {it['points']} pts  {it['summary']}")

    # Story points through the board's estimation field (works for both project styles)
    for it in BACKLOG["issues"]:
        try:
            j.put(f"/rest/agile/1.0/issue/{issue_keys[it['ref']]}/estimation?boardId={board_id}",
                  {"value": str(it["points"])})
        except RuntimeError as exc:
            print(f"[warn] estimation for {issue_keys[it['ref']]}: {exc}")
            break
    print("[ok] story points set")

    # Record backlog ref -> Jira key (used for branch names / commit messages)
    keys_file = ROOT / "jira" / "issue-keys.json"
    keys_file.write_text(json.dumps({**epic_keys, **issue_keys}, indent=2) + "\n", encoding="utf-8")
    print(f"[ok] issue keys written to {keys_file.relative_to(ROOT)}")

    # Sprints
    have = {s["name"]: s for s in
            j.get(f"/rest/agile/1.0/board/{board_id}/sprint?maxResults=50").get("values", [])}
    sprint_ids = {}
    for s in BACKLOG["sprints"]:
        if s["name"] not in have:
            have[s["name"]] = j.post("/rest/agile/1.0/sprint",
                                     {"name": s["name"], "originBoardId": board_id, "goal": s["goal"]})
        sprint_ids[s["id"]] = have[s["name"]]["id"]
        if have[s["name"]].get("state") != "closed":
            members = [issue_keys[i["ref"]] for i in BACKLOG["issues"] if i["sprint"] == s["id"]]
            j.post(f"/rest/agile/1.0/sprint/{sprint_ids[s['id']]}/issue", {"issues": members})
    print(f"[ok] {len(sprint_ids)} sprints created and populated")

    # Optional: record work already delivered, start current sprint
    now = datetime.now(timezone.utc)
    for sid in args.complete_sprints:
        sprint = j.get(f"/rest/agile/1.0/sprint/{sprint_ids[sid]}")
        if sprint["state"] == "closed":
            continue
        for it in (i for i in BACKLOG["issues"] if i["sprint"] == sid):
            k = issue_keys[it["ref"]]
            done = [t for t in j.get(f"/rest/api/3/issue/{k}/transitions")["transitions"]
                    if t["to"]["statusCategory"]["key"] == "done"]
            if done:
                j.post(f"/rest/api/3/issue/{k}/transitions", {"transition": {"id": done[0]["id"]}})
        if sprint["state"] == "future":
            j.post(f"/rest/agile/1.0/sprint/{sprint_ids[sid]}",
                   {"state": "active", "startDate": now.isoformat(), "endDate": (now + timedelta(hours=1)).isoformat()})
        j.post(f"/rest/agile/1.0/sprint/{sprint_ids[sid]}", {"state": "closed"})
        print(f"[ok] sprint {sid}: issues Done, sprint closed")
    if args.start_sprint:
        sprint = j.get(f"/rest/agile/1.0/sprint/{sprint_ids[args.start_sprint]}")
        if sprint["state"] == "future":
            end = datetime(2026, 12, 16, 18, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
            j.post(f"/rest/agile/1.0/sprint/{sprint_ids[args.start_sprint]}",
                   {"state": "active", "startDate": now.isoformat(), "endDate": end.isoformat()})
        print(f"[ok] sprint {args.start_sprint} is active")

    print(f"\nDone: {cfg['JIRA_URL'].rstrip('/')}/jira/software/projects/{key}/boards/{board_id}/backlog")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", action="store_true", help="only write jira/jira-import.csv")
    ap.add_argument("--complete-sprints", type=lambda s: [int(x) for x in s.split(",") if x], default=[])
    ap.add_argument("--start-sprint", type=int)
    args = ap.parse_args()
    if args.csv:
        print("[ok] wrote", write_csv())
        return 0
    setup(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
