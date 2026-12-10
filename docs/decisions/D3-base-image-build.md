# D3: Base image and build design

Owner: Bundle 4 (task 4.8), Rietal Kamal · Status: decided · Data: `experiments/docker/measure_images.sh`, `experiments/results/image_comparison.csv`

## Decision question

Which base image and Dockerfile design should the app image use so it is small, quick to rebuild, and safe to run on a public EC2 instance?

## Alternatives

- **A. Naive full.** `python:3.13`, one stage, `COPY . .` before `pip install`, runs as root. Simplest, and every build tool is present.
- **B. Naive slim.** The same file on `python:3.13-slim` (Debian, no build tools). Much smaller, same glibc wheels as most servers.
- **C. Naive Alpine.** The same file on `python:3.13-alpine` (musl libc). Smallest base, needs musllinux wheels for every dependency.
- **D. Multi-stage slim, non-root (our `Dockerfile`).** A builder stage installs pinned dependencies into a virtualenv. The runtime stage copies only that venv, `app/` and `wsgi.py`, and runs as the user `biolab`. `requirements.txt` is copied before the code.

## Criteria

1. Image size (root-disk space, pull time).
2. Rebuild time after a code-only change.
3. Whether the app process runs as root.
4. Compatibility risk and effort to explain.

## Sources

- Docker Docs, Building best practices: https://docs.docker.com/build/building/best-practices/
- Docker Docs, Multi-stage builds: https://docs.docker.com/build/building/multi-stage/
- Docker Docs, Optimize cache usage in builds: https://docs.docker.com/build/cache/optimize/
- Docker Hub, `python` image, "Image Variants": https://hub.docker.com/_/python

## Evidence

One run per variant, back to back, 2026-12-10, Windows 11 laptop, Docker Engine 29.9.3, base images pre-pulled.

| Variant | Size (MB) | Cold build (s) | Rebuild after code edit (s) | Runs as |
|---|---|---|---|---|
| A. naive full | 1,699 | 49.5 | 71.6 | root |
| B. naive slim | 317 | 56.4 | 47.3 | root |
| C. naive alpine | 214 | 46.0 | 55.5 | root |
| **D. final** | **271** | 62.3 | **10.8** | **biolab** |

- [measured] Slim instead of full: 1,699 → 317 MB (−81 %). Multi-stage on the same base saves another 46 MB (no pip cache or build leftovers).
- [measured] After a one-line code edit, D rebuilds in 10.8 s versus 47–72 s, because its dependency layer stays cached. The naive files reinstall every package on every edit.
- [measured] A, B and C run gunicorn as root, and D runs as `biolab`, with its code owned by root so the process cannot change it.
- [measured] D has the slowest cold build (62.3 s), paid once per fresh instance.
- [estimated] Alpine's 57 MB saving costs under one cent of gp3 storage per month and a second or two of pull time.
- [opinion] musl is a compatibility risk for little gain: a future dependency without a musllinux wheel would need compilers in the image, cancelling the size win.

## Choice and justification

**D.** It is the only option that runs without root, and it rebuilds a code change 4–7× faster, which matters because we will redeploy often before the demo. It is 84 % smaller than A and within 57 MB of Alpine while keeping glibc compatibility. These are our two R6 quality improvements: multi-stage build on a minimal base, and non-root execution. `compose.yaml` adds a read-only filesystem, `no-new-privileges` and an internal-only database network.

## Limitations

- One run per variant on a laptop, not EC2. Absolute times will differ there, the ranking should not. Rerun the script on the instance to confirm.
- Sizes are uncompressed (`docker image inspect`). Downloads are smaller for all variants.
- A distroless image would be smaller still, but we keep a shell because `docker compose exec` troubleshooting is part of the T8 demo.
