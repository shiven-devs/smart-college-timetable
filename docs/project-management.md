# Project Management: SDLC, WBS, User Stories, Story Map, Planning Poker, Sprints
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
| Shiven Kumar | Repository owner, Bayesian Belief Network (bbn.py), Jenkins CI/CD pipeline and smoke test, DevOps runbook, demo | 9 | 34 |
| Suyash Pandey | CSP scheduling engine (scheduler.py), Docker image, kind cluster + versioned image registry, SDS/UML | 9 | 37 |
| Vishal | Data loading and validation (data.py), hard-constraint audit (constraints.py), Kubernetes deployment manifests, AI-usage and contribution logs | 8 | 28 |
| Vikas | Streamlit UI and pipeline integration (app.py, timetable_utils.py), Jira administration, SRS, project report | 10 | 32 |
| **Total** | | **36** | **131** |

> Ownership is recorded in `jira/backlog.json` (`owner` per issue). After changing it, re-run
> `python jira/generate_pm_doc.py` and `python jira/setup_jira.py --csv`.

---

## 3. Work Breakdown Structure (WBS)

Level 1 = Jira **Epic**, level 2 = Jira **Story/Task** (the WBS code is written in each issue's description).

```mermaid
flowchart TD
    P[Smart College Timetable Generator]
    P --> E1["1 Requirements & Design"]
    P --> E2["2 Data Management & Input Validation"]
    P --> E3["3 CSP Scheduling Engine"]
    P --> E4["4 Hard-Constraint Validation & Audit"]
    P --> E5["5 Bayesian Belief Network Slot Ranking"]
    P --> E6["6 Web UI & Integration"]
    P --> E7["7 Testing & Quality Assurance"]
    P --> E8["8 DevOps: CI/CD, Containers & Deployment"]
    P --> E9["9 Documentation, Report & Viva"]
```

- **1 Requirements & Design** (10 pts)
  - 1.1 Write the Software Requirements Specification (SRS) (*US-01, 3 pts, Vikas*)
  - 1.2 Write the SDS with UML diagrams (*US-02, 5 pts, Suyash Pandey*)
  - 1.3 Set up the Jira project: WBS epics, backlog, story map and sprints (*TS-01, 2 pts, Vikas*)
- **2 Data Management & Input Validation** (15 pts)
  - 2.1 Load the default sample dataset (*US-03, 2 pts, Vishal*)
  - 2.2 Upload a custom JSON dataset (*US-04, 3 pts, Vishal*)
  - 2.3 Validate input data before scheduling (*US-05, 5 pts, Vishal*)
  - 2.4 Edit slots, groups, subjects, faculty and rooms in the UI (*US-06, 5 pts, Vikas*)
- **3 CSP Scheduling Engine** (24 pts)
  - 3.1 Generate a clash-free timetable with CSP backtracking (*US-07, 8 pts, Suyash Pandey*)
  - 3.2 Schedule multi-period labs in consecutive periods (*US-08, 5 pts, Suyash Pandey*)
  - 3.3 Respect faculty availability (*US-09, 3 pts, Suyash Pandey*)
  - 3.4 Speed up search with MCV/LCV heuristics and forward checking (*US-10, 5 pts, Suyash Pandey*)
  - 3.5 Explain unsatisfiable problems vs. search-limit stops (*US-11, 3 pts, Suyash Pandey*)
- **4 Hard-Constraint Validation & Audit** (8 pts)
  - 4.1 Independently audit every generated timetable (*US-12, 5 pts, Vishal*)
  - 4.2 Match room type, capacity and resources (*US-13, 3 pts, Vishal*)
- **5 Bayesian Belief Network Slot Ranking** (19 pts)
  - 5.1 Rank candidate slots with a Bayesian Belief Network (*US-14, 8 pts, Shiven Kumar*)
  - 5.2 Balance faculty daily teaching load (*US-15, 3 pts, Shiven Kumar*)
  - 5.3 Explain the BBN: DAG, CPTs and what-if calculator (*US-16, 5 pts, Shiven Kumar*)
  - 5.4 Compare CSP-only and CSP+BBN side by side (*US-17, 3 pts, Shiven Kumar*)
- **6 Web UI & Integration** (12 pts)
  - 6.1 Overview dashboard with KPIs (*US-18, 3 pts, Vikas*)
  - 6.2 View weekly timetable grids by group, faculty, room or master (*US-19, 5 pts, Vikas*)
  - 6.3 Export the verified timetable as CSV (*US-20, 2 pts, Vikas*)
  - 6.4 Flag outdated timetables when inputs change (*US-21, 2 pts, Vikas*)
- **7 Testing & Quality Assurance** (12 pts)
  - 7.1 Unit tests for the CSP scheduler (10 scenarios) (*TS-02, 3 pts, Suyash Pandey*)
  - 7.2 Unit tests for data loading and constraint validation (18 scenarios) (*TS-03, 3 pts, Vishal*)
  - 7.3 Unit and integration tests for the BBN (*TS-04, 3 pts, Shiven Kumar*)
  - 7.4 End-to-end frontend integration tests (10 scenarios) (*TS-05, 3 pts, Vikas*)
- **8 DevOps: CI/CD, Containers & Deployment** (22 pts)
  - 8.1 Containerise the app with a multi-stage Dockerfile (*US-22, 3 pts, Suyash Pandey*)
  - 8.2 Run tests automatically in a Jenkins pipeline (*US-23, 5 pts, Shiven Kumar*)
  - 8.3 Publish a versioned image for every build (*US-24, 2 pts, Suyash Pandey*)
  - 8.4 Deploy automatically to Kubernetes with zero-downtime rollouts (*US-25, 5 pts, Vishal*)
  - 8.5 Smoke-test the deployment (*US-26, 2 pts, Shiven Kumar*)
  - 8.6 GitHub repository with branches, pull requests and code review (*TS-06, 3 pts, Shiven Kumar*)
  - 8.7 Link Jira with GitHub and Jenkins (*TS-07, 2 pts, Vikas*)
- **9 Documentation, Report & Viva** (9 pts)
  - 9.1 Write the technical project report (*US-27, 5 pts, Vikas*)
  - 9.2 Record individual contributions and AI-tool usage (*TS-08, 2 pts, Vishal*)
  - 9.3 Prepare the end-to-end demo and viva (*TS-09, 2 pts, Shiven Kumar*)

---

## 4. User stories

Format: *As a &lt;role&gt;, I want &lt;goal&gt; so that &lt;benefit&gt;.* Acceptance criteria for each story are in Jira
(and in `backlog.json`). Tasks (TS-xx) are technical work without a direct end-user goal.

| Ref | User story | Points | Priority |
|---|---|---|---|
| US-01 | As the project team, we want an agreed SRS listing functional and non-functional requirements so that everyone builds and tests against the same scope. | 3 | High |
| US-02 | As a developer, I want a design specification with UML diagrams so that module boundaries and interactions are clear before coding. | 5 | High |
| US-03 | As a timetable coordinator, I want a realistic sample dataset loaded on start-up so that I can explore and demo the system immediately. | 2 | High |
| US-04 | As a timetable coordinator, I want to upload my department's data as JSON so that I can generate a timetable for my own college. | 3 | Medium |
| US-05 | As a timetable coordinator, I want my inputs validated with specific error messages so that I can fix bad data instead of getting a wrong timetable. | 5 | Highest |
| US-06 | As a timetable coordinator, I want to edit scheduling inputs in the browser so that I can try what-if changes without editing JSON by hand. | 5 | Medium |
| US-07 | As a timetable coordinator, I want the system to place every required session with no faculty, room or student-group clashes so that the timetable can be published without manual fixing. | 8 | Highest |
| US-08 | As a lab in-charge, I want practical sessions placed in consecutive periods in a lab with the required equipment so that experiments are not split across breaks. | 5 | High |
| US-09 | As a faculty member, I want classes scheduled only in slots where I am available so that the timetable fits my other commitments. | 3 | High |
| US-10 | As a timetable coordinator, I want generation to finish within seconds so that I can iterate on inputs interactively. | 5 | Medium |
| US-11 | As a timetable coordinator, I want to know whether no timetable exists or the search limit was hit so that I know whether to relax constraints or raise the limit. | 3 | Medium |
| US-12 | As a head of department, I want each timetable verified by an independent validator before it is shown or exported so that no hidden clash reaches students. | 5 | Highest |
| US-13 | As a timetable coordinator, I want each session placed in a room of the right type and size with the needed equipment so that classes are not overcrowded or unequipped. | 3 | High |
| US-14 | As a student, I want lectures preferably in the morning and my daily load balanced so that the timetable is comfortable, not just valid. | 8 | High |
| US-15 | As a faculty member, I want my teaching spread across the week so that I do not get overloaded days. | 3 | Medium |
| US-16 | As a timetable coordinator, I want to see how the BBN scores a slot so that I can trust and explain its recommendations. | 5 | Medium |
| US-17 | As a head of department, I want a side-by-side comparison of plain CSP and BBN-ranked timetables so that I can see the quality gain. | 3 | Medium |
| US-18 | As a timetable coordinator, I want a dashboard summarising my inputs and their validity so that I can see readiness at a glance. | 3 | Medium |
| US-19 | As a student or faculty member, I want a colour-coded weekly grid filtered to me so that I can read my own timetable quickly. | 5 | High |
| US-20 | As a timetable coordinator, I want to download the timetable as CSV so that I can share it or import it into other systems. | 2 | Medium |
| US-21 | As a timetable coordinator, I want to be warned when the shown timetable no longer matches the inputs so that I never export a stale schedule. | 2 | Low |
| US-22 | As a developer, I want the app packaged as a Docker image so that it runs identically on every machine and in Kubernetes. | 3 | High |
| US-23 | As a developer, I want every change built and tested by Jenkins so that broken code is caught before deployment. | 5 | Highest |
| US-24 | As a release manager, I want each build to push an immutable, versioned image so that any version can be redeployed or rolled back. | 2 | High |
| US-25 | As a timetable coordinator, I want new versions deployed without downtime so that the app is always available. | 5 | Highest |
| US-26 | As a release manager, I want an automatic health check after each deployment so that a broken release is detected immediately. | 2 | High |
| US-27 | As the course faculty, I want a complete technical report so that I can assess design, implementation, DevOps and results. | 5 | High |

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

| Ref | Story | AI-suggested | Shiven Kumar | Suyash Pandey | Vishal | Vikas | Final |
|---|---|---|---|---|---|---|---|
| US-01 | Write the Software Requirements Specification (SRS) | 3 |  |  |  |  |  |
| US-02 | Write the SDS with UML diagrams | 5 |  |  |  |  |  |
| TS-01 | Set up the Jira project: WBS epics, backlog, story map and sprints | 2 |  |  |  |  |  |
| US-03 | Load the default sample dataset | 2 |  |  |  |  |  |
| US-04 | Upload a custom JSON dataset | 3 |  |  |  |  |  |
| US-05 | Validate input data before scheduling | 5 |  |  |  |  |  |
| US-06 | Edit slots, groups, subjects, faculty and rooms in the UI | 5 |  |  |  |  |  |
| US-07 | Generate a clash-free timetable with CSP backtracking | 8 |  |  |  |  |  |
| US-08 | Schedule multi-period labs in consecutive periods | 5 |  |  |  |  |  |
| US-09 | Respect faculty availability | 3 |  |  |  |  |  |
| US-10 | Speed up search with MCV/LCV heuristics and forward checking | 5 |  |  |  |  |  |
| US-11 | Explain unsatisfiable problems vs. search-limit stops | 3 |  |  |  |  |  |
| US-12 | Independently audit every generated timetable | 5 |  |  |  |  |  |
| US-13 | Match room type, capacity and resources | 3 |  |  |  |  |  |
| US-14 | Rank candidate slots with a Bayesian Belief Network | 8 |  |  |  |  |  |
| US-15 | Balance faculty daily teaching load | 3 |  |  |  |  |  |
| US-16 | Explain the BBN: DAG, CPTs and what-if calculator | 5 |  |  |  |  |  |
| US-17 | Compare CSP-only and CSP+BBN side by side | 3 |  |  |  |  |  |
| US-18 | Overview dashboard with KPIs | 3 |  |  |  |  |  |
| US-19 | View weekly timetable grids by group, faculty, room or master | 5 |  |  |  |  |  |
| US-20 | Export the verified timetable as CSV | 2 |  |  |  |  |  |
| US-21 | Flag outdated timetables when inputs change | 2 |  |  |  |  |  |
| TS-02 | Unit tests for the CSP scheduler (10 scenarios) | 3 |  |  |  |  |  |
| TS-03 | Unit tests for data loading and constraint validation (18 scenarios) | 3 |  |  |  |  |  |
| TS-04 | Unit and integration tests for the BBN | 3 |  |  |  |  |  |
| TS-05 | End-to-end frontend integration tests (10 scenarios) | 3 |  |  |  |  |  |
| US-22 | Containerise the app with a multi-stage Dockerfile | 3 |  |  |  |  |  |
| US-23 | Run tests automatically in a Jenkins pipeline | 5 |  |  |  |  |  |
| US-24 | Publish a versioned image for every build | 2 |  |  |  |  |  |
| US-25 | Deploy automatically to Kubernetes with zero-downtime rollouts | 5 |  |  |  |  |  |
| US-26 | Smoke-test the deployment | 2 |  |  |  |  |  |
| TS-06 | GitHub repository with branches, pull requests and code review | 3 |  |  |  |  |  |
| TS-07 | Link Jira with GitHub and Jenkins | 2 |  |  |  |  |  |
| US-27 | Write the technical project report | 5 |  |  |  |  |  |
| TS-08 | Record individual contributions and AI-tool usage | 2 |  |  |  |  |  |
| TS-09 | Prepare the end-to-end demo and viva | 2 |  |  |  |  |  |

**Velocity.** Planned: 131 points over 4 sprints (≈ 32 points/sprint). Record the actual completed points per sprint
from Jira's *Velocity report*.

---

## 7. Sprint plan

| Sprint | Goal | Issues | Points |
|---|---|---|---|
| SCTG Sprint 1 - Foundations | Requirements, design and a validated data model that later sprints can schedule from. | US-01, US-02, TS-01, US-03, US-04, US-05 | 20 |
| SCTG Sprint 2 - Core Scheduler | Generate a hard-constraint-free timetable for the sample dataset and prove it with an independent audit. | US-07, US-08, US-09, US-10, US-11, US-12, US-13, TS-02, TS-03 | 38 |
| SCTG Sprint 3 - Intelligence & UI | Rank slots with the BBN and give coordinators a usable web UI with grids, comparison and CSV export. | US-06, US-14, US-15, US-16, US-17, US-18, US-19, US-20, US-21, TS-04, TS-05 | 42 |
| SCTG Sprint 4 - DevOps & Release | Every change is tested, containerised, versioned and deployed to Kubernetes automatically; report and viva ready. | US-22, US-23, US-24, US-25, US-26, TS-06, TS-07, US-27, TS-08, TS-09 | 31 |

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
