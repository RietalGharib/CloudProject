# 2. Architecture

## 2.1 Overview

BioLab Portal runs on one Linux EC2 instance in the public subnet of a custom VPC in `us-east-1` (Figure 1). Docker Compose runs two containers on it: `app` (our Flask application under Gunicorn, built from our Dockerfile) and `db` (PostgreSQL 16). Database files live on a separate EBS volume. SOP PDFs live in a private, versioned S3 bucket. The instance uses the Learner Lab's pre-provisioned role, so no access keys are needed anywhere.

![AWS architecture of BioLab Portal with numbered data flows](../docs/architecture/architecture.png)

In this IaaS model AWS secures the facilities, hardware, hypervisor and network fabric, and keeps EBS and S3 durable. We are responsible for what we configure: the VPC, routes and security group, the operating system and Docker, our images and code, IAM usage, and the data with its backups and access controls.

| Service | Used for | Why |
|---|---|---|
| EC2 `biolab-ec2`: `t3.small`, Amazon Linux 2023 (`ami-00be561c77abfcb70`), us-east-1a; sizing in Section 3 | Host for the Compose stack | Full control of Docker, mounts and networking (alternatives in D1) |
| VPC, subnets, IGW, route tables, SG | Isolated network | We decide exactly which traffic reaches what |
| IAM `LabInstanceProfile` → `LabRole` | Credentials for instance and containers | Temporary, rotated credentials instead of stored keys; creating roles is blocked in the lab |
| EBS gp3 volume + snapshots | PostgreSQL data and backups | Block storage a database needs, independent of the root disk (D2) |
| S3, private and versioned | SOP PDFs and their history | Built for files; versioning and presigned URLs included (D2) |
| AWS CLI | Inspection, snapshots, S3 checks | Repeatable and reviewable in Git |

## 2.2 Network design

| Element | Value |
|---|---|
| VPC `biolab-vpc` | `10.0.0.0/16` |
| Public subnet `biolab-public-a` | `10.0.1.0/24`, us-east-1a. Route table: `10.0.0.0/16 → local`, `0.0.0.0/0 → biolab-igw` |
| Private subnet `biolab-private-a` | `10.0.2.0/24`, us-east-1a. Route table: `10.0.0.0/16 → local` only |
| Security group `biolab-web-sg` | In: TCP 80 from `0.0.0.0/0` (web app); TCP 22 from the team's IP `/32` (administration); **no rule for 5432**. Out: all (packages, images, S3 API) |

The database is isolated at two independent levels. Its port is never published on the host, so it exists only as `db:5432` on the Compose network, **and** the security group has no rule for it. A mistake in one layer is still covered by the other. Inside the instance, `db` is attached only to the Compose network `backend`, which is marked `internal` and has no route out at all; only `app` is also on a second network, `frontend`, through which its port is published and it reaches S3 and the instance metadata service.

Test T6 records one allowed path (browser → port 80) and two blocked paths (an outside connection to 5432, and SSH from a non-team IP), each with its command, expected result and actual result (Section 5). On the deployed instance, SSH from a non-team IP was refused (pass) and an outside connection to 5432 was refused (preliminary pass, repeated once the database container is running); the browser test runs once the stack is deployed.

The private subnet has no route to the internet gateway and, deliberately, no NAT gateway, which avoids its hourly charge. Resources placed there are unreachable from the internet but also cannot download packages, which is why the Compose stack runs in the public subnet. The private subnet is the documented place for internal resources, for example the database on a second instance as an optional extension.

## 2.3 Data flows and storage

The numbers refer to Figure 1. **Booking** (flows 1–3): the browser's request passes the internet gateway and the security group to the `app` container. In one transaction, `app` locks the device's row, checks opening hours and the student's acknowledgement of the active SOP version, looks for overlapping bookings, and inserts into PostgreSQL. PostgreSQL writes its files to the EBS volume through a bind mount. **SOPs** (flows 4–5): a technician's upload goes to S3 under one key per device, creating a new object version. The app stores S3's `VersionId` and makes the new version active. The student's browser then downloads the PDF **directly from S3** with a presigned URL that expires after 300 seconds, so the file never passes through our instance. Flows 6–8 are administration: SSH from the team's IP, AWS CLI scripts, and EBS snapshots restored to a new volume to prove recovery.

| Data | Stored in | Why |
|---|---|---|
| Users, devices, hours, bookings, acknowledgements | PostgreSQL on the EBS data volume | Relational data with constraints; must survive container and instance restarts |
| SOP PDFs, every version | S3, versioning on | Files read through links; S3 keeps every version and serves them itself |
| Images and OS | EBS root volume | Rebuilt from the repository; not backed up |
| Secrets (`.env`, SSH key) | Instance or admin laptop only | Never in Git or images |

![Database schema and the constraints that enforce the booking rules](../docs/database/er-diagram.png)

The schema (Figure 2) enforces the core rules in the database, not only in Python. An **exclusion constraint** forbids overlapping confirmed bookings of one device. A **composite foreign key** to `sop_acknowledgements` makes a booking impossible unless that student acknowledged that exact SOP version. A **partial unique index** allows one active SOP version per device. Overlaps are prevented in three layers: a device row lock, an overlap query that names the clashing booking, and the constraint. We chose this after measuring the alternatives locally. Without the lock, simultaneous requests deadlocked inside PostgreSQL; with it, we saw zero double bookings and zero errors (D4). Times are stored in UTC and shown in the lab's time zone (`Africa/Cairo`, which has daylight saving time).

## 2.4 Security rationale

- **Network:** only port 80 is public; SSH is limited to one IP; the database is unpublished and has no security-group rule.
- **Identity and storage:** short-lived role credentials and no stored keys. A denied-action test (`aws iam create-user`, expected to return `AccessDenied`) will confirm the role's limits. S3 Block Public Access stays on, and downloads use presigned URLs that expire after 5 minutes.
- **Application:** role checks on every page, CSRF tokens on every form, and students never see other students' names. The development login must stay off in deployment; `scripts/integration_check.sh` fails if it is on. All data is synthetic.

References: AWS, *IAM roles for Amazon EC2* (https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/iam-roles-for-amazon-ec2.html); AWS, *Sharing objects with presigned URLs* (https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html); AWS, *Blocking public access to your Amazon S3 storage* (https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html); PostgreSQL 16, *Constraints on Ranges* (https://www.postgresql.org/docs/16/rangetypes.html#RANGETYPES-CONSTRAINT).
