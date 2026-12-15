# CharacterForge

**SDI 4213-980 — DevOps: CI/CD | Final Project**  
**Repository:** [mcmillanam/CharacterForge](https://github.com/mcmillanam/CharacterForge)  
**CI/CD:** [GitHub Actions](https://github.com/mcmillanam/CharacterForge/actions)  
**Registry:** [CharacterForge container package](https://github.com/users/mcmillanam/packages/container/characterforge)

CharacterForge is a web-based RPG character manager that supports creating, viewing, editing, leveling up, and deleting characters. Character statistics are stored in PostgreSQL. The project demonstrates containerization, automated testing, security scanning, registry publishing, Kubernetes orchestration, persistent storage, recovery, and infrastructure as code.

## 1. Architecture

```mermaid
flowchart TD
    Git[GitHub repository] --> CI[GitHub Actions: lint, test, build, scan]
    CI -->|All gates pass on main| GHCR[GitHub Container Registry]
    CI -->|Check fails| Block[Publishing blocked]
    GHCR --> A1
    GHCR --> A2
    Browser[Browser: localhost:8081] --> PF[kubectl port-forward]
    PF --> SVC[CharacterForge Service: 80]
    subgraph K8s[Minikube - characterforge namespace]
      SVC --> A1[App replica 1: 8080]
      SVC --> A2[App replica 2: 8080]
      CM[ConfigMap] -.-> A1
      CM -.-> A2
      Secret[Secret] -.-> A1
      Secret -.-> A2
      A1 --> DBsvc[PostgreSQL Service: 5432]
      A2 --> DBsvc
      DBsvc --> DB[PostgreSQL 18.6]
      CM -.-> DB
      Secret -.-> DB
      DB --> PVC[1 GiB PVC]
    end
```

The Flask API is served by Waitress and runs as UID/GID `10001`. The Kubernetes application tier has two replicas, with one shared PostgreSQL instance backed by a persistent volume. The application Service is a ClusterIP Service; port forwarding provides local browser access. The `/healthz` endpoint reports process health and `/ready` checks database connectivity. A one-time Kubernetes Job initializes the database schema.

## 2. Prerequisites

The project was developed on Windows using PowerShell and Docker Desktop in Linux-container mode. The following versions were used or verified during development. Install the required tools before proceeding; OpenTofu is only needed for the optional bonus path.

| Tool | Version used |
| --- | --- |
| Git | Installed (verify with `git --version`) |
| Python | 3.14.7 |
| Docker Engine | 29.8.1 |
| Docker Compose | Compose v2 CLI (verify with `docker compose version`) |
| Minikube | 1.39.0, Docker driver |
| Kubernetes server | 1.37.0 |
| kubectl | 1.36.1 |
| Kustomize | 5.8.1 (included in kubectl) |
| Kubernetes container runtime | containerd 2.3.4 |
| PostgreSQL image | `postgres:18.6-alpine` |
| OpenTofu (optional) | 1.13.9 |
| OpenTofu Kubernetes provider | 3.0.1 |

Python dependencies are specified in `requirements.txt` and `requirements-dev.txt`. The CI workflow uses Trivy for container vulnerability scanning; a separate local Trivy installation is not required to reproduce the GitHub Actions checks.

Verify the installed tools:

```powershell
git --version
python --version
docker version
docker compose version
minikube version
kubectl version --client
# Optional
tofu version
```

## 3. Clone the repository

```powershell
git clone https://github.com/mcmillanam/CharacterForge.git
Set-Location CharacterForge
```

Run the remaining commands from the repository root unless otherwise specified. Docker Desktop must be running.

## 4. Local development and automated tests

This section is independent of Kubernetes. The local Compose database and the Kubernetes database do not share records or storage.

### Create the local environment

On a fresh clone, create the ignored `.env` file from the example and replace its placeholder with a generated password:

```powershell
Copy-Item .env.example .env
$dbPassword = [guid]::NewGuid().ToString('N')
(Get-Content .env) -replace '^POSTGRES_PASSWORD=.*$', "POSTGRES_PASSWORD=$dbPassword" | Set-Content -Encoding ascii .env
Remove-Variable dbPassword

git check-ignore .env
```

The local database uses `127.0.0.1:5433`, database `characterforge`, and user `characterforge`. Keep the generated password out of Git, screenshots, and logs. Do not regenerate it for an existing initialized database volume.

### Start PostgreSQL and initialize the schema

```powershell
docker compose up -d postgres
docker compose ps
```

Wait until PostgreSQL reports `healthy`. Then create the virtual environment and install the pinned dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pip check
python -m app.db
```

Start the application:

```powershell
python -m app.server
```

Open <http://localhost:8080>. Create a character and verify that it appears in the dashboard. In another terminal:

```powershell
Invoke-RestMethod http://localhost:8080/healthz
Invoke-RestMethod http://localhost:8080/ready
Invoke-RestMethod http://localhost:8080/api/characters
```

Expected health responses: `healthy` and `ready`.

### Run the test suite

The integration tests use a separate database, `characterforge_test`, to avoid modifying the development records. Create it once on a fresh local PostgreSQL instance:

```powershell
docker compose exec postgres createdb -U characterforge characterforge_test
```

If the database already exists, skip the creation command. With the virtual environment active and local PostgreSQL running:

```powershell
ruff check app tests
ruff format --check app tests
python -m pytest
```

Tests cover application health, character operations, input validation and database dependency failure. The GitHub Actions workflow provisions its own temporary test database.

## 5. Build and run the Docker application

Stop the locally running Waitress server with Ctrl+C before starting the containerized application on port 8080.

```powershell
docker build -t characterforge:v1.0.1 .
docker images characterforge
docker compose config --quiet
docker compose up -d app
docker compose ps
```

If starting Compose directly without completing Section 4, first create `.env`, start the database, wait until healthy, and initialize the schema with `docker compose run --rm app python -m app.db`.

Open <http://localhost:8080> and verify the endpoints:

```powershell
Invoke-RestMethod http://localhost:8080/healthz
Invoke-RestMethod http://localhost:8080/ready
docker compose exec app id
docker compose exec app grep -E '^(Name|Uid|Gid):' /proc/1/status
```

The application process should run with UID/GID `10001`, not root. The multi-stage Dockerfile uses `python:3.14.7-slim` and installs production dependencies into a virtual environment. Both build and runtime pip installations were upgraded to `26.3.1` to remediate a vulnerable bundled certifi dependency. The PostgreSQL 18 volume is mounted at `/var/lib/postgresql`.

## 6. CI/CD and published image

The workflow in `.github/workflows/ci.yml` runs on pushes to `main` and pull requests targeting `main`. It installs dependencies, checks linting and formatting, runs automated tests against PostgreSQL, builds the Docker image, scans it with Trivy, and blocks publishing if critical vulnerabilities are found. The publishing job runs only after successful checks on a push to `main` and uses the built-in GitHub token with package-write permission scoped to that job.

The verified deployment image is public and can be pulled without registry credentials:

```powershell
docker pull ghcr.io/mcmillanam/characterforge:sha-7db2b336febef64e9da4ccd2b67a4f99ec9fd606
```

The workflow also publishes a moving `main` tag. Kubernetes manifests intentionally reference the commit-specific tag above, so subsequent documentation-only commits do not change the image already deployed. If using a fork or a different published image, update both `k8s/deployment.yaml` and `k8s/db-init-job.yaml` consistently.

## 7. Kubernetes deployment from a clean clone

Choose either the standard YAML deployment (Section 7) or the OpenTofu-assisted deployment (Section 10). Do not apply both management paths to the ConfigMap and application Service in the same namespace.

### 7.1 Start Minikube

```powershell
minikube start -p minikube --driver=docker --container-runtime=containerd --kubernetes-version=v1.37.0
kubectl config use-context minikube
minikube status
kubectl version
kubectl get nodes
kubectl get storageclass
```

The node must be `Ready`. The manifests use the `standard` Minikube storage class (`k8s.io/minikube-hostpath`). If reconnecting to an existing stopped profile, `minikube start -p minikube` restarts it; `minikube update-context -p minikube` refreshes stale connection details if necessary.

### 7.2 Create the namespace and real Secret

```powershell
kubectl apply -f k8s/namespace.yaml
$dbPassword = [guid]::NewGuid().ToString('N')
kubectl create secret generic characterforge-secret --namespace characterforge --from-literal="POSTGRES_PASSWORD=$dbPassword"
Remove-Variable dbPassword
kubectl get secret characterforge-secret -n characterforge
```

Run Secret creation only once for a fresh namespace. If the Secret already exists, retain it unless performing a deliberate password rotation that also updates PostgreSQL. The committed `k8s/secret-template.yaml` contains a placeholder and must **not** be applied. Do not print the real Secret or commit it in plaintext or Base64 form. Kubernetes Secrets separate sensitive values from ordinary configuration; they are not automatically encrypted at rest in every cluster.

### 7.3 Deploy configuration, storage, and PostgreSQL

```powershell
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/pvc.yaml
kubectl apply -f k8s/postgres.yaml
kubectl rollout status deployment/postgres -n characterforge --timeout=180s
kubectl get pods,svc,pvc -n characterforge
```

Verify that PostgreSQL is running and the 1 GiB PVC is `Bound` before proceeding.

### 7.4 Initialize the database schema

```powershell
kubectl apply -f k8s/db-init-job.yaml
kubectl wait --for=condition=complete job/characterforge-db-init -n characterforge --timeout=180s
kubectl logs job/characterforge-db-init -n characterforge
kubectl exec -n characterforge deployment/postgres -- psql -U characterforge -d characterforge -c '\dt'
```

The Job should complete successfully and the `characters` table should exist. A completed Job pod showing `0/1 Completed` is normal. The initialization step runs before application deployment to avoid concurrent schema creation.

### 7.5 Deploy the application

```powershell
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl rollout status deployment/characterforge -n characterforge --timeout=180s
```

The Deployment maintains two replicas. The application Service routes internal port 80 to application port 8080. Liveness probes check `/healthz`; readiness probes check `/ready`. The containers run as non-root with privilege escalation disabled, dropped Linux capabilities, and a RuntimeDefault seccomp profile.

### 7.6 Kustomize

The complete set of eight non-Secret resources can be rendered and validated together:

```powershell
kubectl kustomize k8s/
kubectl apply -k k8s/ --dry-run=server
```

For a standard YAML-managed installation, after the Secret has been created and the initial database setup has completed, `kubectl apply -k k8s/` can reconcile the full manifest set. Use the staged first-install sequence above because Kustomize does not wait for the database initialization Job before creating application pods. Do not apply the entire bundle to an OpenTofu-managed installation.

## 8. Verify and access the Kubernetes application

```powershell
kubectl get deployments -n characterforge
kubectl get pods,svc,pvc,jobs -n characterforge
kubectl get configmap,secret -n characterforge
kubectl get endpointslices -n characterforge -l kubernetes.io/service-name=characterforge
kubectl describe deployment characterforge -n characterforge
kubectl exec -n characterforge deployment/characterforge -- id
```

Expected results: two ready application replicas, one ready PostgreSQL replica, two application endpoints, a Bound PVC, and a completed initialization Job. The application process runs as UID/GID 10001.

In a separate PowerShell terminal, start port forwarding:

```powershell
kubectl port-forward -n characterforge svc/characterforge 8081:80
```

Leave the terminal running and open <http://localhost:8081>. In another terminal:

```powershell
Invoke-RestMethod http://localhost:8081/healthz
Invoke-RestMethod http://localhost:8081/ready
Invoke-RestMethod http://localhost:8081/api/characters
```

Create a character through the dashboard, then confirm that it exists in PostgreSQL:

```powershell
kubectl exec -n characterforge deployment/postgres -- psql -U characterforge -d characterforge -c 'SELECT id, name, level, created_at FROM characters;'
```

A fresh installation starts with an empty database; the evidence record Aetherion must be created through the application if reproducing the test. The original local Compose database is separate.

## 9. Reliability, recovery, and operations

### Application availability and self-healing

Port forwarding selects a particular pod, so it is not a suitable endpoint for testing Service-level availability during pod deletion. Use a temporary in-cluster client instead. Create the client:

```powershell
kubectl run availability-client -n characterforge --image=ghcr.io/mcmillanam/characterforge:sha-7db2b336febef64e9da4ccd2b67a4f99ec9fd606 --restart=Never --command -- sleep 3600
kubectl wait --for=condition=Ready pod/availability-client -n characterforge --timeout=120s
```

In a PowerShell terminal at the repository root, continuously query the actual Service and record the results:

```powershell
@'
import urllib.request
import json
import time
from datetime import datetime, timezone

url = 'http://characterforge.characterforge.svc.cluster.local/api/characters'
success = failed = 0
for i in range(120):
    stamp = datetime.now(timezone.utc).strftime('%H:%M:%S UTC')
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            records = json.load(response)
            print(f'{stamp} | Request {i+1:03} | HTTP {response.status} | {len(records)} character(s) | SUCCESS', flush=True)
            success += 1
    except Exception as error:
        failed += 1
        print(f'{stamp} | FAILED | {error}', flush=True)
    time.sleep(1)
print(f'Successful requests: {success}')
print(f'Failed requests: {failed}')
print(f'Availability: {100 * success / (success + failed):.2f}%')
raise SystemExit(1 if failed else 0)
'@ | kubectl exec -i -n characterforge availability-client -- python -u -
```

While requests are running, use a second terminal to delete exactly one application pod:

```powershell
kubectl get pods -n characterforge -l app=characterforge
$oldPod = kubectl get pods -n characterforge -l app=characterforge -o jsonpath='{.items[0].metadata.name}'
Write-Host "Deleting $oldPod at $([DateTime]::UtcNow.ToString('HH:mm:ss')) UTC"
kubectl delete pod $oldPod -n characterforge --wait=false
kubectl rollout status deployment/characterforge -n characterforge --timeout=180s
kubectl get pods -n characterforge -l app=characterforge
kubectl get deployments -n characterforge
```

The recorded experiment completed **120 successful requests, zero failures, and 100% observed availability**, with a new application pod created automatically and two ready replicas restored. This is an experimental result, not a guarantee for every failure scenario. See `evidence/availability-test.txt` and Screenshots 14–15.

### PostgreSQL persistence

After the availability test finishes, verify an identifiable character exists. Record its ID, level, timestamp and PVC volume name before deleting the database pod:

```powershell
$oldDbPod = kubectl get pods -n characterforge -l app=postgres -o jsonpath='{.items[0].metadata.name}'
$originalVolume = kubectl get pvc postgres-pvc -n characterforge -o jsonpath='{.spec.volumeName}'
kubectl exec -n characterforge deployment/postgres -- psql -U characterforge -d characterforge -c 'SELECT id, name, level, created_at FROM characters;'
kubectl delete pod $oldDbPod -n characterforge
kubectl rollout status deployment/postgres -n characterforge --timeout=180s
kubectl wait --for=condition=Ready pod -l app=characterforge -n characterforge --timeout=180s
kubectl get pods -n characterforge -l app=postgres
kubectl get pvc -n characterforge
$newVolume = kubectl get pvc postgres-pvc -n characterforge -o jsonpath='{.spec.volumeName}'
Write-Host "Same volume: $($originalVolume -eq $newVolume)"
kubectl exec -n characterforge deployment/postgres -- psql -U characterforge -d characterforge -c 'SELECT id, name, level, created_at FROM characters;'
```

The recorded experiment preserved Aetherion (ID 1, level 10, created `2026-12-15 02:20:01.342712+00`) on the same volume after a new PostgreSQL pod started. A temporary database interruption is expected because PostgreSQL has only one replica. Never delete the PVC as part of this test.

Remove the temporary client after testing:

```powershell
kubectl delete pod availability-client -n characterforge
```

### Operational commands

```powershell
kubectl logs -n characterforge -l app=characterforge --prefix=true --tail=20
kubectl logs deployment/postgres -n characterforge --tail=20
$appPod = kubectl get pods -n characterforge -l app=characterforge -o jsonpath='{.items[0].metadata.name}'
kubectl describe pod $appPod -n characterforge
kubectl get events -n characterforge --sort-by=.lastTimestamp
kubectl top pods -n characterforge
kubectl top nodes
```

If metrics are unavailable, enable Minikube's Metrics Server and wait for its Deployment to become ready. Retry `kubectl top` after metrics have been collected:

```powershell
minikube addons enable metrics-server
kubectl rollout status deployment/metrics-server -n kube-system --timeout=180s
```

| Symptom | Diagnosis / action |
| --- | --- |
| Connection refused by Kubernetes API | Check `minikube status`; restart the profile and refresh its context if necessary. |
| ImagePullBackOff | Verify the image tag, package visibility, and network connectivity; inspect pod Events. |
| PVC Pending | Check `kubectl get storageclass` and PVC description. |
| Readiness HTTP 503 | Inspect PostgreSQL health and application logs. Readiness depends on the database; liveness does not. |
| Port 8081 already in use | Check the existing port-forward terminal and `Get-NetTCPConnection -LocalPort 8081 -State Listen`. Reuse it if working, or choose another free port. |
| Port forward disconnects after pod deletion | Start a new port-forward session after recovery. |
| Critical Trivy finding | Upgrade/remediate the affected package, rebuild, and rescan. Do not bypass the gate. |

## 10. Optional bonus: OpenTofu infrastructure as code

OpenTofu manages the application ConfigMap and ClusterIP Service with the Kubernetes provider. It does not manage database credentials, Deployments, or the PVC. The configuration adds a `app.kubernetes.io/managed-by=OpenTofu` label to each resource and protects them against accidental destruction through `prevent_destroy`.

Files in `infrastructure/`:

- `versions.tf`: OpenTofu and pinned Kubernetes provider requirements; kubeconfig connection.
- `variables.tf`: kubeconfig path, context and namespace inputs.
- `main.tf`: ConfigMap and Service declarations.
- `outputs.tf`: resource names, namespace, ClusterIP and Service port.
- `.terraform.lock.hcl`: provider dependency lock file.

### Option B: Provision from scratch using OpenTofu

For a fresh cluster/namespace, follow Sections 7.1 and 7.2 to start Minikube and create the namespace and real Secret. **Do not apply `configmap.yaml` or `service.yaml` manually.** Instead run:

```powershell
tofu -chdir=infrastructure init
tofu -chdir=infrastructure validate
tofu -chdir=infrastructure plan "-out=characterforge.tfplan"
tofu -chdir=infrastructure show characterforge.tfplan
```

On a clean installation, review the plan for two resources to add and zero to destroy. Apply the reviewed saved plan:

```powershell
tofu -chdir=infrastructure apply characterforge.tfplan
```

Then deploy the remaining YAML resources only:

```powershell
kubectl apply -f k8s/pvc.yaml
kubectl apply -f k8s/postgres.yaml
kubectl rollout status deployment/postgres -n characterforge --timeout=180s
kubectl apply -f k8s/db-init-job.yaml
kubectl wait --for=condition=complete job/characterforge-db-init -n characterforge --timeout=180s
kubectl apply -f k8s/deployment.yaml
kubectl rollout status deployment/characterforge -n characterforge --timeout=180s
```

Continue with verification in Section 8. The application Service already exists because OpenTofu created it. Do not apply the entire Kustomize bundle in this mode.

### Import an existing standard deployment instead

This is the path used during development. Do not import resources again if they are already in the current OpenTofu state.

```powershell
tofu -chdir=infrastructure init
tofu -chdir=infrastructure validate
tofu -chdir=infrastructure import kubernetes_config_map_v1.characterforge characterforge/characterforge-config
tofu -chdir=infrastructure import kubernetes_service_v1.characterforge characterforge/characterforge
tofu -chdir=infrastructure state list
tofu -chdir=infrastructure plan "-out=characterforge.tfplan"
tofu -chdir=infrastructure show characterforge.tfplan
```

The demonstrated import plan showed 0 additions, 2 in-place changes, and 0 destructions. The changes were management labels and a Service provider default. Review the actual plan and apply only if the changes are intended:

```powershell
tofu -chdir=infrastructure apply characterforge.tfplan
```

### Verify convergence and application health

```powershell
tofu -chdir=infrastructure output
tofu -chdir=infrastructure plan -detailed-exitcode
$LASTEXITCODE
kubectl get configmap characterforge-config -n characterforge --show-labels
kubectl get svc characterforge -n characterforge --show-labels
kubectl get pods,svc,pvc -n characterforge
```

A converged plan should report no changes and return exit code 0. Exit code 2 indicates planned changes; exit code 1 indicates an error. Verify the application API as in Section 8. In the demonstrated implementation the Service retained its original ClusterIP, both application replicas remained ready, and Aetherion was preserved.

Commit the `.tf` files and `.terraform.lock.hcl` only. State files, saved plans, local variable files and `.terraform/` are ignored. Do not use `tofu destroy` against the working deployment; `prevent_destroy` is intentional. Screenshots 18–21 show the OpenTofu workflow.

## 11. Evidence and measured outcomes

All 17 required milestone screenshots are in `evidence/`. Supplemental OpenTofu screenshots and the availability test log are included.

| # | Evidence file | Demonstration |
| --- | --- | --- |
| 1 | `01-local-app.png` | Local application and datastore |
| 2 | `02-tests-pass.png` | Automated tests |
| 3 | `03-image-build.png` | Versioned Docker image build |
| 4 | `04-nonroot.png` | Non-root application process |
| 5 | `05-ci-pass.png` | Successful CI/CD |
| 6 | `06-ci-fail-gate.png` | Intentional CI failure |
| 7 | `07-security-scan.png` | Vulnerability scan |
| 8 | `08-registry-image.png` | Published image tags |
| 9 | `09-cluster-ready.png` | Ready Minikube cluster |
| 10 | `10-k8s-running.png` | Running replicas and Services |
| 11 | `11-config-secret.png` | Configuration and Secret resources |
| 12 | `12-probes-resources.png` | Probes and resource allocation |
| 13 | `13-pvc-bound.png` | Bound PVC and baseline record |
| 14 | `14-zero-downtime.png` | Availability during pod deletion |
| 15 | `15-self-healing.png` | Automatic replacement pod |
| 16 | `16-data-persistence.png` | Database record survives replacement |
| 17 | `17-operations.png` | Operational troubleshooting |
| 18 | `18-tofu-init.png` | OpenTofu initialization/validation |
| 19 | `19-tofu-plan.png` | OpenTofu execution plan |
| 20 | `20-tofu-apply.png` | OpenTofu application |
| 21 | `21-tofu-idempotency.png` | Repeat plan / convergence |

The initial CI scan blocked publishing after reporting a critical certifi vulnerability (`CVE-2026-144304`, installed `2026.6.17`, fixed `2026.10.18`). Updating both pip installations resulted in bundled certifi `2026.10.23`, and the subsequent workflow passed. A separate intentional CI failure was captured to demonstrate the test gate.

During the application deletion test, 120/120 requests succeeded. After PostgreSQL replacement, the original record and persistent volume remained unchanged. A later resource measurement showed application memory usage of 36 MiB per replica and database memory usage of 25 MiB; these are point-in-time measurements, not load-test capacity estimates.

## 12. Cleanup

Stop the port-forward or local Waitress process with Ctrl+C in its terminal.

To stop the local Compose deployment while retaining its database volume:

```powershell
docker compose down
```

To pause the Kubernetes environment without intentionally deleting persistent data:

```powershell
minikube stop -p minikube
```

**Destructive cleanup (only if you no longer need the test environment or its records):**

If using OpenTofu, first confirm that its state belongs to the intended `characterforge` namespace and remove these two resource bindings from local state if intentionally abandoning management. This does not delete the Kubernetes resources:

```powershell
tofu -chdir=infrastructure state list
tofu -chdir=infrastructure state rm kubernetes_config_map_v1.characterforge kubernetes_service_v1.characterforge
```

Delete only the CharacterForge namespace if sharing Minikube with other assignments:

```powershell
kubectl delete namespace characterforge
```

The `standard` storage class has a Delete reclaim policy, so deleting the namespace/PVC can remove the database files. Do not use this command for a persistence demonstration. If the Minikube profile is dedicated to this project and no other workloads are needed, delete the cluster with `minikube delete -p minikube`. This removes the cluster and its resources. To delete local Compose data as well, use `docker compose down -v` only when the local database is no longer needed.

## 13. Repository layout

```text
CharacterForge/
├── app/                      # Flask API, database, Waitress, web interface
├── tests/                    # Pytest suite
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── requirements-dev.txt
├── pytest.ini
├── .env.example              # Placeholder credentials only
├── .dockerignore
├── .gitignore
├── .github/workflows/ci.yml
├── k8s/                      # Deployment manifests and Kustomize configuration
├── infrastructure/           # Optional OpenTofu configuration
├── evidence/                 # Milestone screenshots and availability results
├── README.md
└── REPORT.md                 # Technical report
```
