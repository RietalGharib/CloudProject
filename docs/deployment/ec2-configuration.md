
# EC2 Instance Configuration

**Project:** BioLab Portal  
**Course:** CSE363  
**Task:** 2.1 - EC2 Configuration  
**Related Task:** 2.4 - EC2 Launch and Bootstrap  
**Status:** Infrastructure Verified - Application Deployed (2026-12-16)  
**Initial Verification Date:** 2026-12-11  
**Last Updated:** 2026-12-17

> **Update 2026-12-17 (Rietal Kamal, Bundle 4, with Menna's agreement):** the application was deployed on this
> instance on 2026-12-16 and many "pending deployment" statements below are now out of date:
> - `app` and `db` run under Docker Compose and are healthy; only the app publishes a host port (80), `db` publishes
>   none (`evidence/T2/`).
> - PostgreSQL data is on the EBS volume at `/mnt/biolab-data/pgdata`, mounted by UUID with `nofail`; it survived
>   container recreation and an EC2 stop/start (`evidence/T3/`).
> - `/health` and `/login` return 200 from outside AWS; the public IP changes every session
>   (`evidence/ec2-run-2026-12-16.md`).
> - The integration check passed 21/21 on the instance (`evidence/integration/check-20261216-1808.txt`).
> - On 2026-12-17 the bonus services and an HTTPS (TCP 443) rule were added (`evidence/bonus-ec2-2026-12-17.md`).
>
> Still open for Task 2.5 / T1 / T6: the formal network tests in `network-tests.md`, run by their owner.

## 1. Selected Configuration

| Parameter | Value |
|---|---|
| Instance Name | biolab-ec2 |
| Region | us-east-1 |
| Availability Zone | us-east-1a |
| AMI | Amazon Linux 2023 |
| AMI ID | ami-00be561c77abfcb70 |
| Instance ID | i-08b83b1807e7954af |
| Architecture | x86_64 |
| Instance Type | t3.small |
| vCPU | 2 |
| Memory | 2 GiB |
| VPC | biolab-vpc |
| Subnet | biolab-public-a |
| Private IPv4 | 10.0.1.59 |
| Public IPv4 Assignment | Automatic |
| Last Recorded Public IPv4 | 3.91.76.67 |
| Elastic IP | None |
| Security Group | biolab-web-sg |
| IAM Role | LabRole |
| IAM Instance Profile | LabInstanceProfile |
| Instance Metadata Service | Enabled |
| IMDSv2 | Required |
| Metadata Hop Limit | 2 |
| SSH Username | ec2-user |
| Project Tag | Project=biolab-portal |
| Root Volume Size | 8 GiB |
| Administration Method | AWS SSM Session Manager |
| Last Verified Running State | Running on 2026-12-11 |
| Last Verified Status Checks | 3/3 Passed on 2026-12-11 |

The recorded public IPv4 address is
dynamic and may change after future
stop/start operations.

The instance state, status checks,
and public IPv4 listed above represent
historical verification results.

The current instance state and public
IPv4 must be confirmed before deployment.

## 2. Configuration Rationale

### Region and Availability Zone

The us-east-1 region and us-east-1a
Availability Zone are selected according
to the team integration contracts.

The EC2 instance and the planned EBS data
volume must be located in the same
Availability Zone.

### Amazon Machine Image (AMI)

Amazon Linux 2023 is selected for
compatibility with the existing EC2
bootstrap script.

The script uses the DNF package manager
to install Docker and other dependencies.

### Instance Type

The t3.small instance provides 2 vCPUs
and 2 GiB of memory.

It is selected as an initial configuration
for running the Flask application and
PostgreSQL using Docker Compose.

Resource usage will be evaluated after
deployment.

### Network Placement

The instance is deployed in the public
subnet to support public application access
and authorized SSH administration.

HTTP access on TCP port 80 is permitted
from all IPv4 addresses.

SSH access on TCP port 22 remains
restricted to an authorized administrator
public IPv4 address using a /32 CIDR.

Administrative access has been successfully
established using AWS Systems Manager
Session Manager.

PostgreSQL is intended to remain accessible
only through the internal Docker network.

No inbound security group rule permits
external access to PostgreSQL port 5432.

Final database isolation will be verified
after application deployment.

### IAM Instance Profile

LabInstanceProfile associates the EC2
instance with the existing LabRole.

This allows supported AWS services to
be accessed using temporary credentials
without storing permanent access keys.

The instance profile and IAM role were
verified in the AWS Management Console.

### Instance Metadata Security

IMDSv2 is required to improve the security
of instance metadata access.

The instance metadata service is enabled.

The HTTP PUT response hop limit is set
to 2 to support AWS credential retrieval
from the application container.

These settings match the team integration
contracts.

Actual credential retrieval from the
application container and S3 access
will be verified after deployment.

## 3. Storage Configuration

The EC2 instance was launched with an
8 GiB root volume.

The separate application data volume
is defined by Bundle 3 as:

- Name: biolab-data
- Type: gp3
- Size: 10 GiB
- Availability Zone: us-east-1a
- Mount point: /mnt/biolab-data

The separate data volume configuration
and mounting are pending.

PostgreSQL data will be stored in:

/mnt/biolab-data/pgdata

The application must not be deployed
until the required data volume is
prepared and mounted.

## 4. Limitations

- Single EC2 instance.
- Single Availability Zone.
- No automatic scaling.
- Limited CPU and memory resources.
- Public IPv4 may change after stop/start.
- HTTP traffic is not encrypted.
- Application performance has not yet
  been evaluated.
- Application-level AWS access has not
  yet been validated.
- Application deployment depends on
  the remaining team deliverables.

Only synthetic data and dedicated demo
accounts should be used over HTTP.

HTTPS should be implemented before
production use.

## 5. Integration Contract Verification

The EC2 configuration was initially
reviewed against docs/integration/contracts.md
on December 11, 2026.

The HTTP inbound rule was updated and
verified on December 14, 2026.

| Requirement | Actual Configuration | Status |
|---|---|---|
| Region | us-east-1 | PASS |
| Availability Zone | us-east-1a | PASS |
| AMI | Amazon Linux 2023 | PASS |
| Instance Type | t3.small | PASS |
| Public Subnet | biolab-public-a | PASS |
| Security Group Name | biolab-web-sg | PASS |
| Project Tag | Project=biolab-portal | PASS |
| IAM Role | LabRole | PASS |
| Instance Profile | LabInstanceProfile | PASS |
| Metadata Service | Enabled | PASS |
| IMDSv2 | Required | PASS |
| Metadata Hop Limit | 2 | PASS |
| SSH Source Restriction | Authorized IPv4 /32 | PASS |
| PostgreSQL Inbound Rule | None | PASS |
| HTTP Source | 0.0.0.0/0 | PASS |

### HTTP Access Policy

The integration contract specifies
TCP port 80 from 0.0.0.0/0.

On December 11, 2026, HTTP access
was initially restricted to an
authorized IPv4 /32 during
infrastructure preparation.

Following team coordination, the HTTP
source was updated to 0.0.0.0/0
on December 14, 2026.

The existing biolab-web-sg security
group was modified without creating
a new security group.

SSH access remains restricted to an
authorized administrator IPv4 /32.

No inbound PostgreSQL rule is configured.

The updated inbound rules were
successfully saved and verified in
the AWS Management Console.

The previous HTTP configuration
discrepancy has been resolved.

The security group configuration now
aligns with the documented integration
contract.

Public network access does not grant
authenticated application privileges.

Application authentication and
role-based authorization must control
access to protected functionality.

Application HTTP connectivity remains
pending runtime validation.

## 6. Deployment Status

The EC2 instance was successfully launched
on December 11, 2026.

The instance reached the Running state
and passed all three AWS status checks.

Administrative access was successfully
established using AWS Systems Manager
Session Manager.

The existing team bootstrap script was
manually copied to the EC2 instance
and executed successfully as ec2-user,
while awaiting the final team GitHub
repository.

### Bootstrap Verification

| Component | Result |
|---|---|
| Operating System | Amazon Linux 2023 |
| Git | 2.50.1 |
| Docker Engine (Server) | 25.0.18 |
| Docker CLI | 25.0.14 |
| Docker Compose | v2.40.3 |
| Docker Buildx | v0.29.1 |
| Docker Service | Active |
| Docker Startup | Enabled |
| Docker Access Without sudo | Successful |
| Bootstrap Script | Completed Successfully |
| Running Application Containers | None - Deployment Pending |

Docker access was verified after logging
out and logging back in as ec2-user.

The docker ps command completed
successfully without sudo.

No application containers were running
at the time of verification because
application deployment had not yet
been performed.

### GitHub Repository Availability

The team GitHub repository is now
available.

Repository:

https://github.com/RietalGharib/CloudProject

The repository was successfully cloned
to the local development computer
on December 14, 2026.

The local main branch was verified
to be up to date with origin/main.

The repository has not yet been
cloned to the EC2 instance.

Application deployment remains pending
until the required Bundle 3 storage
configuration is completed.

## 7. Controlled Stop/Start Verification

A controlled EC2 stop/start operation
was successfully performed on
December 11, 2026.

| Check | Result | Status |
|---|---|---|
| Previous Public IPv4 | 100.31.152.158 | Recorded |
| New Public IPv4 | 3.91.76.67 | Recorded |
| Public IPv4 Changed | Yes | PASS |
| Private IPv4 | 10.0.1.59 - Unchanged | PASS |
| Instance Identity | Unchanged | PASS |
| Instance Status Checks | 3/3 Passed | PASS |
| SSM Reconnection | Successful | PASS |
| Docker Service | Active | PASS |
| Docker Compose | v2.40.3 | PASS |
| Docker Buildx | v0.29.1 | PASS |
| Docker Access Without sudo | Successful | PASS |
| Authorized SSH TCP Connectivity | Successful | PASS |

The installed Docker tooling remained
available after the stop/start operation.

No Docker reinstallation or manual
service startup was required.

Detailed results are documented in:

docs/deployment/public-ip-procedure.md

Application container recovery and
database persistence remain pending
until deployment.

## 8. Network Verification Status

| Test | Result | Status |
|---|---|---|
| Authorized SSH - TCP 22 | Allowed | PASS |
| Unauthorized SSH - TCP 22 | Blocked | PASS |
| External PostgreSQL - TCP 5432 | Blocked | Preliminary Pass |
| Authorized SSH After Stop/Start | Allowed | PASS |
| Public HTTP Inbound Rule | 0.0.0.0/0 | Configuration Verified |
| HTTP - TCP 80 | Not Tested | Pending |
| Application HTTP Response | Not Tested | Pending |

The historical SSH and PostgreSQL
connectivity tests were performed
on December 11, 2026.

The PostgreSQL connectivity test
is preliminary because the database
container had not yet been deployed.

SSH tests confirm TCP connectivity
and do not verify SSH authentication.

The updated public HTTP inbound rule
was verified in the AWS Management
Console on December 14, 2026.

Security group configuration verification
does not demonstrate actual application
availability.

HTTP connectivity and application
response tests will be performed
after deployment.

External PostgreSQL connectivity must
be tested again after database deployment.

The final network configuration should
be validated against the deployed
application environment.

Detailed test results are documented in:

docs/deployment/network-tests.md

## 9. Configuration Evidence

| Evidence File | Description |
|---|---|
| ec2-tags.png | EC2 Name and Project tags |
| ec2-iam-imdsv2.png | IAM role, IMDSv2 and instance status |
| ec2-metadata-options.png | Metadata enabled, IMDSv2 required, hop limit 2 |
| ec2-instance-profile.png | LabInstanceProfile verification |
| 02-bootstrap-verification.png | Docker and bootstrap verification |
| ec2-before-stop.png | Instance details before stopping |
| ec2-stopped.png | Instance in Stopped state |
| ec2-after-start.png | Instance details after starting |
| ec2-post-restart-verification.png | Docker persistence verification |
| ssh-after-restart.png | Authorized SSH TCP connectivity |
| security-group-inbound-updated.png | Public HTTP and restricted SSH verified on 2026-12-14 |

Evidence filenames and storage locations
must be confirmed before final submission.

AWS account identifiers, personal email
addresses and personal IP addresses
should be redacted before publishing
screenshots.

No credentials or private keys should
be included in the evidence.

## 10. Integration References

- docs/integration/contracts.md
- docs/integration/integration-review.md
- docs/deployment/networking.md
- docs/deployment/security-groups.md
- docs/deployment/network-tests.md
- docs/deployment/public-ip-procedure.md
- scripts/bootstrap_ec2.sh
- scripts/deploy.sh
- scripts/integration_check.sh
- compose.yaml

## 11. Remaining Activities

The team GitHub repository is available
and has been cloned successfully to
the local development computer.

The HTTP access policy has been updated
to match the integration contract.

The remaining activities are:

- Confirm the current EC2 state and public IPv4.
- Verify the latest team repository contents.
- Perform local application and login testing.
- Verify that the EBS data volume is prepared and mounted.
- Verify that the required S3 configuration is complete.
- Clone the repository to /opt/biolab-portal on EC2.
- Configure application environment variables.
- Ensure development login is disabled.
- Deploy the application using Docker Compose.
- Verify application and database health.
- Verify container access to AWS credentials.
- Verify application access to S3.
- Complete public HTTP connectivity testing.
- Repeat external PostgreSQL connectivity testing.
- Revalidate authorized and unauthorized SSH connectivity.
- Verify application login and user roles.
- Evaluate resource usage and performance.
- Complete T1 and T6 evidence.
- Update the final documentation and evidence.

## 12. Current Status

The EC2 instance has been successfully
launched, configured and bootstrapped.

The selected infrastructure configuration
aligns with the team integration contracts.

The previous HTTP source discrepancy
was resolved on December 14, 2026.

HTTP port 80 is open to all IPv4 addresses,
while SSH port 22 remains restricted to
an authorized administrator IPv4 /32.

No inbound PostgreSQL rule is configured.

The updated inbound rules were
successfully saved and verified in
the AWS Management Console.

The IAM role, instance profile,
IMDSv2 requirement and metadata
hop limit were previously verified in
the AWS Management Console.

The controlled stop/start operation
and Docker persistence checks
were successful.

The team GitHub repository is now
available on the local development
computer.

Task 2.1 is complete.

Task 2.3 security group configuration
is complete.

The infrastructure and bootstrap
portion of Task 2.4 is complete.

Task 2.5 network validation is
partially complete.

Task 2.6 controlled stop/start and
public IPv4 verification are complete.

Final application deployment, login
verification and runtime integration
validation remain pending.

The remaining deployment activities
depend on the completion of the
required Bundle 3 storage configuration.
