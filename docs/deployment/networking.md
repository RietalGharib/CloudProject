
# VPC and Networking Configuration

**Project:** BioLab Portal  
**Course:** CSE363  
**Task:** 2.2 - VPC and Networking  
**Status:** Infrastructure Verified - Application Deployed (2026-12-16); Formal Network Tests Pending  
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

## 1. VPC Configuration

| Parameter | Value |
|---|---|
| VPC Name | biolab-vpc |
| VPC ID | vpc-06690d06b0e10789c |
| Region | us-east-1 |
| IPv4 CIDR | 10.0.0.0/16 |
| DNS Resolution | Enabled |
| DNS Hostnames | Enabled |
| Project Tag | Project=biolab-portal |
| State | Available |

## 2. Subnet Configuration

| Parameter | Public Subnet | Private Subnet |
|---|---|---|
| Name | biolab-public-a | biolab-private-a |
| Subnet ID | subnet-0d0cf4918c8875572 | subnet-04c08a7bb5c958266 |
| CIDR | 10.0.1.0/24 | 10.0.2.0/24 |
| Availability Zone | us-east-1a | us-east-1a |
| Auto-assign Public IPv4 | Enabled | Disabled |
| State | Available | Available |
| Purpose | EC2 application hosting | Future private resources |

## 3. Internet Gateway

| Parameter | Value |
|---|---|
| Name | biolab-igw |
| Internet Gateway ID | igw-0db61a6dbe6918a68 |
| Attached VPC | biolab-vpc |
| State | Attached |

The Internet Gateway enables internet
connectivity for resources in the public
subnet that have public IP addresses and
appropriate routing and security rules.

The Internet Gateway attachment was
verified in the AWS Management Console.

Outbound internet connectivity was
demonstrated through successful package
installation and Docker plugin downloads
during EC2 bootstrapping.

## 4. Route Tables

### Public Route Table

**Name:** biolab-public-rt

**Route Table ID:** rtb-0dbf9eab0bc512227

**Associated Subnet:** biolab-public-a

| Destination | Target | Status |
|---|---|---|
| 10.0.0.0/16 | local | Active |
| 0.0.0.0/0 | biolab-igw | Active |

The local route supports communication
within the VPC, subject to applicable
security rules.

The default route directs internet-bound
traffic to the Internet Gateway.

### Private Route Table

**Name:** biolab-private-rt

**Route Table ID:** rtb-049aa23c1120e6ae6

**Associated Subnet:** biolab-private-a

| Destination | Target | Status |
|---|---|---|
| 10.0.0.0/16 | local | Active |

The private subnet has no default route
to the internet.

### Main Route Table

| Parameter | Value |
|---|---|
| Route Table ID | rtb-0829bcf0344255bad |
| Main | Yes |
| Subnet Associations | None |
| Routes | Local route only |

The main route table was automatically
created by AWS during VPC creation.

Both project subnets are explicitly
associated with their dedicated
route tables.

All route tables and subnet associations
were verified in the AWS Management
Console and VPC Resource Map.

## 5. Additional Networking Settings

| Parameter | Value |
|---|---|
| NAT Gateway | None |
| VPC Endpoints | None |
| Availability Zones | 1 |

No NAT Gateway is currently required
because the application EC2 instance
is hosted in the public subnet.

The private subnet is reserved for
future resources.

This also avoids additional NAT Gateway
charges.

## 6. Application Network Design

The EC2 instance was successfully
launched in the public subnet with
an automatically assigned public
IPv4 address.

### EC2 Network Configuration

| Parameter | Value |
|---|---|
| Instance Name | biolab-ec2 |
| Instance ID | i-08b83b1807e7954af |
| VPC | biolab-vpc |
| Subnet | biolab-public-a |
| Private IPv4 | 10.0.1.59 |
| Public IPv4 Assignment | Automatic |
| Elastic IP | None |
| Security Group | biolab-web-sg |
| Security Group ID | sg-05371a44031c388e2 |
| Administrative Access | AWS SSM Session Manager |

### Security Group Access Policy

The active security group controls
network access to the EC2 instance.

| Traffic | Protocol | Port | Source | Policy |
|---|---|---|---|---|
| HTTP | TCP | 80 | 0.0.0.0/0 | Public access allowed |
| SSH | TCP | 22 | Authorized administrator IPv4 /32 | Restricted |
| PostgreSQL | TCP | 5432 | No inbound rule | External access not permitted |

HTTP access was initially restricted
to an authorized public IPv4 address
on December 11, 2026.

On December 14, 2026, the HTTP inbound
rule was updated to allow connections
from all IPv4 addresses.

The SSH source restriction was retained.

No inbound rule was added for PostgreSQL.

The updated inbound rules were
successfully saved and verified in
the AWS Management Console.

The updated access policy aligns with
the team integration contract.

No VPC, subnet, route table, or Internet
Gateway changes were made as part of
this security group update.

Public HTTP access does not grant
authenticated application privileges.

Application authentication and role-based
authorization must protect restricted
application functionality.

### Docker Compose Network

The planned Docker Compose deployment
runs two services:

- app: Flask application.
- db: PostgreSQL database.

Host TCP port 80 will be mapped to
application container port 8000.

PostgreSQL will use port 5432 internally
on the Docker Compose network.

The database port will not be published
to the EC2 host or exposed to the internet.

Application deployment and actual
container port configuration remain
pending.

### Network Architecture

```text
Internet
    |
Internet Gateway (biolab-igw)
    |
VPC (10.0.0.0/16)
    |
    +-- Public Subnet (10.0.1.0/24)
    |       |
    |       Security Group (biolab-web-sg)
    |       |
    |       +-- HTTP TCP 80: Public IPv4 access
    |       +-- SSH TCP 22: Authorized IPv4 /32
    |       +-- TCP 5432: No inbound rule
    |       |
    |       EC2 Instance (biolab-ec2)
    |       |
    |       Docker Compose Network (Planned)
    |           |
    |           +-- Flask Application (8000)
    |           +-- PostgreSQL Database (5432)
    |
    +-- Private Subnet (10.0.2.0/24)
            |
            Reserved for future resources
            No default internet route
```

The diagram represents the implemented
AWS infrastructure and the planned
application container configuration.

### Public IPv4 Management

The automatically assigned public IPv4
address changed after the AWS Academy
Learner Lab session expired and a new
session was started.

The EC2 instance ID remained unchanged.

A controlled EC2 stop/start operation
was also successfully performed on
December 11, 2026.

| Parameter | Recorded Result |
|---|---|
| Previous Public IPv4 | 100.31.152.158 |
| New Public IPv4 | 3.91.76.67 |
| Private IPv4 | 10.0.1.59 - Unchanged |
| Instance Identity | Unchanged |
| Public IPv4 Changed | Yes |

These public IPv4 addresses represent
historical observations.

The current public IPv4 address must
be confirmed before deployment and
runtime connectivity testing.

The observed address changes are documented
in docs/deployment/public-ip-procedure.md.

## 7. Resource Tagging

The following project resources were
verified in the AWS Management Console.

| Resource | Name Tag | Project Tag | Status |
|---|---|---|---|
| VPC | biolab-vpc | biolab-portal | Verified |
| Public Subnet | biolab-public-a | biolab-portal | Verified |
| Private Subnet | biolab-private-a | biolab-portal | Verified |
| Public Route Table | biolab-public-rt | biolab-portal | Verified |
| Private Route Table | biolab-private-rt | biolab-portal | Verified |
| Internet Gateway | biolab-igw | biolab-portal | Verified |
| Security Group | biolab-web-sg | biolab-portal | Verified |
| EC2 Instance | biolab-ec2 | biolab-portal | Verified |

All eight listed project resources
have the expected Name and Project tags.

Resource tagging supports identification,
CLI automation, and project cleanup.

Resource tagging was verified on
December 11, 2026.

## 8. Design Rationale

- A custom VPC provides a dedicated
  network environment for the project.

- Public and private subnets separate
  internet-facing and future private resources.

- Separate route tables control routing
  for each subnet.

- The single-AZ design reduces complexity
  for the academic deployment.

- The Internet Gateway provides an internet
  route for the public subnet.

- The private subnet has no direct
  internet route.

- The active security group controls
  permitted connections to the EC2 instance.

- Public HTTP access supports the
  application accessibility requirement
  defined by the integration contract.

- Restricting SSH access to an authorized
  administrator IPv4 address reduces
  unnecessary administrative exposure.

- Keeping PostgreSQL inaccessible from
  external networks protects the database
  from direct external connections.

- Avoiding a NAT Gateway reduces
  unnecessary infrastructure costs.

- AWS Systems Manager Session Manager
  provides administrative access without
  requiring an inbound SSH connection.

## 9. Limitations

- No multi-AZ redundancy.
- No NAT Gateway for private resources.
- No direct internet access from the
  private subnet.
- The planned application and database
  containers share one EC2 instance.
- The private subnet is reserved for
  future resources.
- The automatically assigned public IPv4
  address may change after stop/start.
- HTTP traffic is not encrypted.
- Port 80 permits connections from
  all IPv4 addresses.
- Outbound IPv4 traffic is unrestricted.
- Final application-level connectivity and
  database isolation remain unverified.

Only synthetic data and dedicated demo
accounts should be used over HTTP.

Real passwords, personal information,
and sensitive data must not be transmitted
over unencrypted HTTP.

HTTPS should be implemented before
production use.

## 10. Validation and Evidence

**Initial Verification Date:** 2026-12-11

**Inbound Rule Update Verification Date:** 2026-12-14

**Environment:** AWS Academy Learner Lab

**Region:** us-east-1

| Verification Item | Status |
|---|---|
| VPC creation | Verified |
| DNS settings | Verified |
| Public subnet configuration | Verified |
| Private subnet configuration | Verified |
| Public IPv4 auto-assignment | Verified |
| Private subnet public IPv4 auto-assignment disabled | Verified |
| Public route table | Verified |
| Private route table | Verified |
| Main route table | Verified |
| Subnet associations | Verified |
| Internet Gateway attachment | Verified |
| Resource names | Verified |
| Project resource tags | 8/8 Verified |
| VPC Resource Map | Verified |
| EC2 launch in public subnet | Verified |
| EC2 security group association | Verified |
| Security group inbound rules | Updated and Verified |
| Public HTTP inbound rule | Verified on 2026-12-14 |
| Restricted SSH inbound rule | Verified on 2026-12-14 |
| No PostgreSQL inbound rule | Verified on 2026-12-14 |
| Security group outbound rules | Verified on 2026-12-11 |
| EC2 status checks | 3/3 Passed on 2026-12-11 |
| SSM administrative connectivity | Successful |
| Outbound package downloads | Successful |
| EC2 bootstrap execution | Successful |
| Docker service availability | Active at last verification |
| Public IPv4 address change | Observed |
| Controlled EC2 stop/start | Passed |
| HTTP connectivity | Pending |
| Authorized SSH connectivity | Pass |
| Unauthorized SSH blocking | Pass |
| External PostgreSQL blocking | Preliminary Pass |
| Docker network isolation | Pending |

The original infrastructure configuration
was verified on December 11, 2026.

The security group inbound configuration
was updated and verified on December 14, 2026.

The remaining infrastructure settings
were not independently revalidated
during the December 14 update.

### VPC Resource Map Verification

The AWS VPC Resource Map confirms:

- One custom VPC with CIDR 10.0.0.0/16.
- Two subnets in us-east-1a.
- Three route tables, including the
  automatically created main route table.
- One attached Internet Gateway.
- One public subnet routed to the internet.
- Zero private subnets routed to the internet.
- One explicit subnet association for
  each dedicated project route table.

The observed configuration matches
the documented network design.

### Preliminary Network Connectivity Results

The following connectivity tests were
performed on December 11, 2026,
before application deployment.

| Test | Expected Result | Actual Result | Status |
|---|---|---|---|
| Authorized SSH - TCP 22 | Allowed | TCP connection succeeded | Pass |
| Unauthorized SSH - TCP 22 | Blocked | TCP connection failed | Pass |
| External PostgreSQL - TCP 5432 | Blocked | TCP connection failed | Preliminary Pass |
| Authorized SSH after EC2 stop/start | Allowed | TCP connection succeeded | Pass |
| Public HTTP - TCP 80 | Allowed after deployment | Not tested | Pending |

The SSH tests demonstrate TCP
connectivity behavior and do not
verify SSH authentication.

The PostgreSQL result is preliminary
because the database container had
not yet been deployed.

The PostgreSQL connectivity test must
be repeated after database deployment.

The historical network tests were
performed before the HTTP access
policy was updated on December 14, 2026.

The final network configuration should
be validated again after deployment.

Detailed commands, expected results,
actual results, and test evidence are
documented in:

docs/deployment/network-tests.md

### Configuration Evidence

AWS Management Console screenshots
document the networking configuration.

Evidence filenames:

- vpc-resource-map.png
- vpc-tags.png
- public-subnet-tags.png
- private-subnet-tags.png
- public-route-table-tags.png
- private-route-table-tags.png
- internet-gateway-tags.png
- security-group-tags.png
- security-group-inbound.png
- security-group-inbound-updated.png
- security-group-outbound.png
- ec2-tags.png

The original security-group-inbound.png
documents the initial restricted
HTTP and SSH configuration.

The security-group-inbound-updated.png
documents the updated public HTTP
and restricted SSH configuration
verified on December 14, 2026.

### Runtime Evidence

The following evidence was collected
during preliminary network testing
and controlled EC2 stop/start verification:

- ssh-authorized-allowed.png
- ssh-unauthorized-blocked.png
- postgresql-external-blocked.png
- ssh-after-restart.png
- ec2-post-restart-verification.png

Evidence filenames and storage locations
must be confirmed before final submission.

Account identifiers, personal information,
and authorized administrator IP addresses
should be redacted before publishing
screenshots.

No credentials or private keys should
be included in the evidence.

### Pending Runtime Evidence

- Public HTTP connectivity from an
  external network.
- Successful application HTTP response.
- Application health endpoint verification.
- Final authorized SSH connectivity.
- Final unauthorized SSH blocking.
- External PostgreSQL blocking after
  database deployment.
- Actual Docker network configuration.
- Verification that PostgreSQL port 5432
  is not published to the EC2 host.
- Final T1 and T6 network evidence.

Formal network connectivity validation
will be completed under Task 2.5.

Successful outbound connectivity and
SSM access do not replace the required
inbound connectivity and blocking tests.

Security group configuration verification
does not establish actual application
availability.

## 11. Integration References

- docs/integration/contracts.md
- docs/integration/integration-review.md
- docs/deployment/ec2-configuration.md
- docs/deployment/security-groups.md
- docs/deployment/network-tests.md
- docs/deployment/public-ip-procedure.md
- scripts/bootstrap_ec2.sh
- scripts/deploy.sh
- scripts/integration_check.sh
- compose.yaml

The updated network access policy
aligns with the integration contract:

- Public HTTP access on TCP port 80.
- Restricted SSH access on TCP port 22.
- No external PostgreSQL inbound rule.
- Internal Docker Compose communication
  between the application and database.

The previous HTTP access discrepancy
was resolved on December 14, 2026.

## 12. Deployment Status

The custom VPC, public and private
subnets, route tables, and Internet
Gateway have been successfully created.

The networking configuration and subnet
associations were verified through
the AWS Management Console.

The VPC Resource Map confirms the
implemented network architecture.

Name and Project tags were verified
for all eight listed project resources.

The biolab-ec2 instance was successfully
launched in the public subnet and
associated with biolab-web-sg.

The instance passed all three AWS
status checks during initial verification.

Administrative access through AWS
Systems Manager Session Manager
was successfully established.

Outbound connectivity was demonstrated
through successful package installation
and Docker plugin downloads.

The EC2 bootstrap script was executed
successfully.

The controlled EC2 stop/start operation
confirmed public IPv4 reassignment,
instance identity persistence, and
Docker tooling availability.

Preliminary network connectivity
tests were successfully performed.

On December 14, 2026, the HTTP inbound
rule was updated to allow public
IPv4 access from 0.0.0.0/0.

SSH access remains restricted to an
authorized administrator IPv4 /32.

No inbound PostgreSQL rule is configured.

The updated inbound rules were
successfully saved and verified in
the AWS Management Console.

The team GitHub repository is now
available and was successfully cloned
to the local development computer.

The repository has not yet been
deployed to the EC2 instance.

Task 2.2 infrastructure configuration
and configuration evidence are complete.

Task 2.3 security group configuration
is complete.

Task 2.5 network validation is
partially complete.

Task 2.6 public IPv4 and controlled
stop/start verification are complete.

Application deployment remains pending
until the required Bundle 3 storage
configuration is completed.

Final application-level network
validation, database isolation,
and T1 and T6 evidence remain pending.
