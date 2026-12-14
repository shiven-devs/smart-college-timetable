# Viva Demo Script (≈ 10 minutes)

Before the viva: start Docker Desktop and check `kubectl --context kind-timetable get nodes` (2 Ready).
Open tabs: Jira board, Jenkins job, http://localhost:30501, a terminal.

| # | Who | Show | Say |
|---|---|---|---|
| 1 | Vikas | Jira: epics (WBS), backlog with story points, story map, active sprint board, burndown | "We planned with Scrum: WBS became epics, user stories were estimated with Planning Poker, 4 sprints." |
| 2 | Suyash | App → Overview → Generate Timetable (CSP only), statistics | "Backtracking with MCV/LCV and forward checking schedules all 12 sessions with zero clashes." |
| 3 | Shiven | Toggle *Use BBN slot ranking*, then *Compare CSP vs BBN*, then the BBN page | "The BBN only reorders valid slots. Average quality rises from 0.794 to 0.849 and afternoon sessions drop to 0." |
| 4 | Vishal | Upload a JSON with a bad faculty reference, then show the validation error. Results page shows the audit status | "Inputs are validated first, and every timetable is audited independently before export." |
| 5 | Vikas | Weekly grid filters, CSV download | |
| 6 | Shiven | Make a small visible change (e.g. sidebar text), then Jenkins **Build**; show the Stage View as it runs | "Each build tests in Docker, pushes image 1.0.N and rolls it out to Kubernetes." |
| 7 | Vishal | Terminal: `kubectl -n timetable get pods -w` during rollout; registry tag list | "maxUnavailable 0 gives zero downtime. Every version is kept in the registry." |
| 8 | Suyash | Refresh the app: sidebar shows the new `Build v1.0.N` and pod name. JUnit trend in Jenkins | |
| 9 | Shiven | `kubectl -n timetable rollout undo deployment/timetable-generator`, refresh the app | "Rollback is one command, or automatic if a rollout fails." |
| 10 | All | Jira: move the demo story to Done. (After the GitHub step: show commits/builds on the issue.) | |

Likely viva questions: Why CSP + backtracking instead of a greedy algorithm? What do MCV and LCV do? Why is the BBN a heuristic and not a
constraint? How are the BBN probabilities computed (marginalisation over hidden nodes)? What happens if tests fail in
Jenkins? Why multi-stage Docker? What is a readiness vs. liveness probe? How does a rolling update avoid downtime? How
did you validate AI-generated code?
