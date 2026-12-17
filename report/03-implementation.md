# 3. Implementation

All AWS resources for BioLab Portal run in AWS Academy Learner Lab (`us-east-1`, `us-east-1a`) and carry the tag `Project=biolab-portal`.

## 3.1 Compute and networking (R1, R2)

We provisioned a custom VPC (`biolab-vpc`, `vpc-06690d06b0e10789c`, `10.0.0.0/16`) with one public subnet (`biolab-public-a`, `subnet-0d0cf4918c8875572`, `10.0.1.0/24`) routed to an Internet Gateway (`biolab-igw`, `igw-0db61a6dbe6918a68`) via `biolab-public-rt`, and one isolated private subnet (`biolab-private-a`, `subnet-04c08a7bb5c958266`, `10.0.2.0/24`) with local routing only (no NAT Gateway, avoiding its $32.85/month charge).

The host `biolab-ec2` (`i-08b83b1807e7954af`, private IP `10.0.1.59`) runs **Amazon Linux 2023** (`ami-00be561c77abfcb70`, x86_64) on a **`t3.small`** instance (2 vCPU, 2 GiB RAM) to support Docker builds alongside Gunicorn and PostgreSQL 16. Security group `biolab-web-sg` (`sg-05371a44031c388e2`) allows inbound TCP 80 (`0.0.0.0/0`), TCP 443 (`0.0.0.0/0`, added for the optional bonus Caddy MCP proxy), and TCP 22 from the team's `/32` IP only, with **no inbound rule for PostgreSQL port 5432**. Docker Engine, Compose v2, and Buildx were installed via `scripts/bootstrap_ec2.sh`, and Session Manager provides port-free administration.

## 3.2 Identity and access control (R3)

Because Learner Lab restricts custom IAM roles, we attached `LabInstanceProfile` (`LabRole`) to `biolab-ec2` and enforced **IMDSv2** (`HttpTokens=required`) with **`HttpPutResponseHopLimit=2`**. Hop limit 2 is required because `app` runs inside Docker (one hop further from `169.254.169.254`; hop limit 1 breaks `boto3`, finding F0-2). No static AWS keys exist in Git, `.env`, or container images. Verified role checks (`docs/storage/iam-permission-matrix.md`) confirm STS, S3, and EC2/EBS calls succeed as `LabRole`, whereas `organizations:ListAccounts` returns `AccessDeniedException`.

## 3.3 Persistent storage: EBS, S3, and storage layers (R4, R5)

- **EBS data volume (`biolab-data`, `vol-0c26563ee499be224`):** encrypted 10 GiB `gp3` volume in `us-east-1a`, formatted `ext4`, mounted at `/mnt/biolab-data` in `/etc/fstab` **by UUID with `defaults,nofail`**. PostgreSQL writes to `/mnt/biolab-data/pgdata` (not the mount root, avoiding `lost+found` `initdb` failure, F0-3). Snapshot `snap-02a9546e7c340b9a4` (`biolab-data-20261216`) was restored to a temporary volume to verify file-level SHA-256 recovery.
- **S3 bucket (`biolab-sop-documents-23102371`):** private bucket with all four **Block Public Access** flags enabled, **SSE-S3 (`AES256`)** encryption, and **versioning enabled**. SOP uploads write to `sops/equipment-<id>/sop.pdf`; PostgreSQL stores each `s3_version_id` and SHA-256 hash, and students download PDFs via 300 s **presigned URLs**.

| Storage layer | Where data lives | Survives recreate? | Survives EC2 stop/start? | Role in BioLab Portal |
|---|---|---|---|---|
| Container writable layer | Host Docker storage | No | Only if not removed | Unused (`app` runs `read_only: true`) |
| Docker named volume | Host root EBS disk | Yes | Yes | Local dev only (`compose.local.yaml`) |
| Bind mount on EBS | Separate EBS (`biolab-data`) | Yes | Yes (survives termination) | Production PostgreSQL (`/mnt/biolab-data/pgdata`) |
| Amazon S3 | Regional object storage | Yes | Yes (survives termination) | Versioned SOP PDFs + presigned downloads |

In `compose.yaml`, `create_host_path: false` prevents `db` from silently starting on the root disk if EBS fails to mount.

## 3.4 Docker containerization, deployment, and AWS CLI automation (R6, R7)

Our multi-stage `Dockerfile` (`python:3.13-slim`, non-root user `biolab` uid `10001`) reduced uncompressed image size from **1,699 MB to 271 MB (−84%)** and code-only rebuilds from **71.6 s to 10.8 s** (D3). `compose.yaml` isolates `db` (`postgres:16-alpine`) on an `internal: true` `backend` network with zero published ports, runs `app` (Gunicorn, 2 workers, host port 80 → 8000) with `read_only: true`, `no-new-privileges:true`, `restart: unless-stopped`, and `/health` checks, and deploys via `scripts/deploy.sh` pre-flight validation.

For R7, **`scripts/aws_ops.sh`** (verified by 7 unit tests in `tests/test_aws_ops.py`) automates tagged `Project=biolab-portal` operations using ambient role credentials with zero embedded secrets: `status` (EC2, IMDSv2, SG, EBS, S3), `snapshot [--dry-run]`, `s3-check`, and read-only `cleanup-check`. **`scripts/integration_check.sh`** complements it with a 21-check live EC2 audit (`evidence/integration/check-20261216-1808.txt`).
