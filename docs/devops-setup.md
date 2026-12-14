# DevOps Setup & Runbook
## Jenkins → Docker → Registry → Kubernetes (kind)

Everything below has been set up and verified on the team's Windows 11 machine (Jenkins 2.541.1, Docker 29.1.3, kind v0.33 / Kubernetes v1.37).
The commands are re-runnable and safe to repeat.

| Component | Where | Notes |
|---|---|---|
| Jenkins | http://localhost:8080, job **timetable-generator-cicd** | Windows service (LocalSystem) |
| Image registry | `localhost:5001` (container `timetable-registry`) | `curl http://localhost:5001/v2/timetable-generator/tags/list` |
| Kubernetes | kind cluster **timetable** (control-plane + worker), kubectl context `kind-timetable` | `k8s/kind-cluster.yaml` |
| Application | **http://localhost:30501** | namespace `timetable`, 2 replicas |
| Secrets | `.secrets/` (git- and docker-ignored) | `jenkins.env`, `jira.env`, `kubeconfig-timetable.yaml` |

---

## 1. One-time setup (already done)

```powershell
# 1. Kubernetes cluster + local registry (also writes .secrets\kubeconfig-timetable.yaml)
powershell -ExecutionPolicy Bypass -File k8s\setup-local-cluster.ps1

# 2. Jenkins: plugins, kubeconfig credential, TIMETABLE_SOURCE_DIR, pipeline job
#    needs .secrets\jenkins.env with JENKINS_URL / JENKINS_USER / JENKINS_TOKEN
python jenkins\configure_jenkins.py
```

`configure_jenkins.py` does the following:
* installs plugins: Pipeline, Stage View, Pipeline Graph View, JUnit, Credentials Binding, Plain Credentials, Timestamper, Git, GitHub
* creates the Secret-file credential **`kubeconfig-timetable`**, which the pipeline uses through `withCredentials`, so the kubeconfig is never written into the job
* sets the global env var **`TIMETABLE_SOURCE_DIR`** to this folder. It is used only while the job has no Git SCM.
* creates or updates the Pipeline job from the project `Jenkinsfile`

## 2. Run the pipeline

* Jenkins UI: **timetable-generator-cicd → Build with Parameters → DEPLOY ✔ → Build**
* or from a terminal, which also re-syncs the Jenkinsfile into the job:
  ```powershell
  python jenkins\configure_jenkins.py --build-only
  ```

Stages: **Checkout → Unit Tests → Build Image → Push Versioned Image → Deploy to Kubernetes → Smoke Test**.
Each build N produces image `localhost:5001/timetable-generator:1.0.N`, a JUnit report (44 tests), archived artefacts
(`reports/junit.xml`, `reports/k8s-rendered.yaml`) and a Kubernetes revision annotated *"Jenkins build #N - image 1.0.N"*.
The app sidebar shows `Build v1.0.N · ref local-N · host <pod-name>`.

> While there is no Git SCM, the job holds a copy of the Jenkinsfile. If you edit `Jenkinsfile`, re-run
> `python jenkins\configure_jenkins.py --build-only` (or `--skip-plugins`) to sync it.

## 3. Useful commands (evidence for the report)

```powershell
kubectl config use-context kind-timetable
kubectl -n timetable get deploy,rs,pods,svc -o wide          # replicas, pods per node
kubectl -n timetable rollout history deployment/timetable-generator
kubectl -n timetable describe deployment timetable-generator  # probes, strategy, image
kubectl -n timetable logs deploy/timetable-generator
curl.exe http://localhost:5001/v2/timetable-generator/tags/list   # versioned images
docker image inspect localhost:5001/timetable-generator:latest --format "{{json .Config.Labels}}"
```

## 4. Demonstrations for the viva

**Rolling update with zero downtime.** Make a visible change, for example a sidebar label in `app.py`, and run a build. Watch
`kubectl -n timetable get pods -w`: a new pod becomes Ready before an old one terminates. The sidebar build number changes.

**Rollback to the previous version:**
```powershell
kubectl -n timetable rollout undo deployment/timetable-generator              # previous revision
kubectl -n timetable rollout undo deployment/timetable-generator --to-revision=2
```

**Failing tests stop the pipeline.** Temporarily break an assertion in `tests/`, then build. *Unit Tests* fails, the JUnit report shows the failure,
and no image is pushed or deployed. Revert the change and build again.

**Self-healing.** `kubectl -n timetable delete pod <pod-name>`, and the Deployment immediately creates a replacement.

**Scaling.** `kubectl -n timetable scale deployment/timetable-generator --replicas=3`

## 5. After a reboot

1. Start **Docker Desktop**. The registry has `--restart=always`, and kind nodes restart with Docker.
2. Check: `kubectl --context kind-timetable get nodes` shows both nodes Ready. If not:
   `docker start timetable-control-plane timetable-worker`.
3. Jenkins starts automatically (Windows service).

## 6. Switching to GitHub later (TS-06)

1. Push the project to GitHub (`.secrets/` is ignored, so never commit tokens).
2. Jenkins job → **Configure → Pipeline → Definition: Pipeline script from SCM → Git**, repository URL, branch `*/main`,
   Script Path `Jenkinsfile`. Add a GitHub credential if the repo is private.
3. Trigger: **GitHub hook trigger for GITScm polling**. This needs a public URL (e.g. ngrok) for the webhook, or use **Poll SCM** `H/5 * * * *`.
4. Nothing in the Jenkinsfile changes. `checkout scm` is used automatically, and the image's `BUILD_REF` becomes the short commit SHA.
5. Optional: remove `TIMETABLE_SOURCE_DIR` from *Manage Jenkins → System → Global properties*.

## 7. Optional public cloud deployment

The same image runs on any free container host. **Streamlit Community Cloud** (free) deploys straight from the GitHub repo
(`app.py`, see README). **Render** / **Railway** free tiers can deploy from the Dockerfile. Do this once GitHub is set up.

## 8. Troubleshooting

| Symptom | Fix |
|---|---|
| `ImagePullBackOff` on pods | Re-run `k8s\setup-local-cluster.ps1`, which rewrites the registry mirror config on the nodes |
| Jenkins: `docker: error during connect` | Docker Desktop not running. Start it. |
| Jenkins: kubectl `connection refused` | Cluster not running (`docker start timetable-control-plane timetable-worker`). If the API port changed, re-run the setup script, then `python jenkins\configure_jenkins.py --skip-plugins` to refresh the credential. |
| Port 30501 busy | Another service uses it. Change `nodePort` in `k8s/app.yaml` and `hostPort` in `k8s/kind-cluster.yaml`, then recreate the cluster. |
| Start from scratch | `kind delete cluster --name timetable; docker rm -f timetable-registry`, then the steps in section 1 |
