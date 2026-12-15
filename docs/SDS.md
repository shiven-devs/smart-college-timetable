# Software Design Specification (SDS)
## Smart College Timetable Generator

This document describes the software architecture, design components, workflows, and deployment strategy of the Smart College Timetable Generator. It serves as the design reference for the project and complements the [Software Requirements Specification](SRS.md).

All diagrams are created using Mermaid and can be viewed on GitHub, VS Code (with the Markdown Preview Mermaid Support extension), or [Mermaid Live Editor](https://mermaid.live).

---

## 1. System Architecture

The application follows a **layered and modular monolithic architecture**. All modules are packaged and deployed together as a single container image.

| Layer | Module | Main Responsibility | Owner |
|---|---|---|---|
| Presentation | `app.py` | Streamlit interface, session state management, pages, timetable grids, and comparison features | Vikas |
| Orchestration | `timetable_utils.py` | Executes `run_scheduling_pipeline()`, including validation, scheduling, auditing, grid generation, and CSV creation | Vikas |
| Domain: Data | `data.py` | Reads JSON input, validates its structure, and converts data into tasks, slots, and rooms | Vishal |
| Domain: Rules | `constraints.py` | Handles assignment validation, complete timetable auditing, and input validation | Vishal |
| Domain: Search | `scheduler.py` | Performs recursive CSP backtracking using MCV, LCV, forward checking, node limits, and optional slot scoring | Suyash Pandey |
| Domain: Preferences | `bbn.py` | Implements BBN evidence discretization, probability inference, and `score_slot()` | Shiven Kumar |
| Delivery | `Dockerfile`, `Jenkinsfile`, `k8s/` | Responsible for container creation, CI/CD automation, and Kubernetes deployment | Suyash (Docker, kind), Vishal (Kubernetes manifests), Shiven (Jenkins) |

### Important Architectural Decisions

- **Separate Scheduling and Validation:** During the search process, the scheduler calls `is_valid_assignment()`. Once scheduling finishes, a separate function, `validate_timetable()`, checks the complete result. This provides an additional layer of protection against scheduling conflicts (FR-11, NFR-2).
- **BBN for Candidate Ranking:** The Bayesian Belief Network does not introduce new constraints. It only changes the order of candidates that have already passed all hard constraints.
- **Dependency Injection:** The scheduling pipeline receives the scheduler and validator as parameters. This allows individual modules to be tested independently using fake implementations.
- **Stateless Server Architecture:** Session-specific information is maintained through Streamlit session state. Therefore, Kubernetes pods can operate interchangeably. The Kubernetes Service uses `ClientIP` affinity to maintain browser-to-pod consistency.

---

## 2. Use-Case Diagram

The use-case diagram represents the different users of the application and the operations they can perform.

```mermaid
flowchart LR
    C([Timetable Coordinator])
    H([Head of Department])
    F([Faculty / Student])
    D([DevOps Engineer])
    subgraph System[Smart College Timetable Generator]
        UC1((Load / upload dataset))
        UC2((Edit inputs))
        UC3((Validate inputs))
        UC4((Generate timetable))
        UC5((Rank slots with BBN))
        UC6((Compare CSP vs BBN))
        UC7((View weekly grids))
        UC8((Export CSV))
        UC9((Explore BBN / what-if))
        UC10((Build, test, deploy))
    end
    C --- UC1 & UC2 & UC4 & UC6 & UC8 & UC9
    H --- UC6 & UC7
    F --- UC7
    D --- UC10
    UC4 -. includes .-> UC3
    UC4 -. extends .-> UC5
```

---

## 3. Class Diagram (Core Domain)

The class diagram illustrates the major data structures and their relationships within the scheduling system.

```mermaid
classDiagram
    class TimeSlot {
        +str slot_id
        +str day
        +int period
        +str time_range
    }
    class Room {
        +str room_id
        +str name
        +str room_type
        +int capacity
        +List~str~ resources
        +List~str~ available_slot_ids
    }
    class SchedulingTask {
        +str task_id
        +str subject_id
        +str faculty_id
        +str student_group
        +int duration
        +str room_type
        +int required_capacity
        +List~str~ required_resources
        +List~str~ faculty_available_slot_ids
        +int session_number
        +int total_sessions
    }
    class ScheduledAssignment {
        +str task_id
        +str day
        +List~str~ slot_ids
        +List~int~ periods
        +str room_id
        +int duration
    }
    class SchedulerStatistics {
        +int nodes_explored
        +int backtracks
        +int forward_check_prunings
        +float execution_time_ms
        +bool search_limit_reached
    }
    class ScheduleResult {
        +bool success
        +str status
        +str message
    }
    class ValidationIssue {
        +str code
        +str message
        +str category
        +str entity_id
    }
    class ValidationReport {
        +bool is_valid
        +str summary
    }
    class PipelineExecutionOutcome {
        +bool is_valid_and_successful
        +str stage_failed
        +str status_code
        +str user_message
        +bool use_bbn
    }
    class TimetableSessionStateManager {
        +ensure_initialized()
        +set_use_bbn(enabled)
        +load_sample_dataset()
        +load_custom_dataset(data)
        +is_result_outdated() bool
    }
    ScheduleResult "1" *-- "many" ScheduledAssignment : timetable
    ScheduleResult "1" *-- "1" SchedulerStatistics : statistics
    ScheduledAssignment --> "1..*" TimeSlot : slots
    SchedulingTask --> "0..*" TimeSlot : consecutive_slots
    ValidationReport "1" *-- "many" ValidationIssue : issues
    PipelineExecutionOutcome --> ValidationReport : input_report / audit
    PipelineExecutionOutcome --> ScheduleResult : schedule_result
    TimetableSessionStateManager --> PipelineExecutionOutcome : last_outcome
```

### Schedule Result Status

The `ScheduleResult.status` field can contain the following values:

- `SUCCESS`
- `EMPTY_TASKS`
- `INVALID_INPUT`
- `UNSATISFIABLE`
- `SEARCH_LIMIT_REACHED`

These statuses indicate whether scheduling completed successfully, encountered invalid input, had no tasks to process, or could not find a valid solution.

---

## 4. Sequence Diagram: Timetable Generation

This diagram explains the interaction between different modules when a coordinator requests a new timetable.

```mermaid
sequenceDiagram
    actor U as Coordinator
    participant A as app.py (UI)
    participant P as timetable_utils.run_scheduling_pipeline
    participant D as data.validate_and_prepare_data
    participant S as scheduler.generate_timetable
    participant C as constraints
    participant B as bbn.score_slot
    U->>A: Click "Generate / Regenerate"
    A->>P: raw_data, max_nodes, forward_checking, use_bbn
    P->>D: validate + normalise
    alt input invalid
        D-->>P: issues
        P-->>A: outcome(stage_failed=INPUT)
        A-->>U: show issues + suggestions
    else input valid
        D-->>P: tasks, slots, rooms
        P->>S: tasks, slots, rooms, validator, slot_scorer?
        loop backtracking (MCV task, candidate slots)
            S->>C: is_valid_assignment(task, slot, room, partial)
            opt use_bbn
                S->>B: score_slot(candidate, partial)
                B-->>S: P(good | evidence)
            end
        end
        S-->>P: ScheduleResult
        P->>C: validate_timetable(result) (independent audit)
        C-->>P: ValidationReport
        P-->>A: PipelineExecutionOutcome
        A-->>U: grids, scores, CSV download
    end
```

### Workflow Explanation

1. The coordinator initiates timetable generation from the Streamlit interface.
2. The application passes the input data and scheduling options to the pipeline.
3. Input data is validated and normalized before scheduling begins.
4. If validation fails, the application displays the detected issues.
5. For valid input, tasks, slots, and rooms are passed to the CSP scheduler.
6. During backtracking, candidate assignments are checked against the constraints.
7. If BBN ranking is enabled, the Bayesian Network calculates the probability score for each candidate.
8. After scheduling, the completed timetable undergoes an independent validation process.
9. Finally, the application displays the timetable grids, scores, and CSV export option.

---

## 5. Activity Diagram: CSP Backtracking with BBN Ranking

The following activity diagram describes the decision-making process used by the scheduler.

```mermaid
flowchart TD
    A([Start]) --> B[Expand subjects into session tasks]
    B --> C[Pre-compute candidate domains per task]
    C --> D{All tasks assigned?}
    D -- yes --> Z([Return SUCCESS])
    D -- no --> E{Node limit reached?}
    E -- yes --> Y([Return SEARCH_LIMIT_REACHED])
    E -- no --> F[Select unassigned task with smallest domain - MCV]
    F --> G[Order its valid candidates: LCV, then BBN score if enabled]
    G --> H{Next candidate?}
    H -- none left --> X[Backtrack: undo last assignment]
    X --> D
    H -- yes --> I{is_valid_assignment?}
    I -- no --> H
    I -- yes --> J[Assign]
    J --> K{Forward checking on?}
    K -- yes --> L{Any remaining domain empty?}
    L -- yes --> M[Undo assignment] --> H
    L -- no --> D
    K -- no --> D
```

If all available candidates are explored and no valid timetable can be generated, the scheduler returns `UNSATISFIABLE`.

### Scheduling Process

- Subjects are first expanded into individual session tasks.
- Candidate domains are prepared for every task.
- MCV selects the unassigned task with the smallest available domain.
- LCV and optional BBN ranking determine the order of candidate slots.
- Each assignment is checked using `is_valid_assignment()`.
- Forward checking detects empty remaining domains and helps eliminate invalid paths.
- When an assignment fails, the algorithm reverses it and tries another candidate.

---

## 6. Bayesian Belief Network Design

The BBN is integrated into the scheduling process to evaluate the suitability of available time slots.

```mermaid
flowchart LR
    T["TimeOfDay<br/>morning / midday / afternoon"] --> SC["StudentComfort<br/>(hidden) high / low"]
    S["SessionType<br/>lecture / lab"] --> SC
    G["GroupLoad<br/>light / medium / heavy"] --> SC
    F["FacultyLoad<br/>light / medium / heavy"] --> FC["FacultyComfort<br/>(hidden) high / low"]
    SC --> Q["SlotQuality<br/>good / poor"]
    FC --> Q
```

The probability of a good slot is calculated using:

\[
P(good\mid t,s,g,f)=
\sum_{sc}\sum_{fc}
P(good\mid sc,fc)\cdot
P(sc\mid t,s,g)\cdot
P(fc\mid f)
\]

For laboratory sessions that occupy multiple periods, the individual period scores are averaged to obtain the final session score.

---

## 7. Data Design (Input JSON)

The application accepts scheduling information through a structured JSON dataset.

| Collection | Important Fields |
|---|---|
| `metadata` | college, semester, academic_year |
| `groups[]` | id, name, size |
| `slots[]` | id, day, period, start, end |
| `rooms[]` | id, name, type (classroom/lab), capacity, resources[], available_slots[] |
| `faculty[]` | id, name, department, available_slots[] |
| `subjects[]` | id, name, faculty_id, group_id, weekly_sessions, duration, room_type, required_capacity, required_resources[] |

These collections provide the information required to create session tasks, assign resources, and generate conflict-free timetables.

---

## 8. Deployment Architecture

The deployment architecture describes how the application moves from the developer's machine to the Kubernetes environment.

```mermaid
flowchart TB
    subgraph Dev[Developer workstation - Windows 11]
        SRC[Project source<br/>later: GitHub repo]
        subgraph JK[Jenkins 2.541 - Windows service :8080]
            PIPE[Pipeline job<br/>timetable-generator-cicd]
        end
        subgraph DD[Docker Desktop]
            REG[(Registry container<br/>timetable-registry<br/>localhost:5001)]
            subgraph KIND[kind cluster 'timetable' - Kubernetes v1.37]
                CP[control-plane node<br/>NodePort 30501 mapped to host]
                subgraph W[worker node]
                    P1[Pod: timetable-generator<br/>image 1.0.N]
                    P2[Pod: timetable-generator<br/>image 1.0.N]
                end
                SVC[Service NodePort 30501<br/>ClientIP affinity]
            end
        end
        BR[Browser<br/>http://localhost:30501]
    end
    SRC --> PIPE
    PIPE -- docker build/test/push --> REG
    PIPE -- kubectl apply / rollout --> KIND
    REG -- image pull --> P1 & P2
    BR --> CP --> SVC --> P1 & P2
```

The deployment environment consists of:

- A Windows 11 developer workstation.
- Jenkins running as a Windows service.
- Docker Desktop for building and managing containers.
- A local Docker registry available at `localhost:5001`.
- A kind Kubernetes cluster containing the timetable application.
- Two application pods managed through a Kubernetes Service.
- Browser access through NodePort 30501.

---

## 9. CI/CD Pipeline Design

The project automates its build, testing, and deployment process using Jenkins.

```mermaid
flowchart LR
    A[Checkout<br/>SCM or local folder] --> B[Unit Tests<br/>docker build --target test<br/>pytest, JUnit XML]
    B --> C[Build Image<br/>--target runtime<br/>tag 1.0.BUILD + latest<br/>OCI labels]
    C --> D[Push Versioned Image<br/>localhost:5001]
    D --> E[Deploy to Kubernetes<br/>kubectl apply<br/>rollout status]
    E --> F[Smoke Test<br/>/_stcore/health = 200]
    E -. rollout fails .-> R[kubectl rollout undo]
```

### Pipeline Stages

| Stage | Technology | Behaviour on Failure |
|---|---|---|
| Checkout | `checkout scm` (Git) or `robocopy` from `TIMETABLE_SOURCE_DIR` | Build stops if source files are unavailable. |
| Unit Tests | Docker `test` stage, pytest, `reports/junit.xml`, Jenkins JUnit trend | Build fails and no image is published. |
| Build Image | Docker `runtime` stage with `APP_VERSION`, `BUILD_REF`, `BUILD_DATE` arguments | Build process fails. |
| Push | Local registry `localhost:5001` with immutable `1.0.N` and moving `latest` tags | Build fails if image publishing is unsuccessful. |
| Deploy | `kubectl apply`, rendered image, change-cause annotation, `rollout status --timeout=180s` | Previous deployment is restored using automatic `rollout undo`. |
| Smoke Test | HTTP health check with retries and rollout history | Build is marked unsuccessful if the application is unhealthy. |

---

## 10. Docker Container Design

The Docker configuration uses a multi-stage build approach to separate dependency installation, testing, and production execution.

| Stage | Base Image | Included Components | Purpose |
|---|---|---|---|
| `base` | python:3.11-slim | Pinned `requirements.txt` | Common dependency layer with caching support |
| `test` | base | pytest and complete source code, including `tests/` | Executes automated tests during CI |
| `runtime` (default) | base | Python files, `data/`, `.streamlit/`, non-root `appuser` (UID 10001), HEALTHCHECK, and OCI labels | Runs the production application |

This structure keeps the runtime image focused on the files required to operate the application while maintaining a separate environment for testing.

---

## 11. Kubernetes Design

Kubernetes is used to manage the application deployment and provide service access.

| Kubernetes Object | Configuration and Purpose |
|---|---|
| Namespace `timetable` | Keeps the application's Kubernetes resources isolated. |
| Deployment `timetable-generator` | Runs 2 replicas with RollingUpdate (`maxSurge 1`, `maxUnavailable 0`). Includes readiness and liveness probes on `/_stcore/health`, resource requests of 100m/256Mi, limits of 500m/512Mi, non-root execution, and removal of all capabilities. `revisionHistoryLimit 10` supports rollback. |
| Service `timetable-generator` | Exposes the application using NodePort 30501 and enables `sessionAffinity: ClientIP` to maintain Streamlit session consistency across requests. |

The Kubernetes deployment provides controlled updates, health monitoring, resource management, and rollback support for the timetable application.
