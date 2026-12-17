# 2. Architecture

## 2.1 Overview

BioLab Portal runs on one Linux EC2 instance in the public subnet of a custom VPC in `us-east-1` (Figure 1). Docker Compose runs two containers on it: `app` (our Flask application under Gunicorn, built from our Dockerfile) and `db` (PostgreSQL 16). Database files live on a separate EBS volume and SOP PDFs in a private, versioned S3 bucket. The instance uses the Learner Lab's pre-provisioned role, so no access keys are stored anywhere.

**Deployment status (16 December 2026):** the VPC, subnets, route tables, internet gateway, security group and EC2 instance are deployed and verified; the encrypted EBS data volume is attached and mounted at `/mnt/biolab-data` with a first snapshot taken; and the private, versioned S3 bucket is created. Their IDs are in the integration review's resource inventory. Since 16 December the application also runs on the instance (Docker Compose, `app` + `db`), and PostgreSQL keeps its data on the EBS volume at `/mnt/biolab-data/pgdata`; the data survived container recreation and an EC2 stop/start (`evidence/ec2-run-2026-12-16.md`, `evidence/T3/`). On 17 December the optional bonus services (MCP server, AI agent, HTTPS proxy) were added on the same instance (`evidence/bonus-ec2-2026-12-17.md`).

![AWS architecture of BioLab Portal with numbered data flows](../docs/architecture/architecture.png)

Under the shared responsibility model, AWS secures the facilities, hardware, hypervisor and network fabric and keeps EBS and S3 durable. We are responsible for the VPC, routes and security group, the operating system and Docker, our images and code, IAM usage, and the data with its backups.

| Service | Used for | Why |
|---|---|---|
| EC2 `biolab-ec2`: `t3.small`, Amazon Linux 2023 (`ami-00be561c77abfcb70`), us-east-1a | Host for the Compose stack | Full control of Docker, mounts and networking (D1); sizing in Section 3 |
| VPC, subnets, IGW, route tables, SG | Isolated network | We decide which traffic reaches what |
| IAM `LabInstanceProfile` → `LabRole` | Credentials for instance and containers | Temporary credentials instead of stored keys; the lab blocks creating roles |
| EBS gp3 volume + snapshots | PostgreSQL data and backups | Block storage for a database, independent of the root disk (D2) |
| S3, private and versioned | SOP PDFs and their history | Versioning and presigned URLs built in (D2) |
| AWS CLI | Inspection, snapshots, S3 checks | Repeatable and reviewable in Git |

## 2.2 Network design

| Element | Value |
|---|---|
| VPC `biolab-vpc` | `10.0.0.0/16` |
| Public subnet `biolab-public-a` | `10.0.1.0/24`, us-east-1a; routes `10.0.0.0/16 → local`, `0.0.0.0/0 → biolab-igw` |
| Private subnet `biolab-private-a` | `10.0.2.0/24`, us-east-1a; route `10.0.0.0/16 → local` only |
| Security group `biolab-web-sg` | In: TCP 80 from `0.0.0.0/0`; TCP 22 from the team's IP `/32`; TCP 443 from `0.0.0.0/0` for the bonus HTTPS proxy only; **no rule for 5432**. Out: all (packages, images, S3 API) |

The database is isolated twice: its port is never published on the host, and the security group has no rule for it, so a mistake in one layer is covered by the other. Inside the instance, `db` is only on the Compose network `backend`, which is `internal` and has no route out; `app` is also on `frontend`, which publishes its port and reaches S3 and the instance metadata service. The optional bonus services (MCP server, assistant, HTTPS proxy) join `frontend` only, so none of them can reach the database.

The private subnet has no route to the internet gateway and, deliberately, no NAT gateway, which avoids its hourly charge. Anything placed there is unreachable from the internet but cannot download packages either, so the stack runs in the public subnet; the private subnet is kept for internal resources such as a separate database instance.

Test T6 (Section 5) records one allowed path (browser → port 80) and two blocked paths (outside → 5432, and SSH from a non-team IP). On the deployed instance the SSH test passed, and on 16 December, with the stack running, `/health` and `/login` answered 200 from outside AWS while TCP 5432 was refused.

## 2.3 Data flows and storage

The numbers refer to Figure 1. **Booking (flows 1–3):** the request passes the internet gateway and the security group to `app`, which in one transaction locks the device's row, checks opening hours, the student's acknowledgement of the active SOP version and overlapping bookings, and inserts the booking; PostgreSQL writes its files to the EBS volume through a bind mount. **SOPs (flows 4–5):** an upload goes to S3 under one key per device, creating a new object version whose `VersionId` the app stores; students download the PDF **directly from S3** with a presigned URL valid for 300 seconds, so the file never passes through our instance. **Administration (flows 6–8):** Session Manager, which the deployment used and which needs no inbound port, or SSH from the team's IP; AWS CLI scripts; and EBS snapshots restored to a new volume to prove recovery.

| Data | Stored in | Why |
|---|---|---|
| Users, devices, hours, bookings, acknowledgements | PostgreSQL on the EBS data volume | Relational, with constraints; must survive container and instance restarts |
| SOP PDFs, every version | S3, versioning on | S3 keeps every version and serves the files itself |
| Images and OS | EBS root volume | Rebuilt from the repository; not backed up |
| Secrets (`.env`, SSH key) | Instance or admin laptop only | Never in Git or images |

The schema (diagram in Appendix A) enforces the core rules in the database itself. An **exclusion constraint** forbids overlapping confirmed bookings of one device; a **composite foreign key** makes a booking impossible unless the student acknowledged that exact SOP version; a **partial unique index** allows one active SOP version per device. Overlaps are stopped in three layers: a device row lock, an overlap query that names the clashing booking, and the constraint. We measured the alternatives: without the lock, simultaneous requests deadlocked; with it, there were no double bookings and no errors (D4). Times are stored in UTC and shown in the lab's time zone (`Africa/Cairo`).

## 2.4 Security rationale

- **Network:** only port 80 is public for the core app (443 only for the bonus proxy, where every request needs a user token); SSH is limited to one IP, and Session Manager needs no open port; the database is unpublished and has no security-group rule.
- **Identity and storage:** short-lived role credentials and no stored keys. The role was tested: the 21 actions the app and scripts need were allowed, and AWS Organizations `ListAccounts` was denied (IAM permission matrix, Section 3). S3 Block Public Access stays on, and downloads use presigned URLs that expire after 5 minutes.
- **Application:** role checks on every page, CSRF tokens on every form, students never see other students' names, and the development login is off in deployment (`scripts/integration_check.sh` fails if it is on). All data is synthetic.

References: AWS, *IAM roles for Amazon EC2* (https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/iam-roles-for-amazon-ec2.html); AWS, *Sharing objects with presigned URLs* (https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html); AWS, *Blocking public access to your Amazon S3 storage* (https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html); PostgreSQL 16, *Constraints on Ranges* (https://www.postgresql.org/docs/16/rangetypes.html#RANGETYPES-CONSTRAINT).
