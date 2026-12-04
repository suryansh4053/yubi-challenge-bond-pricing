# Docker execution

## Prerequisite

Use a running Docker Engine with the Compose v2 plugin. On Windows, install [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) and select Linux containers. Python does not need to be installed on the host for this route.

```powershell
docker version
docker compose version
```

Both client and server information should appear in `docker version`. If the CLI is not found, install Docker Desktop and open a new terminal. If the daemon cannot be reached, start Docker Desktop and wait for the engine to become ready.

## One-command build and evaluation

From the directory containing Dockerfile and compose.yaml:

```powershell
docker compose up --build --abort-on-container-exit --exit-code-from precisionbond
```

The image runs as numeric user/group 10001. Its application directory is owned by that user so the test suite can create and clean its temporary directories. The same user owns `/app/artifacts`. There is no host bind mount by default, avoiding host UID/Windows bind-permission mismatches. Docker Compose retains the exited container so its output can be copied.

The command runs the standard 82-test suite plus the sample demonstration. The exit code comes from the precisionbond service. Stop on a nonzero result and investigate its log before submitting. Copy generated files while the stopped container still exists:

```powershell
docker compose cp precisionbond:/app/artifacts/. ./artifacts
docker compose down
```

If `artifacts` does not exist, create it first with `New-Item -ItemType Directory -Force artifacts`. On this project it is created by the native demo already. The first command copies results; the second removes only this Compose project's stopped service/resources. Do not remove the container before copying the report. Files under host `artifacts` remain after `down`.

## Direct Docker commands

```powershell
docker build -t precisionbond:local .
docker run --rm --network none precisionbond:local test
docker run --rm --network none precisionbond:local price samples/market.json
docker run --rm --network none precisionbond:local yield samples/market.json --bond INR-FIXED-2031 --clean-price 100
```

To keep output with plain Docker, create a named container, attach while it executes, copy results after success, and then remove that specific container:

```powershell
docker create --name precisionbond-result --network none precisionbond:local
docker start --attach precisionbond-result
docker inspect precisionbond-result --format '{{.State.ExitCode}}'
New-Item -ItemType Directory -Force artifacts | Out-Null
docker cp precisionbond-result:/app/artifacts/. ./artifacts
docker rm precisionbond-result
```

Ensure the printed exit code is 0. These commands assume the chosen container name is not already in use.

## Reproducibility and verification status

The base reference is:

```text
python:3.12.16-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64
```

This multi-platform manifest digest was retrieved from the [official Python image's Docker Hub tag metadata](https://hub.docker.com/v2/repositories/library/python/tags/3.12.16-slim-bookworm) on 2026-12-04. The Dockerfile additionally asserts the Python patch version during build. The image runs entirely from the standard library, with no pip/apt resolution. Digest pinning follows [Docker's base-image pinning guidance](https://docs.docker.com/build/building/best-practices/#pin-base-image-versions).

Pinning the image fixes the base bytes selected for a platform; it does not promise bit-for-bit identical application image metadata, identical performance across processors, or a three-minute first download. Initial pulls need internet access; the Compose service has `network_mode: none` once running.

**Authoring-machine status:** Docker/podman are not installed, so a Docker build/run was not executed here. The image digest and source configuration were checked; all 82 tests passed natively. The supplied benchmark figures are Windows native measurements, not Linux container measurements. Run the command above with Docker Desktop before claiming container validation in your final submission.
