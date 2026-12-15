# CharacterForge — Technical Report

**Alexander McMillan | SDI 4213-980 — DevOps: CI/CD | December 2026**

Repository: https://github.com/mcmillanam/CharacterForge

For my DevOps final project, I built CharacterForge, a web application for managing RPG characters. Users can create, edit, level up, and delete characters. I used Flask and Waitress for the application and PostgreSQL 18.6 to store the data. My main goal was to learn how to build, test, deploy, and recover an application using DevOps tools.

## System architecture

```mermaid
flowchart TD
  G[GitHub push / PR] --> C[Actions: Ruff, Pytest, Docker build, Trivy]
  C -->|Gate fails| X[Publishing blocked]
  C -->|Pass on main| R[GHCR SHA-tagged image]
  B[Browser: localhost:8081] --> P[kubectl port-forward to a pod]
  subgraph K[Minikube / characterforge namespace]
    S[App ClusterIP Service: 80] --> A[Two app replicas: 8080]
    T[In-cluster client] --> S
    M[ConfigMap + Secret] -.-> A
    M -.-> D[PostgreSQL 18.6 pod]
    A --> N[PostgreSQL ClusterIP: 5432] --> D
    J[Schema init Job] --> N
    D --> V[1 GiB PVC / standard storage]
  end
  R --> A
  R --> J
  P --> A
```

I used Minikube 1.39.0 with the Docker driver, Kubernetes 1.37.0, and containerd 2.3.4. The deployed image is tagged sha-7db2b336febef64e9da4ccd2b67a4f99ec9fd606 in GHCR. Setup instructions are in README.md.

## Engineering decisions

**Container packaging.** I chose python:3.14.7-slim because it matches the Python version I used locally and is smaller than the full Python image. I used a multi-stage Dockerfile to install the production dependencies in a virtual environment and copy them into the runtime image. This keeps tests, development dependencies, and local files out of the final image. I also configured the application to run as a non-root user (UID/GID 10001). The downside is that I have to maintain both Python environments in the Dockerfile.

**Kubernetes and storage.** I set up two application replicas that connect to one PostgreSQL pod through internal ClusterIP Services. A Kubernetes Job creates the database table before the application starts. PostgreSQL uses a 1 GiB ReadWriteOnce PVC with Minikube’s standard storage class, so its files are not lost when the pod is replaced. I chose a single database because it was simpler for this project, but it means the database and single-node cluster are still single points of failure.

**Configuration and health.** I used a ConfigMap for regular settings and a Secret for the database password. The actual password is generated locally and is not committed to GitHub. Base64 encoding is not encryption, so I only committed a placeholder template. The /healthz endpoint checks whether the application is running, while /ready checks the database connection. This allows Kubernetes to stop sending regular traffic to an unready pod without restarting a healthy application. Each app pod requests 100m CPU and 128 MiB of memory, with limits of 500m and 256 MiB.

## CI/CD failure verification

**Pipeline testing.** I set up GitHub Actions to run Ruff, Pytest, Docker builds, and Trivy scans on main branch pushes and pull requests. If a test fails or Trivy finds a critical vulnerability, publishing is blocked. Only the publishing job has permission to write packages, and it runs on successful pushes to main. To test the failure gate, I changed the character level-up behavior on a separate branch so an existing test would fail. The workflow stopped before the build and the working code on main was unaffected (evidence 05–08).

## Security remediation

During the first CI run, Trivy found CVE-2026-144304 in certifi 2026.6.17 and blocked publishing. I upgraded pip to 26.3.1 in both Docker stages, which updated the bundled certifi to 2026.10.23, above the reported fixed version of 2026.10.18. I also ran into an error installing psycopg-binary. After specifying PyPI and adding longer timeouts and retries, the build succeeded. The next CI run passed without disabling the security gate.

## Failure and recovery verification

**Availability and self-healing.** To test availability, I sent 120 HTTP requests to /api/characters through the Kubernetes Service while deleting one of the two application pods. All 120 requests returned HTTP 200, giving me 100% observed availability with zero failed requests. Kubernetes replaced the pod ending in 9c2b7 with xffxt, while kvc68 remained running. The Deployment returned to two ready replicas and two Service endpoints. This shows that the app stayed available during this test, not that it will never experience downtime (evidence 14–15 and availability-test.txt).

**Database persistence.** I created a character named Aetherion (ID 1, level 10) before deleting the PostgreSQL pod. Kubernetes replaced the pod ending in bp52f with kt95q, and the PVC remained bound to the same volume (pvc-7d9e6ea9-0422-4610-85d8-c66752c36a1e). I checked the database with SQL and confirmed that the character still had its original creation timestamp of 2026-12-15 02:20:01.342712 UTC. The API also returned the same character. Since there is only one database pod, a short interruption during replacement is expected (evidence 13, 16).

## Operations and infrastructure as code

**Troubleshooting.** One issue I ran into was that kubectl could not connect to Minikube because the cluster was stopped. Restarting Minikube fixed the connection. I also used kubectl describe to investigate two HTTP 503 readiness warnings that appeared during recovery testing, likely when PostgreSQL was unavailable. The application pod became Ready again and had zero restarts. Using kubectl top, I saw that the app pods used 2m and 1m CPU and 36 MiB of memory each, while PostgreSQL used 6m CPU and 25 MiB. These were measurements at the time of testing, not a full load test (evidence 09, 17).

**OpenTofu extra credit**

For the extra credit portion of this project, I used OpenTofu 1.13.9 to manage the Kubernetes ConfigMap and application Service. Since these resources were already running, I imported them into OpenTofu instead of creating new ones. This allowed me to manage the application's configuration and networking through code without interrupting the application or losing any data. After applying the changes, I verified that both application replicas were still running, the Service kept its original IP address, and the database remained unchanged. I ran another OpenTofu plan to verify that no further changes were needed, demonstrating idempotency. I also included instructions in the README so that someone else could reproduce the infrastructure using OpenTofu without needing paid cloud resources (Screenshots 18–21).
