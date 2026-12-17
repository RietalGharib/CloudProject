# 6. Cost, reflection and conclusion

This section summarizes the AWS cost profile and safe teardown plan for BioLab Portal, compares our AWS CLI workflow against the AWS Console, and reflects on the technical lessons learned during deployment.

## 6.1 Cost estimate and cleanup plan

All core resources run in `us-east-1` on AWS Academy Learner Lab ($100 credit cap) and are tagged `Project=biolab-portal` so `scripts/aws_ops.sh cleanup-check` can inventory every billable item in one pass.

| Resource | Specification | Unit rate (`us-east-1` on-demand) | Estimated monthly cost (24/7) | Estimated lab cost (~80 hrs/mo) |
|---|---|---|---|---|
| EC2 compute (`biolab-ec2`) | `t3.small` (2 vCPU, 2 GiB RAM, AL2023) | $0.0208 / hour | $15.18 | $1.66 |
| EBS root + data (`biolab-data`) | 8 GiB root + 10 GiB `gp3` data | $0.08 / GiB-month | $1.44 | $1.44 |
| EBS snapshots (`biolab-data-*`) | ~2 GiB incremental blocks | $0.05 / GB-month | $0.10 | $0.10 |
| S3 (`biolab-sop-documents-23102371`) | Standard storage (<100 MB, <1,000 reqs) | $0.023 / GB-month | <$0.01 | <$0.01 |
| VPC / Subnets / IGW / SG | Custom VPC, **no NAT Gateway** | $0.00 (NAT Gateway would add $32.85/mo) | $0.00 | $0.00 |
| **Total** | | | **~$16.73 / month** | **~$3.21 / month** |

**Key cost controls:**
- **Stopping EC2 between sessions** pauses the hourly `t3.small` compute charge while preserving EBS and S3 data.
- **Omitting a NAT Gateway** saves $32.85/month (the single largest avoidable cost in a Learner Lab VPC) while keeping `biolab-private-a` isolated from the public internet.
- **Deleting temporary restore volumes** immediately after T5 snapshot verification avoids orphaned EBS charges.

**Safe teardown order** (verified read-only via `scripts/aws_ops.sh cleanup-check`):
1. Stop or terminate `biolab-ec2` (`i-08b83b1807e7954af`).
2. Detach and delete unattached EBS volumes and obsolete snapshots (`biolab-data-*`).
3. Empty all object versions and delete markers in `biolab-sop-documents-23102371`, then delete the bucket.
4. Delete `biolab-web-sg`, subnets (`biolab-public-a`, `biolab-private-a`), route tables, detach and delete `biolab-igw`, and delete `biolab-vpc`.

## 6.2 AWS CLI vs. AWS Console trade-offs

We paired initial exploration in the AWS Console with repeatable automation in `scripts/aws_ops.sh` (R7) and `scripts/integration_check.sh`:

- **Where AWS CLI wins:** repeatability, auditability, and speed. Running `scripts/aws_ops.sh status`, `s3-check`, or `snapshot` executes the exact same tagged queries every time, captures plain-text logs directly into `evidence/`, works over Session Manager without clicking through six Console pages, and enforces `--dry-run` safety before mutating resources.
- **Where AWS Console wins:** visual discovery and first-time network debugging. Inspecting VPC route-table associations, Security Group inbound/outbound rules, and Learner Lab session timers is faster visually when provisioning an unfamiliar topology for the first time.
- **Practical rule:** use the Console to inspect and learn, but codify every recurring operational check, backup, and cleanup inventory in version-controlled CLI scripts.

## 6.3 Reflection and lessons learned

Moving BioLab Portal from local Docker Compose onto live EC2 exposed real cloud-engineering issues that unit tests alone could not catch:

1. **IMDSv2 hop limit inside containers (F0-2):** `boto3` failed inside the `app` container until we raised `HttpPutResponseHopLimit` from 1 to 2, because Docker's bridge network adds a hop between the container and `169.254.169.254`.
2. **EBS mount-root pitfall (F0-3):** PostgreSQL `initdb` refuses a fresh `ext4` mount root because of `lost+found`; isolating `/mnt/biolab-data/pgdata` and setting `create_host_path: false` in `compose.yaml` turned a silent data-loss risk into a loud, fail-safe check.
3. **Clean shutdown and crash recovery:** Local T8 testing uncovered a ~30 s shutdown hang from unclosed `psycopg-pool` threads; registering an `atexit` pool close in `app/db.py` cut restart time to ~1 s.
4. **Environment parity:** Deploying the optional MCP/Gemini bonus on EC2 surfaced a `.env` key-quoting discrepancy (`evidence/bonus-ec2-2026-12-17.md`), reinforcing why `scripts/deploy.sh` and `scripts/integration_check.sh` validate live runtime behavior rather than trusting local assumptions.

**What we would change in production:** replace the shared `LabRole` with a custom least-privilege IAM role scoped strictly to one S3 bucket, move PostgreSQL to Multi-AZ Amazon RDS with automated backups, front the app with an Application Load Balancer and ACM TLS certificate, and define the entire VPC/EC2/EBS/S3 stack in Terraform or AWS CloudFormation.

## 6.4 Conclusion

BioLab Portal meets all core CSE363 cloud architecture, security, storage, containerization, CLI automation, and resilience objectives—plus the optional AI Agent and MCP bonus—within a reproducible GitHub repository backed by automated CI/CD, 122+ automated tests, and verified EC2 evidence. By separating relational state onto encrypted EBS, versioned SOP PDFs onto private S3, and runtime services into hardened containers, the system delivers a reliable, cost-conscious cloud deployment that survives container recreation, process crashes, database outages, and EC2 stop/start cycles.
