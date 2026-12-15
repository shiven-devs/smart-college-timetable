# Software Requirements Specification (SRS)
## Smart College Timetable Generator

| Item | Detail |
|---|---|
| Course | Software Engineering & Project Management (S5CCS02), ABL 1 & 2, 2026-27 |
| Version | 1.0 |
| Product | A web-based system for generating clash-free weekly college timetables using Constraint Satisfaction (CSP) and evaluating slot preferences through a Bayesian Belief Network (BBN) |
| Jira Project | SCTG (epics E1–E9; stories US-xx and tasks TS-xx referenced below) |

---

## 1. Introduction

### 1.1 Purpose

The objective of this document is to define the functional and non-functional requirements of the Smart College Timetable Generator. It acts as the primary reference for the system design ([SDS.md](SDS.md)), Jira project backlog ([../jira/backlog.json](../jira/backlog.json)), and automated testing activities.

### 1.2 Problem Statement

Preparing a college timetable manually requires considerable time and can easily lead to scheduling mistakes. Even a small modification, such as a faculty member becoming unavailable, may create multiple conflicts involving classrooms, faculty members, and student groups.

Laboratory sessions introduce additional requirements because they must occupy consecutive periods in rooms with the necessary equipment.

Apart from satisfying scheduling rules, a timetable should also provide a comfortable academic routine. For example, lectures should preferably be scheduled during morning hours, and the daily workload of students and faculty should remain balanced.

### 1.3 Project Scope

The system accepts departmental scheduling information, including student groups, time slots, rooms, faculty members, and subjects. Data can be provided through a JSON file or modified directly using the browser interface.

After receiving the input, the application performs validation and generates a timetable that follows all mandatory scheduling constraints.

An optional Bayesian Belief Network (BBN) can be enabled to rank valid scheduling options according to their soft-preference scores.

The generated timetable is independently verified before being presented through interactive weekly grids. Users can filter the results and download the verified timetable in CSV format.

The application is packaged as a container image and deployed on Kubernetes using a Jenkins-based CI/CD pipeline.

**Features excluded from Version 1.0:**

- User registration, accounts, and authentication.
- Persistent database storage.
- Campus-wide optimization involving multiple departments.
- Room reservations for activities other than teaching.

### 1.4 Definitions and Terminology

| Term | Description |
|---|---|
| Slot | A single teaching period on a particular day. Example: `MON_1` represents Monday's first period (09:00–10:00). |
| Session / Task | One required class meeting for a subject and student group. A two-period laboratory is treated as one task occupying two consecutive slots. |
| Hard Constraint | A mandatory scheduling condition that cannot be violated, such as availability, clashes, room capacity, room resources, or lab continuity. |
| Soft Constraint | A scheduling preference used to improve timetable quality, such as morning lectures and balanced daily workloads. |
| CSP | Constraint Satisfaction Problem, implemented using recursive backtracking. |
| MCV / LCV | Most-Constrained-Variable and Least-Constraining-Value heuristics used during the search process. |
| BBN | Bayesian Belief Network consisting of four evidence nodes, two hidden nodes, and the final SlotQuality output. |

### 1.5 System Users (Actors)

| Actor | Main Responsibilities |
|---|---|
| Timetable Coordinator | Provides or uploads scheduling data, generates timetables, compares results, and exports schedules. |
| Head of Department | Checks timetable correctness and overall quality before approval or publication. |
| Faculty Member | Expects classes to be assigned only during available periods with a balanced daily workload. |
| Student | Requires a clash-free timetable with a comfortable daily schedule. |
| Lab In-charge | Ensures laboratory sessions are conducted in properly equipped rooms with consecutive periods. |
| Developer / DevOps Engineer | Manages application development, testing, versioning, and automated deployment. |

---

## 2. Overall System Description

### 2.1 Product Perspective

The Smart College Timetable Generator is an independent web application developed using **Python 3.11 and Streamlit**.

The application is divided into the following modules:

- `data.py` – Responsible for loading input datasets and validating their structure.
- `constraints.py` – Contains hard-constraint checking and independent timetable validation.
- `scheduler.py` – Implements the CSP-based timetable generation algorithm.
- `bbn.py` – Handles the Bayesian Belief Network used for soft-preference evaluation.
- `timetable_utils.py` – Manages scheduling pipeline execution, timetable grids, and CSV generation.
- `app.py` – Provides the user interface and application interactions.

The complete application runs inside a Docker container and can be deployed on a Kubernetes cluster.

### 2.2 Operating Environment

**Server Environment:**
- Supports any OCI-compatible container runtime or Kubernetes version 1.27 and above.
- Application image: `timetable-generator`.
- Base image: `python:3.11-slim`.
- Memory allocation: 256–512 MiB per pod.

**Client Environment:**
- Accessible through modern web browsers, including Chrome, Edge, and Firefox.
- Application URL format: `http://<host>:30501`.

**CI/CD Environment:**
- Jenkins 2.5xx with Pipeline plugins.
- Docker Engine for container image creation.
- `kubectl` for Kubernetes deployment management.

### 2.3 Constraints and Assumptions

- The application is designed to process datasets that can fit into memory, typically containing tens of subjects and a few hundred slot-room combinations per department.
- BBN Conditional Probability Tables are based on predefined heuristic assumptions rather than probabilities learned from historical scheduling data.
- Each browser session is assumed to have one coordinator working with a single dataset at a time.
- Scheduling information is not permanently stored on the server.

---

## 3. Functional Requirements

Functional requirements describe the operations and capabilities that the application must provide.

| ID | Requirement | Priority | Story |
|---|---|---|---|
| FR-1 | Automatically load the default sample dataset when the application starts and allow users to reload it through "Load Sample Data". | High | US-03 |
| FR-2 | Accept custom datasets in JSON object format. Invalid JSON or non-object inputs must produce an error without replacing the previously loaded data. | Medium | US-04 |
| FR-3 | Perform input validation before starting scheduling. Detect missing or duplicate IDs, invalid references to faculty, groups and room types, incorrect time values, and impossible lab durations. Scheduling must remain blocked until these issues are resolved. | Highest | US-05 |
| FR-4 | Allow users to modify time slots, student groups, subjects, faculty availability, and room information directly through the browser. | Medium | US-06 |
| FR-5 | Generate a timetable containing all required sessions while preventing faculty, room, and student-group double booking. | Highest | US-07 |
| FR-6 | Schedule multi-period laboratory sessions in consecutive periods on the same day, using a laboratory with the required resources. | High | US-08 |
| FR-7 | Assign classes only to time slots during which the respective faculty member is available. | High | US-09 |
| FR-8 | Verify room type (classroom/lab), ensure room capacity is at least equal to the student-group size, and check all required resources before assignment. | High | US-13 |
| FR-9 | Implement MCV for variable selection, LCV for candidate ordering, optional forward checking, and a configurable search-node limit. | Medium | US-10 |
| FR-10 | Identify unsatisfiable scheduling problems separately from search-limit conditions and provide an understandable explanation to the user. | Medium | US-11 |
| FR-11 | Run an independent timetable audit using `validate_timetable` before displaying or exporting results. Any timetable containing violations must be rejected. | Highest | US-12 |
| FR-12 | Provide an optional BBN-based ranking mechanism that calculates P(SlotQuality = good \| evidence) for valid candidate time slots. | High | US-14, US-15 |
| FR-13 | Display the BBN architecture (DAG), its Conditional Probability Tables (CPTs), and an interactive what-if slot score calculator. | Medium | US-16 |
| FR-14 | Provide a side-by-side comparison of CSP-only and CSP+BBN results using conflicts, completed sessions, average and minimum scores, and afternoon session counts. | Medium | US-17 |
| FR-15 | Provide an overview dashboard containing KPI cards, input validation notifications, subject allocation information, and faculty workload bars. | Medium | US-18 |
| FR-16 | Display weekly timetables using colour-coded grids with filters for student groups, faculty, rooms, and the combined master view. Include laboratory and score indicators. | High | US-19 |
| FR-17 | Allow users to download the independently verified timetable in CSV format. | Medium | US-20 |
| FR-18 | Automatically identify the currently displayed timetable as outdated whenever input data or the BBN ranking setting is modified. | Low | US-21 |
| FR-19 | Show the currently running build version and the host or pod serving the application in the user interface. | Low | US-25 |

---

## 4. Non-Functional Requirements

Non-functional requirements define the expected performance, reliability, security, and quality of the application.

| ID | Category | Requirement | Verification Method |
|---|---|---|---|
| NFR-1 | Performance | The default sample dataset containing 12 sessions should be scheduled in less than 2 seconds. Normal UI interactions should respond within 1 second. | Scheduler statistics (`execution_time_ms`) and test suite execution time. |
| NFR-2 | Correctness | No hard-constraint violations should exist in any timetable displayed or exported by the application. | Independent timetable auditing and 44 automated CI tests. |
| NFR-3 | Reliability / Availability | Application updates should not cause downtime. Failed deployments must be rolled back automatically, with two application replicas maintained. | Kubernetes RollingUpdate (`maxUnavailable: 0`), readiness/liveness probes, and Jenkins rollback step. |
| NFR-4 | Usability | A new coordinator should be able to generate and export a timetable using the default dataset within 5 minutes without prior training. Error messages should be understandable and include suggestions. | Demonstration walkthrough. |
| NFR-5 | Maintainability | The application should follow a modular structure with clear responsibilities, type hints, and docstrings. Every module should have test coverage. | Code review and automated test reports. |
| NFR-6 | Portability | The system should behave consistently on machines supporting Docker and should be deployable to Kubernetes clusters or container-based cloud platforms. | Multi-stage Dockerfile and Kubernetes manifests. |
| NFR-7 | Reproducibility | Application dependencies must be pinned, and each build should generate an immutable versioned image using the `1.0.<build>` format. | `requirements.txt` and container registry tags. |
| NFR-8 | Security | The container must execute using a non-root account (UID 10001), remove all Linux capabilities, prevent privilege escalation, and avoid including credentials in source code or images. | Dockerfile, Kubernetes `securityContext`, and `.gitignore` / `.dockerignore` rules for `.secrets/`. |
| NFR-9 | Traceability | Every requirement must be connected to a Jira story. Each deployment must record its build number through Kubernetes change-cause metadata and the UI build label. | Requirements table and `kubectl rollout history`. |
| NFR-10 | Explainability | BBN-generated recommendations must be understandable through the network DAG, CPT values, and individual session scores. | Bayesian Network page. |

---

## 5. External Interface Requirements

The following interfaces define how users and external components interact with the application.

- **User Interface:** The application provides a Streamlit-based web interface with sidebar navigation. The available sections are Overview, Slots & Groups, Subjects & Faculty, Rooms & Labs, Bayesian Network, Generate Timetable, and Results & Exports.

- **Input Format:** Scheduling information is provided as a JSON object containing `metadata`, `groups[]`, `slots[]`, `rooms[]`, `faculty[]`, and `subjects[]`. The sample structure is available in `data/sample_data.json`.

- **Output Format:** The generated timetable can be exported as a CSV file containing day, period, time, subject, faculty, group, room, and session information.

- **Operational Interface:** The application exposes the HTTP health-check endpoint `/_stcore/health`. It is used by Docker HEALTHCHECK, Kubernetes readiness/liveness probes, and the Jenkins smoke test.

---

## 6. Hard and Soft Scheduling Constraints

The scheduling rules are divided into two categories: mandatory conditions that must always be satisfied and preferences that help improve the quality of the generated timetable.

| Hard Constraints (Mandatory) | Soft Constraints (Preference-Based / BBN Ranked) |
|---|---|
| A faculty member cannot be assigned to two classes at the same time. | Morning time slots are preferred for lectures. |
| A room cannot be allocated to multiple sessions simultaneously. | Avoid excessive daily workload for student groups. |
| A student group cannot attend multiple classes in the same period. | Maintain a balanced daily workload for faculty members. |
| Faculty availability must be respected. | Consider the suitability of session types for different times of the day. |
| Room type, capacity, and required resources must match the session requirements. | |
| Laboratory sessions must occupy consecutive periods on the same day. | |
| Every subject must receive its exact required number of weekly sessions. | |

Hard constraints determine whether a timetable is valid, whereas soft constraints are used by the BBN to improve the comfort and quality of valid scheduling options.

---
