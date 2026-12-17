# 4. Research and trade-offs

We investigated the design decisions below before building. Each record compares at least two feasible alternatives against stated criteria, cites official documentation, and labels every piece of evidence as measured (we ran it), estimated (calculated or looked up) or opinion.

| Record | Question | Choice | Key measurement |
|---|---|---|---|
| D1: EC2 or managed compute? | Should BioLab Portal run on a self-managed EC2 instance or a managed compute service? | Choose Alternative A: Amazon EC2. | On 2026-12-11, the EC2 instance passed 3/3 AWS status checks. Docker Compose v2.40.3 and Buildx v0.29.1 remained available after a… |
| D2: EBS or S3 for each kind of data? | Where should BioLab Portal store PostgreSQL database files and laboratory SOP documents? | Alternative B was selected. | On 16 December 2026, a 10 GiB encrypted gp3 volume formatted with ext4 provided approximately 9.8 GiB of filesystem capacity and 9.3 GiB… |
| D3: Base image and build design | Which base image and Dockerfile design should the app image use so it is small, quick to rebuild, and safe to run on a public EC2 instance? | D. It is the only option that runs without root, and it rebuilds a code change 4–7× faster, which matters because we will redeploy often before the demo. | Slim instead of full: 1,699 → 317 MB (−81 %). Multi-stage on the same base saves another 46 MB (no pip cache or build leftovers). |
| D4: How should double bookings be prevented? | How do we stop two students holding overlapping bookings on one device, even when they submit at once? | C: the only design meeting criteria 1 and 2, for one FOR UPDATE line and 0.6 ms. | A double-booked every round: all 8 requests saw the slot free before any committed. |

## 4.1 D1: EC2 or managed compute?

### Decision question

Should BioLab Portal run on a self-managed EC2
instance or a managed compute service?

### Alternatives

- **A. Amazon EC2:** Run Flask and PostgreSQL
  using Docker Compose on Amazon Linux 2023.
  The team manages the server and deployment.

- **B. Amazon ECS on AWS Fargate:** Run containers
  without managing servers, using ECS task
  definitions and a suitable persistent database
  solution.

### Criteria

1. Architecture compatibility.
2. Deployment and maintenance effort.
3. Resource requirements and operating cost.
4. Security, scalability, and availability.
5. Alignment with course learning objectives.

### Sources

- AWS: General purpose instance specifications.
  https://docs.aws.amazon.com/ec2/latest/instancetypes/gp.html

- AWS: Fargate task definition requirements.
  https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-tasks-services.html

- Internal: docs/integration/contracts.md

### Evidence

- [estimated] EC2 t3.small provides 2 vCPUs
  and 2 GiB RAM, according to AWS specifications.

- [estimated] A Fargate task with 2 vCPUs
  requires at least 4 GB of memory,
  according to AWS documentation.

- [measured] On 2026-12-11, the EC2 instance
  passed 3/3 AWS status checks. Docker Compose
  v2.40.3 and Buildx v0.29.1 remained available
  after a controlled stop/start, verified
  through SSM terminal commands.

- [measured] The public IPv4 address changed
  from 100.31.152.158 to 3.91.76.67 after
  stop/start. Authorized TCP port 22 access
  succeeded using Windows PowerShell.

- [opinion] EC2 better fits the existing
  Docker Compose architecture and practical
  networking and storage requirements.

- [opinion] Fargate reduces server maintenance
  but requires deployment architecture changes.

Supporting records: `docs/deployment/ec2-configuration.md`
and `docs/deployment/public-ip-procedure.md`.

### Choice and justification

Choose Alternative A: Amazon EC2.

EC2 fits the existing BioLab Portal architecture
and supports the course objectives involving
VPCs, security groups, EBS, and Docker Compose.

The successful infrastructure tests support
this choice. The team accepts responsibility
for server maintenance and security.

### Limitations

- Single instance and Availability Zone.
- Application performance and costs are unverified.
- No direct Fargate benchmark was performed.
- Fargate availability in Learner Lab is unverified.
- Reconsider Fargate if scalability or reduced
  maintenance becomes a higher priority.

## 4.2 D2: EBS or S3 for each kind of data?

### Decision question

Where should BioLab Portal store PostgreSQL database files
and laboratory SOP documents?

### Alternatives

- **A. EBS for both database files and SOP PDFs.**
  Provides persistent filesystem storage and snapshot-based
  recovery. However, document versioning and secure temporary
  downloads would require additional application logic.

- **B. EBS for PostgreSQL and S3 for SOP PDFs.**
  Uses persistent block storage for database operations and
  object storage for independently versioned documents.

### Criteria

1. Data persistence and recoverability.
2. Compatibility with PostgreSQL.
3. Security and access control.
4. Document versioning and maintenance effort.
5. Storage efficiency and operational cost.

### Sources

- Amazon EBS volumes:
  https://docs.aws.amazon.com/ebs/latest/userguide/ebs-volumes.html

- S3 Versioning:
  https://docs.aws.amazon.com/AmazonS3/latest/userguide/Versioning.html

- S3 presigned URLs:
  https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html

### Evidence

- [measured] On 16 December 2026, a 10 GiB encrypted gp3
  volume formatted with ext4 provided approximately 9.8 GiB
  of filesystem capacity and 9.3 GiB of available space.

- [measured] An EBS snapshot was restored to a separate
  encrypted volume. The original and recovered test files
  produced identical SHA-256 hashes.

- [measured] S3 retained two versions of the same test
  document, measuring 60 and 64 bytes respectively.
  Both versions were successfully retrieved.

- [measured] A presigned URL with a 60-second lifetime
  returned HTTP 200 before expiration and HTTP 403 afterwards.

- [opinion] Using native S3 versioning and presigned URLs
  reduces application complexity compared with implementing
  equivalent document management on EBS.

### Choice and justification

Alternative B was selected.

PostgreSQL uses a dedicated encrypted 10 GiB gp3 EBS volume
mounted at /mnt/biolab-data, with its data stored under pgdata.

SOP documents use a private S3 bucket with versioning,
AES256 encryption and temporary presigned URLs.

This separates database persistence from document storage
and supports version-specific safety acknowledgements.

### Limitations

- EBS attachment is restricted to its Availability Zone.
- Retaining S3 object versions increases storage consumption.
- The AWS Academy LabRole limits custom IAM policy design.
- Snapshot recovery was verified with a synthetic test file.
  PostgreSQL recovery and container persistence require
  final deployment testing.

## 4.3 D3: Base image and build design

### Decision question

Which base image and Dockerfile design should the app image use so it is small, quick to rebuild, and safe to run on a public EC2 instance?

### Alternatives

- **A. Naive full.** `python:3.13`, one stage, `COPY . .` before `pip install`, runs as root. Simplest, and every build tool is present.
- **B. Naive slim.** The same file on `python:3.13-slim` (Debian, no build tools). Much smaller, same glibc wheels as most servers.
- **C. Naive Alpine.** The same file on `python:3.13-alpine` (musl libc). Smallest base, needs musllinux wheels for every dependency.
- **D. Multi-stage slim, non-root (our `Dockerfile`).** A builder stage installs pinned dependencies into a virtualenv. The runtime stage copies only that venv, `app/` and `wsgi.py`, and runs as the user `biolab`. `requirements.txt` is copied before the code.

### Criteria

1. Image size (root-disk space, pull time).
2. Rebuild time after a code-only change.
3. Whether the app process runs as root.
4. Compatibility risk and effort to explain.

### Sources

- Docker Docs, Building best practices: https://docs.docker.com/build/building/best-practices/
- Docker Docs, Multi-stage builds: https://docs.docker.com/build/building/multi-stage/
- Docker Docs, Optimize cache usage in builds: https://docs.docker.com/build/cache/optimize/
- Docker Hub, `python` image, "Image Variants": https://hub.docker.com/_/python

### Evidence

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

### Choice and justification

**D.** It is the only option that runs without root, and it rebuilds a code change 4–7× faster, which matters because we will redeploy often before the demo. It is 84 % smaller than A and within 57 MB of Alpine while keeping glibc compatibility. These are our two R6 quality improvements: multi-stage build on a minimal base, and non-root execution. `compose.yaml` adds a read-only filesystem, `no-new-privileges` and an internal-only database network.

### Limitations

- One run per variant on a laptop, not EC2. Absolute times will differ there, the ranking should not. Rerun the script on the instance to confirm.
- Sizes are uncompressed (`docker image inspect`). Downloads are smaller for all variants.
- A distroless image would be smaller still, but we keep a shell because `docker compose exec` troubleshooting is part of the T8 demo.

## 4.4 D4: How should double bookings be prevented?

### Decision question

How do we stop two students holding overlapping bookings on one device, even when they submit at once?

### Alternatives

- **A. Application check only:** `SELECT` for an overlap, then `INSERT` if none (READ COMMITTED).
- **B. Constraint only:** an `EXCLUDE USING gist` constraint makes PostgreSQL reject overlaps.
- **C. Lock + check + constraint:** lock the device row (`FOR UPDATE`), check as in A, keep B.

### Criteria

(1) No double bookings under concurrency; (2) a quick, clear message for the loser; (3) cost; (4) effort.

### Sources

- PostgreSQL 16, Range Types: https://www.postgresql.org/docs/16/rangetypes.html
- PostgreSQL 16, Explicit Locking: https://www.postgresql.org/docs/16/explicit-locking.html

### Evidence

100 rounds of 8 simultaneous requests for one slot (`experiments/booking_race.py`, 2026-12-05).

| Design | Rounds double-booked | Requests failed | Median / p95 time |
|---|---|---|---|
| A | 100 of 100 | 0 | 5.2 / 6.4 ms |
| B | 0 of 100 | 161 of 800 | 6.0 / 7,009 ms |
| C | 0 of 100 | 0 | 13.9 / 22.8 ms |

- [measured] A double-booked every round: all 8 requests saw the slot free before any committed.
- [measured] B's inserts deadlocked; each deadlock waits 1 s (`deadlock_timeout`), so p95 reached 7 s.
- [measured] Uncontended, the lock adds about 0.6 ms per booking (4.23 vs 3.64 ms, 1,000 bookings).
- [estimated] A few attempts per minute per device, so queuing them is invisible to users.

### Choice and justification

**C**: the only design meeting criteria 1 and 2, for one `FOR UPDATE` line and 0.6 ms. The check tells the loser which booking it overlaps; the constraint still stops scripts that skip the lock.

### Limitations

- Measured on a laptop, not EC2: absolute times will differ, the pattern should not.
- Thousands of requests per second on one device would make the lock a bottleneck.
