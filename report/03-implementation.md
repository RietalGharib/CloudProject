# 3. Implementation

This section documents the deployed AWS infrastructure, storage configuration, container stack, and deployment automation for BioLab Portal on AWS Academy Learner Lab (`us-east-1`). Every AWS resource carries the tag `Project=biolab-portal` so inspection scripts and teardown steps can locate it reliably.

## 3.1 Compute and networking (R1, R2)

We created a custom VPC (`biolab-vpc`, `vpc-06690d06b0e10789c`, `10.0.0.0/16`) with two subnets in `us-east-1a`: a public subnet (`biolab-public-a`, `subnet-0d0cf4918c8875572`, `10.0.1.0/24`) routed to an Internet Gateway (`biolab-igw`, `igw-0db61a6dbe6918a68`) via `biolab-public-rt` (`rtb-0dbf9eab0bc512227`), and a private subnet (`biolab-private-a`, `subnet-04c08a7bb5c958266`, `10.0.2.0/24`) whose route table (`biolab-private-rt`, `rtb-049aa23c1120e6ae6`) allows local VPC traffic only. No NAT Gateway is provisioned, avoiding its hourly charge while keeping the private subnet isolated from the internet.

The application host (`biolab-ec2`, `i-08b83b1807e7954af`, private IP `10.0.1.59`) runs **Amazon Linux 2023** (`ami-00be561c77abfcb70`, x86_64) on a **`t3.small`** instance (2 vCPU, 2 GiB RAM) in `biolab-public-a`. We chose `t3.small` over `t3.micro` because building Docker images and running Gunicorn alongside PostgreSQL 16 comfortably exceeds 1 GiB RAM during builds. Security group `biolab-web-sg` (`sg-05371a44031c388e2`) permits inbound TCP 80 from `0.0.0.0/0` for the web portal and TCP 22 from the team's current `/32` IP only, with **no inbound rule for PostgreSQL port 5432**. Administrative access also works over AWS Systems Manager Session Manager without opening any inbound port.

Docker Engine, Compose v2, and Buildx were installed on the instance using the checksum-verified script `scripts/bootstrap_ec2.sh`. Because Learner Lab instances receive a new public IPv4 address after each stop/start cycle, our operational procedure (`docs/deployment/public-ip-procedure.md`) records the reassigned public IP and updates the port 22 rule when needed.

## 3.2 Identity and access control (R3)

AWS Academy Learner Lab restricts creating custom IAM users, roles, and policies. Following the approved course alternative, we attached the pre-provisioned **`LabInstanceProfile`** (`LabRole`) to `biolab-ec2` and enforced **IMDSv2** (`HttpTokens=required`) with **`HttpPutResponseHopLimit=2`**. Hop limit 2 is mandatory because `app` runs inside a Docker container (one network hop further from the EC2 metadata service than the host); with hop limit 1, `boto3` fails with `Unable to locate credentials` (finding F0-2).

Using an instance role eliminates static AWS access keys from the repository, `.env`, and container images: `boto3` fetches short-lived temporary credentials automatically, and GitHub Actions CI plus `scripts/integration_check.sh` enforce that no `.env`, `.pem`, `.key`, or AWS key pattern is tracked in Git. Observed role permissions (`docs/storage/iam-permission-matrix.md`) confirm that `sts:GetCallerIdentity`, S3 bucket/object/versioning calls, and EC2/EBS calls succeed as `LabRole`, while `organizations:ListAccounts` returns `AccessDeniedException`. Because `LabRole` is lab-managed and broader than strict least privilege, a production deployment would replace it with a dedicated role scoped only to the single SOP bucket.

## 3.3 Persistent storage: EBS, S3, and storage layers (R4, R5)

We separate relational state from binary safety documents across two AWS storage services:

- **EBS data volume (`biolab-data`, `vol-0c26563ee499be224`):** an encrypted 10 GiB `gp3` volume (3,000 IOPS, 125 MiB/s) in `us-east-1a`, formatted `ext4` and mounted at `/mnt/biolab-data` via `/etc/fstab` **by UUID with `defaults,nofail`**. Mounting by UUID prevents breakage if NVMe device names shift across restarts, and `nofail` prevents boot hangs if the volume is detached. PostgreSQL stores its files in the subdirectory `/mnt/biolab-data/pgdata` rather than the mount root because a fresh `ext4` root contains `lost+found`, which causes `initdb` to fail (finding F0-3). A snapshot (`biolab-data-20261216`, `snap-02a9546e7c340b9a4`) was created and restored to a temporary volume to verify file-level recovery (`docs/storage/aws-storage-configuration.md`).
- **S3 bucket (`biolab-sop-documents-23102371`):** private bucket in `us-east-1` with all four **Block Public Access** settings enabled, ACLs disabled (bucket owner enforced), **SSE-S3 (`AES256`)** encryption, and **versioning enabled**. Every SOP upload for a device writes to `sops/equipment-<id>/sop.pdf`, allowing S3 versioning to retain every historical PDF while PostgreSQL stores the exact `s3_version_id` and SHA-256 hash (`app/sop_gate/storage.py`). Students download PDFs directly from S3 via short-lived **presigned URLs** (`PRESIGNED_URL_TTL_SECONDS=300`).

| Storage layer | Where data lives | Survives container recreate? | Survives EC2 stop/start? | Survives instance termination? | Role in BioLab Portal |
|---|---|---|---|---|---|
| Container writable layer | Host Docker storage | No | Only if not removed | No | Unused (`app` runs `read_only: true`, `/tmp` in RAM) |
| Docker named volume | Host root EBS disk | Yes | Yes | No (root disk deleted) | Local dev only (`compose.local.yaml`) |
| Bind mount on EBS | Separate EBS volume (`biolab-data`) | Yes | Yes | Yes (independent lifecycle) | Production PostgreSQL (`/mnt/biolab-data/pgdata`) |
| Amazon S3 | Regional object storage | Yes | Yes | Yes | Versioned SOP PDFs + presigned downloads |

In `compose.yaml`, the database bind mount uses `create_host_path: false` so that if EBS ever fails to mount after a reboot, `db` refuses to start visibly rather than silently initializing an empty database on the root disk (`docs/deployment/storage-explained.md`).

## 3.4 Docker containerization and EC2 deployment (R6)

The application image (`Dockerfile`, with `.dockerignore`) applies two measured quality improvements (decision D3): a **multi-stage build** on `python:3.13-slim` (separating dependency installation into a builder stage) and **non-root execution** as user `biolab` (uid `10001`). Compared against a naive single-stage `python:3.13` image, uncompressed size dropped from **1,699 MB to 271 MB (−84%)**, and code-only rebuild time fell from **71.6 s to 10.8 s** thanks to dependency-layer caching.

`compose.yaml` orchestrates two cooperating services (`app` and `db`):
- `db` (`postgres:16-alpine`) attaches only to the `internal: true` `backend` network, publishes **no host ports**, initializes `db/schema.sql` on first start, and defines a `pg_isready` health check.
- `app` (Gunicorn, 2 workers on container port 8000, published on host port 80) waits for `db` to become healthy (`condition: service_healthy`), runs with `read_only: true` and `no-new-privileges:true`, exposes `GET /health` (200 when DB answers, 503 when degraded), and uses `restart: unless-stopped` with bounded JSON log rotation (`10m` × 3 files).
- Configuration is supplied exclusively through `.env` (git-ignored; `.env.example` documents every key with placeholders and `ENABLE_DEV_LOGIN=0`).

Deployments run via `scripts/deploy.sh`, which enforces pre-flight safety checks (refusing to start if `.env` has placeholders, if `ENABLE_DEV_LOGIN` is enabled, or if `/mnt/biolab-data` is not mounted on a separate device) before building, starting, and polling `/health`.

## 3.5 AWS CLI automation (R7)

We automated recurring AWS operational tasks in two version-controlled Bash scripts that use ambient role credentials (`LabInstanceProfile` via IMDSv2 on EC2 or an AWS Academy CLI session) with zero embedded secrets and strict `set -euo pipefail` error handling:

- **`scripts/aws_ops.sh`** (unit-tested in `tests/test_aws_ops.py`): provides four subcommands filtered by `Project=biolab-portal` — `status` (EC2 state, IPs, IMDSv2 hop limit, SG inbound rules, EBS volume, and S3 BPA/versioning), `snapshot [--dry-run] [--name <label>]` (creates tagged `biolab-data-YYYYMMDD` EBS snapshots), `s3-check` (verifies Block Public Access, SSE-S3 encryption, versioning, and lists SOP versions under `sops/`), and `cleanup-check` (read-only teardown inventory and safe deletion order). Missing `aws` binaries, expired credentials, and unknown flags exit with explicit non-zero diagnostics.
- **`scripts/integration_check.sh`**: runs a 21-check end-to-end audit on `biolab-ec2` combining AWS CLI checks (EC2, SG, IAM/STS, S3) with Docker, PostgreSQL, EBS mount, and HTTP `/health` assertions (`evidence/integration/check-20261216-1808.txt`).
