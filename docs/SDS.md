# Software Design Specification (SDS)
## Smart College Timetable Generator

Companion to [SRS.md](SRS.md). Diagrams are written in Mermaid. They render on GitHub, in VS Code (Markdown Preview Mermaid Support extension) and at https://mermaid.live, where you can export PNG/SVG for the report.

---

## 1. Architecture overview

Layered, modular monolith packaged as one container image:

| Layer | Module | Responsibility | Owner |
|---|---|---|---|
| Presentation | `app.py` | Streamlit UI, session state (`TimetableSessionStateManager`), pages, grids, comparison | Vikas |
| Orchestration | `timetable_utils.py` | `run_scheduling_pipeline()`: validate → schedule → audit; grid/CSV builders, config signature | Vikas |
| Domain: data | `data.py` | JSON loading, schema validation, normalisation into tasks/slots/rooms | Vishal |
| Domain: rules | `constraints.py` | `is_valid_assignment()` (used during search), `validate_timetable()` (independent audit), `validate_input_data()` | Vishal |
| Domain: search | `scheduler.py` | `generate_timetable()`: recursive backtracking with MCV, LCV, forward checking, node limit, optional `slot_scorer` | Suyash Pandey |
| Domain: preferences | `bbn.py` | BBN evidence discretisation, exact inference, `score_slot()` | Shiven Kumar |
| Delivery | `Dockerfile`, `Jenkinsfile`, `k8s/` | Container build, CI/CD pipeline, Kubernetes deployment | Suyash (Docker, kind), Vishal (Kubernetes manifests), Shiven (Jenkins) |

Key design decisions
* **Separation of search and verification.** The scheduler uses `is_valid_assignment()` while searching. A *separate* `validate_timetable()` audits the finished timetable. A bug in the search therefore cannot silently publish a clash (FR-11, NFR-2).
* **BBN as a value-ordering heuristic, not a constraint.** The BBN only *reorders* candidates that already satisfy every hard constraint, so it can improve quality but never break validity.
* **Dependency injection.** `run_scheduling_pipeline()` takes the scheduler and validators as parameters, so each module can be unit-tested in isolation with fakes.
* **Stateless server.** Each browser session's state lives in Streamlit session state, so pods are interchangeable. The Kubernetes Service uses `ClientIP` affinity to keep a browser on one pod.

---

## 2. Use-case diagram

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

## 3. Class diagram (core domain)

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

Status values of `ScheduleResult.status`: `SUCCESS`, `EMPTY_TASKS`, `INVALID_INPUT`, `UNSATISFIABLE`, `SEARCH_LIMIT_REACHED`.

## 4. Sequence diagram: generate a timetable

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

## 5. Activity diagram: CSP backtracking with BBN ranking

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
If the root call exhausts every candidate, the result is `UNSATISFIABLE`.

## 6. BBN design

```mermaid
flowchart LR
    T["TimeOfDay<br/>morning / midday / afternoon"] --> SC["StudentComfort<br/>(hidden) high / low"]
    S["SessionType<br/>lecture / lab"] --> SC
    G["GroupLoad<br/>light / medium / heavy"] --> SC
    F["FacultyLoad<br/>light / medium / heavy"] --> FC["FacultyComfort<br/>(hidden) high / low"]
    SC --> Q["SlotQuality<br/>good / poor"]
    FC --> Q
```

P(good | t, s, g, f) = Σ_sc Σ_fc P(good | sc, fc) · P(sc | t, s, g) · P(fc | f). Multi-period labs average the score over their occupied periods.

## 7. Data design (input JSON)

| Collection | Key fields |
|---|---|
| `metadata` | college, semester, academic_year |
| `groups[]` | id, name, size |
| `slots[]` | id, day, period, start, end |
| `rooms[]` | id, name, type (classroom/lab), capacity, resources[], available_slots[] |
| `faculty[]` | id, name, department, available_slots[] |
| `subjects[]` | id, name, faculty_id, group_id, weekly_sessions, duration, room_type, required_capacity, required_resources[] |

## 8. Deployment diagram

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

## 9. CI/CD pipeline design

```mermaid
flowchart LR
    A[Checkout<br/>SCM or local folder] --> B[Unit Tests<br/>docker build --target test<br/>pytest, JUnit XML]
    B --> C[Build Image<br/>--target runtime<br/>tag 1.0.BUILD + latest<br/>OCI labels]
    C --> D[Push Versioned Image<br/>localhost:5001]
    D --> E[Deploy to Kubernetes<br/>kubectl apply<br/>rollout status]
    E --> F[Smoke Test<br/>/_stcore/health = 200]
    E -. rollout fails .-> R[kubectl rollout undo]
```

| Stage | Tooling | Failure behaviour |
|---|---|---|
| Checkout | `checkout scm` (Git) or `robocopy` from `TIMETABLE_SOURCE_DIR` | Build fails if no source |
| Unit Tests | Docker `test` stage, pytest → `reports/junit.xml` → Jenkins JUnit trend | Build fails, no image is published |
| Build Image | Docker `runtime` stage, `APP_VERSION`, `BUILD_REF`, `BUILD_DATE` build args | Build fails |
| Push | Local registry `localhost:5001` (immutable `1.0.N` + moving `latest`) | Build fails |
| Deploy | `kubectl apply` with rendered image, change-cause annotation, `rollout status --timeout=180s` | Automatic `rollout undo` |
| Smoke Test | HTTP health check with retries, rollout history | Build fails (marked unhealthy) |

## 10. Container design

| Stage | Base | Contents | Purpose |
|---|---|---|---|
| `base` | python:3.11-slim | pinned `requirements.txt` | Shared, cached dependency layer |
| `test` | base | + pytest, full source incl. `tests/` | CI test execution |
| `runtime` (default) | base | `*.py`, `data/`, `.streamlit/` only; user `appuser` (UID 10001); HEALTHCHECK; OCI labels | Production image |

## 11. Kubernetes design

| Object | Key settings |
|---|---|
| Namespace `timetable` | Isolates the app's resources |
| Deployment `timetable-generator` | 2 replicas; RollingUpdate `maxSurge 1`, `maxUnavailable 0`; readiness + liveness probes on `/_stcore/health`; requests 100m/256Mi, limits 500m/512Mi; `runAsNonRoot`, drop ALL capabilities; `revisionHistoryLimit 10` for rollback |
| Service `timetable-generator` | NodePort 30501, `sessionAffinity: ClientIP` (Streamlit sessions are per-pod) |
