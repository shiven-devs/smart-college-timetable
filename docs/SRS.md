# Software Requirements Specification (SRS)
## Smart College Timetable Generator

| Item | Detail |
|---|---|
| Course | Software Engineering & Project Management (S5CCS02), ABL 1 & 2, 2026-27 |
| Version | 1.0 |
| Product | Web application that generates clash-free weekly college timetables using Constraint Satisfaction (CSP) and ranks slot quality with a Bayesian Belief Network (BBN) |
| Jira project | SCTG (epics E1–E9; stories US-xx, tasks TS-xx referenced below) |

---

## 1. Introduction

### 1.1 Purpose
This document specifies the functional and non-functional requirements of the Smart College Timetable Generator. It is the baseline for design (see [SDS.md](SDS.md)), the Jira backlog ([../jira/backlog.json](../jira/backlog.json)) and the automated test suites.

### 1.2 Problem statement
Building a weekly college timetable by hand is slow and error-prone. A single change, such as a faculty member becoming unavailable, can cascade into clashes between faculty, rooms and student groups. Labs need consecutive periods in equipped rooms. Beyond being *valid*, a good timetable should also be *comfortable*: lectures in the morning, no overloaded days for students or faculty.

### 1.3 Scope
The system takes the department's scheduling data (groups, time slots, rooms, faculty, subjects) as JSON or as in-browser edits. It validates the data and generates a timetable that satisfies every hard constraint. Optionally, it ranks candidate slots with a BBN to improve soft-preference quality. It verifies the result independently, displays it as filterable weekly grids, and exports it as CSV. It is delivered as a container image and deployed to Kubernetes through a Jenkins CI/CD pipeline.

Out of scope for v1.0: user accounts and login, persistent database storage, multi-department campus-wide optimisation, room booking for non-teaching events.

### 1.4 Definitions
| Term | Meaning |
|---|---|
| Slot | One period on one day (e.g. `MON_1`, Monday period 1, 09:00–10:00) |
| Session / task | One required meeting of a subject with a group (a 2-period lab is one task occupying 2 consecutive slots) |
| Hard constraint | Must never be violated (clashes, availability, room type/capacity/resources, lab continuity) |
| Soft constraint | Preference that improves quality (morning lectures, balanced daily load) |
| CSP | Constraint Satisfaction Problem, solved by recursive backtracking |
| MCV / LCV | Most-Constrained-Variable / Least-Constraining-Value heuristics |
| BBN | Bayesian Belief Network; here 4 evidence nodes → 2 hidden nodes → SlotQuality |

### 1.5 Users (actors)
| Actor | Goals |
|---|---|
| Timetable Coordinator | Enter/upload data, generate, compare, export timetables |
| Head of Department | Review quality and correctness before publishing |
| Faculty member | Classes only when available, balanced daily load |
| Student | Clash-free timetable, comfortable daily schedule |
| Lab in-charge | Labs in consecutive periods in equipped labs |
| Developer / DevOps engineer | Build, test, version and deploy the application automatically |

---

## 2. Overall description

### 2.1 Product perspective
A stand-alone Python 3.11 / Streamlit web application. Modules: `data.py` (loading + validation), `constraints.py` (hard-constraint checks + audit), `scheduler.py` (CSP engine), `bbn.py` (soft-preference network), `timetable_utils.py` (pipeline orchestration, grids, CSV), `app.py` (UI). It runs as a Docker container on a Kubernetes cluster.

### 2.2 Operating environment
* Server: any OCI container runtime / Kubernetes ≥ 1.27; image `timetable-generator` (python:3.11-slim base); 256–512 MiB memory per pod.
* Client: any modern browser (Chrome, Edge, Firefox) at `http://<host>:30501`.
* CI/CD: Jenkins 2.5xx with Pipeline plugins, Docker Engine, kubectl.

### 2.3 Constraints and assumptions
* The input dataset fits in memory (tens of subjects, a few hundred slot-room combinations per department).
* The BBN's conditional probability tables are heuristic domain assumptions, not learned from data.
* A single coordinator edits one dataset at a time per browser session; nothing is persisted server-side.

---

## 3. Functional requirements

| ID | Requirement | Priority | Story |
|---|---|---|---|
| FR-1 | Load the bundled sample dataset on start-up and on demand ("Load Sample Data") | High | US-03 |
| FR-2 | Upload a custom dataset as a JSON object; reject non-object or malformed JSON with an error and keep the previous data | Medium | US-04 |
| FR-3 | Validate input before scheduling: missing/duplicate IDs, dangling references (faculty, group, room type), invalid times, impossible lab durations; block the scheduler while issues exist | Highest | US-05 |
| FR-4 | Edit slots, groups, subjects, faculty availability and rooms in the browser | Medium | US-06 |
| FR-5 | Generate a timetable that schedules every required session with no faculty, room or student-group double booking | Highest | US-07 |
| FR-6 | Place multi-period labs in consecutive periods on the same day in a lab room with the required resources | High | US-08 |
| FR-7 | Place sessions only in slots where the faculty member is available | High | US-09 |
| FR-8 | Match room type (classroom/lab), capacity ≥ group size and required resources | High | US-13 |
| FR-9 | Use MCV ordering, LCV value ordering and optional forward checking; enforce a configurable search-node limit | Medium | US-10 |
| FR-10 | Distinguish *unsatisfiable* from *search limit reached* and explain each to the user | Medium | US-11 |
| FR-11 | Audit every generated timetable independently (`validate_timetable`) before display or export; reject any violation | Highest | US-12 |
| FR-12 | Optionally rank valid candidate slots by P(SlotQuality = good \| evidence) from the BBN | High | US-14, US-15 |
| FR-13 | Show the BBN structure (DAG), all CPTs and an interactive what-if slot score calculator | Medium | US-16 |
| FR-14 | Compare CSP-only and CSP+BBN results side by side (conflicts, sessions, average/min score, afternoon sessions) | Medium | US-17 |
| FR-15 | Dashboard with KPI cards, validation banner, allocation and load bars | Medium | US-18 |
| FR-16 | Colour-coded weekly grids filterable by student group, faculty, room and master view, with lab and score badges | High | US-19 |
| FR-17 | Export the verified timetable as CSV | Medium | US-20 |
| FR-18 | Mark the displayed timetable as outdated when any input or the BBN toggle changes | Low | US-21 |
| FR-19 | Display the running build version and serving host (pod) in the UI | Low | US-25 |

---

## 4. Non-functional requirements

| ID | Category | Requirement | How it is verified |
|---|---|---|---|
| NFR-1 | Performance | Sample dataset (12 sessions) solves in < 2 s; UI interactions respond in < 1 s | Scheduler statistics (`execution_time_ms`), test suite runtime |
| NFR-2 | Correctness | 0 hard-constraint violations in any displayed/exported timetable | Independent audit + 44 automated tests in CI |
| NFR-3 | Reliability / availability | Zero-downtime deployments; failed rollouts roll back automatically; 2 replicas | Kubernetes RollingUpdate (`maxUnavailable: 0`), readiness/liveness probes, Jenkins rollback step |
| NFR-4 | Usability | A first-time coordinator can generate and export a timetable from the sample data in < 5 minutes without training; clear error messages with suggestions | Demo walk-through |
| NFR-5 | Maintainability | Modular design (one responsibility per module), type hints, docstrings; every module covered by a test suite | Code review, test report |
| NFR-6 | Portability | Runs identically on any machine with Docker; deployable to any Kubernetes cluster or container cloud | Multi-stage Dockerfile, Kubernetes manifests |
| NFR-7 | Reproducibility | Pinned dependencies; every build produces an immutable versioned image `1.0.<build>` | `requirements.txt`, registry tag list |
| NFR-8 | Security | Container runs as non-root (UID 10001), drops all Linux capabilities, no privilege escalation; no credentials in source or images | Dockerfile/Kubernetes securityContext, `.gitignore`/`.dockerignore` for `.secrets/` |
| NFR-9 | Traceability | Every requirement maps to a Jira story; every deployment records its build number (Kubernetes change-cause, UI build label) | This table, `kubectl rollout history` |
| NFR-10 | Explainability | BBN recommendations are explainable via the DAG, CPTs and per-session scores | BBN page |

---

## 5. External interface requirements

* **User interface**: Streamlit web UI with sidebar navigation (Overview, Slots & Groups, Subjects & Faculty, Rooms & Labs, Bayesian Network, Generate Timetable, Results & Exports).
* **Input format**: JSON object with `metadata`, `groups[]`, `slots[]`, `rooms[]`, `faculty[]`, `subjects[]` (see `data/sample_data.json`).
* **Output format**: CSV with day, period, time, subject, faculty, group, room and session columns.
* **Operational interfaces**: HTTP health endpoint `/_stcore/health` (used by Docker HEALTHCHECK, Kubernetes probes and the Jenkins smoke test).

## 6. Hard vs. soft constraints

| Hard (always enforced) | Soft (BBN-ranked) |
|---|---|
| No faculty double booking | Prefer morning periods for lectures |
| No room double booking | Avoid heavy daily load for a student group |
| No student-group double booking | Avoid heavy daily load for a faculty member |
| Faculty availability | Session type vs. time of day comfort |
| Room type, capacity, resources | |
| Labs in consecutive periods, same day | |
| Exact number of weekly sessions per subject | |
