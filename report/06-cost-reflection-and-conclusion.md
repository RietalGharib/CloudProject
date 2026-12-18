# 6. Cost, reflection and conclusion

## 6.1 Cost estimate and cleanup plan

All resources run in `us-east-1` under the AWS Academy Learner Lab $100 credit cap and are tagged `Project=biolab-portal` for single-command inventory via `scripts/aws_ops.sh cleanup-check`.

| Resource | Specification | `us-east-1` rate | Monthly (24/7) | Lab usage (~80 hrs/mo) |
|---|---|---|---|---|
| EC2 (`biolab-ec2`) | `t3.small` (2 vCPU, 2 GiB, AL2023) | $0.0208 / hr | $15.18 | $1.66 |
| EBS root + `biolab-data` | 8 GiB root + 10 GiB `gp3` | $0.08 / GiB-mo | $1.44 | $1.44 |
| EBS snapshots | ~2 GiB incremental blocks | $0.05 / GB-mo | $0.10 | $0.10 |
| S3 (`biolab-sop-documents-23102371`) | Standard (<100 MB) | $0.023 / GB-mo | <$0.01 | <$0.01 |
| VPC / Subnets / IGW / SG | Custom VPC, **no NAT Gateway** | $0.00 ($32.85 saved) | $0.00 | $0.00 |
| **Total** | | | **~$16.73 / mo** | **~$3.21 / mo** |

**Cost controls & teardown order:** Stop `biolab-ec2` between sessions, omit NAT Gateway ($32.85/mo saved), and delete temporary T5 restore volumes immediately. Safe teardown order: (1) stop/terminate EC2 → (2) detach/delete unattached EBS volumes & obsolete snapshots → (3) empty all S3 object versions and delete bucket → (4) delete SG, subnets, route tables, IGW, and VPC.

## 6.2 AWS CLI vs. AWS Console trade-offs

- **AWS CLI (`scripts/aws_ops.sh`, `scripts/integration_check.sh`):** repeatable, auditable, fast over Session Manager, supports `--dry-run`, and writes plain-text logs directly into `evidence/` without console click-drift.
- **AWS Console:** faster for visual discovery of VPC route-table maps, Security Group rules, and Learner Lab session timers during initial setup.
- **Rule:** explore in the Console, but codify recurring status checks, snapshots, and cleanup inventories in version-controlled CLI scripts.

## 6.3 Reflection and conclusion

Deploying BioLab Portal onto live EC2 surfaced real cloud issues that local tests could not catch: raising IMDSv2 `HttpPutResponseHopLimit` to 2 for Docker containers (F0-2), isolating `/mnt/biolab-data/pgdata` from `ext4` `lost+found` (F0-3), closing `psycopg-pool` on exit to cut crash recovery from 30 s to ~1 s, and fixing a Gemini API key-quoting bug on EC2 (`evidence/bonus-ec2-2026-12-17.md`). In production, we would replace `LabRole` with a custom S3-only IAM role, move PostgreSQL to Multi-AZ RDS, add an ALB with ACM TLS, and codify infrastructure in Terraform.

Overall, BioLab Portal satisfies the CSE363 core architecture, security, storage, containerization, CLI automation, and recovery requirements—plus the optional AI Agent and MCP bonus—backed by 129 automated tests, green GitHub Actions CI + SonarCloud, and verified EC2 evidence.


### Additional and variable charges to monitor

The estimate is an educational approximation, not a guaranteed AWS bill.
Actual charges may also include public IPv4 address hours, data transfer
out to the internet, S3 requests and accumulated object versions, CloudWatch
logs and metrics, and snapshot storage growth. A NAT Gateway can add a
significant hourly and data-processing cost, so this deployment avoids one.
Stopped EC2 instances may still incur EBS volume and snapshot storage charges.
Review the AWS Billing dashboard and Cost Explorer during and after each
Learner Lab session, and remove temporary resources only after confirming
they are no longer needed.
