"""Generate docs/project-management.md from jira/backlog.json (keeps docs and Jira consistent).

Usage: python jira/generate_pm_doc.py   (re-run after editing backlog.json)
"""
import json
import sys
from pathlib import Path

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
b = json.loads((root / "jira" / "backlog.json").read_text(encoding="utf-8"))
issues = b["issues"]
total = sum(i["points"] for i in issues)

wbs_lines = []
for e in b["epics"]:
    its = [i for i in issues if i["epic"] == e["ref"]]
    wbs_lines.append(f"- **{e['wbs']} {e['summary']}** ({sum(i['points'] for i in its)} pts)")
    for n, i in enumerate(its, 1):
        wbs_lines.append(f"  - {e['wbs']}.{n} {i['summary']} (*{i['ref']}, {i['points']} pts, {i['owner']}*)")

sprint_rows = []
for s in b["sprints"]:
    its = [i for i in issues if i["sprint"] == s["id"]]
    sprint_rows.append(f"| {s['name']} | {s['goal']} | {', '.join(i['ref'] for i in its)} | {sum(i['points'] for i in its)} |")

owner_rows = []
for owner, role in b["team"].items():
    its = [i for i in issues if i["owner"] == owner]
    owner_rows.append(f"| {owner} | {role} | {len(its)} | {sum(i['points'] for i in its)} |")

members = list(b["team"])
poker_rows = [f"| {i['ref']} | {i['summary']} | {i['points']} |" + "  |" * (len(members) + 1) for i in issues]

story_rows = []
for i in issues:
    if i["type"] == "Story":
        story_rows.append(f"| {i['ref']} | {i['story']} | {i['points']} | {i['priority']} |")

doc = f"""# Project Management: SDLC, WBS, User Stories, Story Map, Planning Poker, Sprints
## Smart College Timetable Generator (Jira project key: SCTG)

> Generated from [`jira/backlog.json`](../jira/backlog.json), the same file that `jira/setup_jira.py` loads into Jira,
> so this document and the Jira board always match. Story points are **AI-suggested starting values**.
> The team must re-estimate them in Planning Poker (section 6) and update Jira with the agreed numbers.

---

## 1. SDLC model: Scrum (Agile) with DevOps

We follow **Scrum** in four short sprints, with a **DevOps** delivery pipeline:

| SDLC phase | How it is done in this project | Artefacts |
|---|---|---|
| Requirements | Problem analysis, personas, user stories with acceptance criteria | [SRS.md](SRS.md), Jira stories |
| Planning | WBS → epics, story mapping → releases, Planning Poker → story points, sprint planning | This document, Jira backlog / sprints |
| Design | Architecture, UML, data model, pipeline and deployment design | [SDS.md](SDS.md) |
| Implementation | Module per member, AI-assisted coding validated by tests and review | `*.py`, [ai-usage-log.md](ai-usage-log.md) |
| Testing | 44 automated unit/integration/E2E tests, run on every build | `tests/`, Jenkins JUnit report |
| Deployment | Jenkins → Docker image `1.0.<build>` → registry → Kubernetes rolling update → smoke test | `Jenkinsfile`, `Dockerfile`, `k8s/` |
| Maintenance / feedback | Rollback with `kubectl rollout undo`, sprint review and retrospective | Jira sprint reports |

Scrum events (time-boxed for a 27-hour ABL): sprint planning (30 min), daily stand-up (10 min, or async in Jira comments),
sprint review/demo (20 min), retrospective (15 min). Board columns: **To Do → In Progress → In Review → Done**.

Definition of Done: code merged, all 44+ tests green in Jenkins, image built and deployed to Kubernetes,
acceptance criteria demonstrated, Jira issue moved to Done.

---

## 2. Team and responsibilities

| Member | Responsibility | Issues | Story points |
|---|---|---|---|
{chr(10).join(owner_rows)}
| **Total** | | **{len(issues)}** | **{total}** |

> Ownership is recorded in `jira/backlog.json` (`owner` per issue). After changing it, re-run
> `python jira/generate_pm_doc.py` and `python jira/setup_jira.py --csv`.

---

## 3. Work Breakdown Structure (WBS)

Level 1 = Jira **Epic**, level 2 = Jira **Story/Task** (the WBS code is written in each issue's description).

```mermaid
flowchart TD
    P[Smart College Timetable Generator]
{chr(10).join(f'    P --> E{e["wbs"]}["{e["wbs"]} {e["summary"]}"]' for e in b["epics"])}
```

{chr(10).join(wbs_lines)}

---

## 4. User stories

Format: *As a &lt;role&gt;, I want &lt;goal&gt; so that &lt;benefit&gt;.* Acceptance criteria for each story are in Jira
(and in `backlog.json`). Tasks (TS-xx) are technical work without a direct end-user goal.

| Ref | User story | Points | Priority |
|---|---|---|---|
{chr(10).join(story_rows)}

---

## 5. User story map

The **backbone** (top row) is the coordinator's journey from left to right. Below each activity are the stories that
support it. They are sliced horizontally into releases: **R1 - MVP** (walking skeleton: sprints 1-3) and
**R2 - DevOps & Release** (sprint 4).

| | 1. Prepare data | 2. Validate | 3. Generate | 4. Improve quality | 5. Review & compare | 6. Publish | 7. Operate & deliver |
|---|---|---|---|---|---|---|---|
| **R1 - MVP** | US-03 Load sample data<br>US-04 Upload JSON<br>US-06 Edit in UI | US-05 Validate inputs<br>US-13 Room matching | US-07 Clash-free CSP<br>US-08 Consecutive labs<br>US-09 Faculty availability<br>US-10 MCV/LCV/FC<br>US-11 Explain failures | US-14 BBN ranking<br>US-15 Faculty load | US-12 Independent audit<br>US-17 CSP vs BBN<br>US-16 BBN explainer<br>US-18 Dashboard | US-19 Weekly grids<br>US-20 CSV export<br>US-21 Outdated flag | TS-02..05 Automated tests |
| **R2 - DevOps & Release** | | | | | | US-27 Report<br>TS-09 Demo | US-22 Docker<br>US-23 Jenkins CI<br>US-24 Versioned image<br>US-25 Kubernetes CD<br>US-26 Smoke test<br>TS-06 GitHub<br>TS-07 Jira integration |

Supporting: US-01 SRS, US-02 SDS/UML, TS-01 Jira setup, TS-08 contribution & AI logs.

Jira Free has no built-in story-map board. Use this table, or the free *Easy Agile User Story Maps* / *Story Map* Marketplace
app, and take a screenshot for the report. Jira's **Timeline** view shows the epic-level map.

---

## 6. Planning Poker

**How we estimate.** Use Fibonacci cards 1, 2, 3, 5, 8, 13 (plus ?). For each story the Product Owner reads it and its acceptance criteria,
and everyone votes at the same time. The highest and lowest voters explain their reasoning, then the team re-votes until it agrees.
Relative sizing reference: **US-03 Load sample data = 2 points**.

Tools: Jira Marketplace app *Planning Poker for Jira* (free for ≤ 10 users), or https://planningpokeronline.com
(free, no sign-up). Take a screenshot of one voting round for the report.

**Estimation record.** Fill in during the session, then update the Story Points in Jira with the *Final* column.

| Ref | Story | AI-suggested | {' | '.join(members)} | Final |
|---|---|---|{'---|' * len(members)}---|
{chr(10).join(poker_rows)}

**Velocity.** Planned: {total} points over 4 sprints (≈ {total // 4} points/sprint). Record the actual completed points per sprint
from Jira's *Velocity report*.

---

## 7. Sprint plan

| Sprint | Goal | Issues | Points |
|---|---|---|---|
{chr(10).join(sprint_rows)}

Releases (Jira fix versions): **R1 - MVP** = sprints 1-3, **R2 - DevOps & Release** = sprint 4.

---

## 8. Jira configuration checklist

1. Atlassian account → free Jira site (`<site>.atlassian.net`) → **Create project → Scrum** → key **SCTG**.
2. Invite the other 3 members (Project settings → People / Access).
3. Load the backlog: fill `.secrets/jira.env` and run `python jira/setup_jira.py`
   (or import `jira/jira-import.csv` via *Jira settings → System → External system import → CSV*).
4. Board: columns To Do / In Progress / In Review / Done; enable *Estimation = Story points*.
5. Run Planning Poker, update points, then **start Sprint 4** (sprints 1-3 represent work already delivered; mark their
   issues Done and complete them, or run `python jira/setup_jira.py --complete-sprints 1,2,3 --start-sprint 4`).
6. Daily: move cards, log comments; at the end: sprint report, burndown chart, velocity chart → screenshots for the report.
7. Later (GitHub step): install **GitHub for Jira** and **Jenkins for Jira**, and name branches/commits with issue keys
   (e.g. `feature/SCTG-25-k8s-deploy`) so commits, PRs, builds and deployments appear on the issues.
"""
(root / "docs" / "project-management.md").write_text(doc, encoding="utf-8")
print("written", len(doc), "chars")
