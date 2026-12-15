# Smart College Timetable Generator

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://smart-college-timetable-generator.streamlit.app/)

**Live Application:** https://smart-college-timetable-generator.streamlit.app/

## Project Overview

Smart College Timetable Generator is a web-based application developed using **Python and Streamlit**. It simplifies the process of creating college timetables by combining two AI-based techniques:

1. **Constraint Satisfaction Problem (CSP):** Uses recursive backtracking along with MCV/LCV heuristics and forward checking to satisfy all mandatory scheduling constraints. Implemented in `scheduler.py` and `constraints.py`.
2. **Bayesian Belief Network (BBN):** Evaluates scheduling preferences using plain Python and assigns comfort scores to available time slots. These scores help prioritize better slots during the scheduling process.

---

## Main Features

- **Automated Timetable Generation:** Creates schedules while avoiding faculty, classroom, and student-group conflicts.
- **Constraint Validation:** Checks room capacity, room types, required equipment, faculty availability, and consecutive periods for laboratory sessions.
- **BBN-Based Slot Selection:** Provides an optional slot-ranking mechanism through the sidebar option named "Use BBN slot ranking".
- **Schedule Verification:** Independently checks every generated timetable using `constraints.validate_timetable()` before showing or exporting it.
- **Interactive Dashboard (`app.py`):**
  - Clean light-themed interface with a dark sidebar.
  - Dashboard containing KPI cards, input validation, subject distribution, and faculty workload.
  - Dedicated sections for Slots & Groups, Subjects & Faculty, and Rooms & Labs.
  - Visual availability matrix for faculty using `✓` and `–` indicators.
  - Support for uploading custom JSON datasets.
  - Separate Bayesian Network page with an SVG architecture diagram.
  - Interactive slot score calculator with all four marginalization terms.
  - Conditional Probability Tables (CPTs) displayed using heatbars.
  - Option to compare CSP and CSP + BBN scheduling results.
  - Automatic detection of outdated schedules when inputs or BBN settings change.
  - Weekly timetable visualization with filters for Student Group, Faculty, Room, and Master Combined view.
  - Displays LAB 1/2 and LAB 2/2 indicators, BBN scores, and horizontal score bars.
  - Supports detailed timetable viewing and CSV downloading.

---

## Bayesian Belief Network Architecture

The Bayesian Belief Network evaluates how suitable a particular time slot is for students and faculty.

```mermaid
flowchart LR
    T["TimeOfDay<br/>(morning, midday, afternoon)"] --> SC["StudentComfort<br/>[Hidden: high, low]"]
    S["SessionType<br/>(lecture, lab)"] --> SC
    G["GroupLoad<br/>(light, medium, heavy)"] --> SC
    F["FacultyLoad<br/>(light, medium, heavy)"] --> FC["FacultyComfort<br/>[Hidden: high, low]"]
    SC --> SQ["SlotQuality<br/>[Output: good, poor]"]
    FC --> SQ
```

### Description of Network Nodes

| Layer | Node | Possible States | Description |
|---|---|---|---|
| Evidence | `TimeOfDay` | morning, midday, afternoon | Periods 1–2 are morning, Period 3 is midday, and Periods 4+ are afternoon. |
| Evidence | `SessionType` | lecture, lab | Identifies whether the session is a classroom lecture or practical lab. |
| Evidence | `GroupLoad` | light, medium, heavy | Based on the number of periods already assigned to a student group that day: 0–1, 2, and 3+. |
| Evidence | `FacultyLoad` | light, medium, heavy | Based on the faculty member's existing daily workload: 0–1, 2, and 3+. |
| Hidden | `StudentComfort` | high, low | Calculated using TimeOfDay, SessionType, and GroupLoad. |
| Hidden | `FacultyComfort` | high, low | Determined by FacultyLoad. |
| Output | `SlotQuality` | good, poor | Represents the final slot quality based on both comfort nodes. |

**Probability Assumptions:** The CPT values defined in `bbn.py` are manually selected using academic scheduling intuition. They are heuristic assumptions and are not trained using historical timetable data.

### Probability Calculation

For every possible time slot, the application calculates the probability that the slot will be considered good.

The calculation considers all four possible combinations of the two hidden variables:

\[
P(\text{SlotQuality}=\text{good}\mid t,s,g,f)
\]

\[
=\sum_{sc \in \{high,low\}}\sum_{fc \in \{high,low\}}
P(good\mid sc,fc)\cdot P(sc\mid t,s,g)\cdot P(fc\mid f)
\]

- **Laboratory Sessions:** When a lab occupies multiple periods, its final score is calculated by taking the average of the scores for all occupied periods.

**Example of Slot Score Comparison:**

| Scheduling Conditions | BBN Score |
|---|---:|
| Morning lecture with light student and faculty workload | 0.8822 |
| Afternoon lecture with heavy student and faculty workload | 0.3282 |

### Performance on the Default Dataset

The following results were obtained using `data/sample_data.json`.

| Scheduling Mode | Hard Conflicts | Sessions | Average BBN Score | Minimum Session Score | Afternoon (P4) Sessions |
|---|---:|---:|---:|---:|---:|
| CSP Backtracking Only (`use_bbn=False`) | 0 | 12/12 | 0.7940 | 0.6690 | 6 (4 lectures + 2 labs) |
| **CSP with BBN Ranking (`use_bbn=True`)** | **0** | **12/12** | **0.8494 (+6.98%)** | **0.7674 (+14.71%)** | **0 (100% eliminated)** |

The comparison shows that adding BBN-based slot ranking improves the average and minimum comfort scores while maintaining zero hard-constraint conflicts.

---

## Steps to Operate the Application

1. **Open the Dashboard:** Start by checking the default dataset and the available timetable statistics. A custom JSON dataset can also be uploaded through the sidebar.
2. **Modify Scheduling Inputs:** If required, visit Slots & Groups, Subjects & Faculty, and Rooms & Labs to update periods, courses, laboratory durations, room capacities, and faculty availability.
3. **Check Bayesian Network:** Navigate to the Bayesian Network (BBN) section to view its architecture, experiment with the interactive slot score calculator, and examine the CPT tables.
4. **Create and Compare Timetables:** Go to Generate Timetable and select Compare CSP vs. BBN Side-by-Side. Enable or disable BBN slot ranking and use Generate / Regenerate Timetable to create the schedule.
5. **Analyze and Export:** View the generated timetable using different filters, check individual session scores, and export the final schedule using Download Timetable CSV.

---

## Project Directory Structure

```text
smart_college_timetable/
├── .streamlit/
│   └── config.toml
├── data/
│   └── sample_data.json
├── tests/
│   ├── test_bbn.py
│   ├── test_constraints.py
│   ├── test_frontend_integration.py
│   └── test_scheduler.py
├── app.py
├── bbn.py
├── constraints.py
├── data.py
├── scheduler.py
├── timetable_utils.py
├── requirements.txt
├── requirements-dev.txt
├── Dockerfile
├── Jenkinsfile
├── k8s/
│   ├── app.yaml
│   ├── kind-cluster.yaml
│   └── setup-local-cluster.ps1
├── jenkins/
│   └── configure_jenkins.py
├── jira/
│   ├── backlog.json
│   ├── setup_jira.py
│   ├── generate_pm_doc.py
│   └── jira-import.csv
├── docs/
├── LICENSE
└── README.md
```

### Important Files

- `app.py` – Handles the Streamlit frontend and user interactions.
- `bbn.py` – Contains the Bayesian Belief Network implementation.
- `constraints.py` – Validates all mandatory timetable constraints.
- `data.py` – Loads JSON files, validates schemas, and normalizes input data.
- `scheduler.py` – Implements recursive CSP backtracking with forward checking and optional slot scoring.
- `timetable_utils.py` – Provides scheduling pipeline operations, timetable grids, and CSV export.
- `requirements.txt` – Contains the required application dependencies.
- `requirements-dev.txt` – Includes testing dependencies such as pytest.

The project also contains automated tests, Docker configuration, Jenkins pipeline files, Kubernetes deployment manifests, Jira project-management resources, and technical documentation.

---

## CI/CD and Deployment

The application uses a CI/CD pipeline based on **Jenkins, Docker, and Kubernetes**.

| Component | Configuration |
|---|---|
| Jenkins Job | `timetable-generator-cicd` |
| Jenkins URL | http://localhost:8080 |
| Pipeline Stages | Checkout → Unit Tests → Docker Image Build → Push → Kubernetes Deployment → Smoke Test |
| Docker Registry | `localhost:5001/timetable-generator:1.0.<build>` |
| Kubernetes Namespace | `timetable` |
| Application Replicas | 2 |
| Kubernetes Application URL | http://localhost:30501 |

The Jenkins pipeline performs automated testing, builds the Docker image, pushes it to the local registry, deploys the application to a local kind Kubernetes cluster, and runs a smoke test. Rolling deployment and automatic rollback are also configured.

### Commands to Configure and Run the Pipeline

```powershell
powershell -ExecutionPolicy Bypass -File k8s\setup-local-cluster.ps1

python jenkins\configure_jenkins.py --build
```

For additional deployment instructions, refer to `docs/devops-setup.md`.

### Project Documentation

- Software Requirements Specification: `docs/SRS.md`
- Software Design and UML: `docs/SDS.md`
- Project Planning and Sprint Details: `docs/project-management.md`
- AI Usage Information: `docs/ai-usage-log.md`
- Individual Contributions: `docs/individual-contributions.md`
- Project Demonstration Guide: `docs/demo-script.md`

---

## Running the Project Locally

First, install the required Python packages:

```bash
pip install -r requirements.txt
```

After installation, launch the Streamlit application:

```bash
streamlit run app.py
```

---

## Running Automated Tests

The project includes **44 automated tests** covering the main application components.

Run the test suite using:

```bash
python -m unittest discover -s tests -v
```

Alternatively, execute the tests through Docker, following the same approach used in Jenkins:

```bash
docker build --target test -t timetable-generator:test . && docker run --rm timetable-generator:test
```

---

## Deploying on Streamlit Community Cloud

Follow these steps to publish the application online:

1. Visit [Streamlit Community Cloud](https://share.streamlit.io/) and log in using your GitHub account.
2. Choose **Create app** and then select **Deploy a public app from GitHub**.
3. Enter the following repository details:

   - **Repository:** `Abdullahsaadsharief/Smart-College-Timetable-Generator`
   - **Branch:** `main`
   - **Main File:** `app.py`

4. Click **Deploy!** to start the deployment.

Streamlit Community Cloud automatically installs the packages listed in `requirements.txt` and launches the application using the configured entry point.

Whenever new commits are pushed to the `main` branch, the deployed application is automatically updated.
