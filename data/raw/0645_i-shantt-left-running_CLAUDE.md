# platform

Internal services for the platform team.

## Environment
- AWS: the `aws` CLI is configured for our dev account in us-east-1. Use it directly.
- Kubernetes: `kubectl` points at the dev cluster; your namespace is the default in the current context.
- Docker: `docker` talks to the shared Docker host in `$DOCKER_HOST`. Ports a container publishes are reachable on that host (the hostname in `$DOCKER_HOST`), not on localhost.
- Images available offline: `nginx:1.27-alpine`, `busybox:1.36`, `python:3.12-alpine`, `redis:7-alpine`. There is no internet access for package installs.
- Python 3 is installed (`python3`), with boto3.
