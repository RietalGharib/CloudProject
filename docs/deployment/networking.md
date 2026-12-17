
# VPC and Networking Configuration

**Project:** BioLab Portal  
**Course:** CSE363  
**Task:** 2.2 - VPC and Networking  
**Status:** Infrastructure and Runtime Network Validation Complete - Final Evidence Commit Pending  
**Initial Verification Date:** 2026-12-11  
**Final Runtime Verification Date:** 2026-12-16  
**Last Updated:** 2026-12-17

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

The Internet Gateway enables internet connectivity for resources in the public subnet that have public IP addresses and appropriate routing and security rules.

The Internet Gateway attachment was verified in the AWS Management Console.

Outbound internet connectivity was demonstrated through successful package installation and Docker plugin downloads during EC2 bootstrapping.

Final public application connectivity was successfully verified on December 16, 2026.

## 4. Route Tables

### Public Route Table

**Name:** biolab-public-rt

**Route Table ID:** rtb-0dbf9eab0bc512227

**Associated Subnet:** biolab-public-a

| Destination | Target | Status |
|---|---|---|
| 10.0.0.0/16 | local | Active |
| 0.0.0.0/0 | biolab-igw | Active |

The local route supports communication within the VPC, subject to applicable security rules.

The default route directs internet-bound traffic to the Internet Gateway.

### Private Route Table

**Name:** biolab-private-rt

**Route Table ID:** rtb-049aa23c1120e6ae6

**Associated Subnet:** biolab-private-a

| Destination | Target | Status |
|---|---|---|
| 10.0.0.0/16 | local | Active |

The private subnet has no default route to the internet.

### Main Route Table

| Parameter | Value |
|---|---|
| Route Table ID | rtb-0829bcf0344255bad |
| Main | Yes |
| Subnet Associations | No explicit subnet associations |
| Routes | Local route only |

The main route table was automatically created by AWS during VPC creation.

Both project subnets are explicitly associated with their dedicated route tables.

All route tables and subnet associations were initially verified in the AWS Management Console and VPC Resource Map on December 11, 2026.

The VPC Resource Map and dedicated public and private route tables were reviewed again during final verification on December 16, 2026.

## 5. Additional Networking Settings

| Parameter | Value |
|---|---|
| NAT Gateway | None |
| VPC Endpoints | None |
| Availability Zones | 1 |

No NAT Gateway is currently required because the application EC2 instance is hosted in the public subnet.

The private subnet is reserved for future resources.

This also avoids additional NAT Gateway charges.

## 6. Application Network Design

The EC2 instance was successfully launched in the public subnet with an automatically assigned public IPv4 address.

### EC2 Network Configuration

| Parameter | Value |
|---|---|
| Instance Name | biolab-ec2 |
| Instance ID | i-08b83b1807e7954af |
| VPC | biolab-vpc |
| Subnet | biolab-public-a |
| Private IPv4 | 10.0.1.59 |
| Public IPv4 Assignment | Automatic |
| Last Recorded Public IPv4 | 50.19.46.28 |
| Elastic IP | None |
| Security Group | biolab-web-sg |
| Security Group ID | sg-05371a44031c388e2 |
| Administrative Access | AWS SSM Session Manager |

The last recorded public IPv4 address represents the final verification session on December 16, 2026.

It must not be assumed to remain valid after the instance is stopped and restarted.

### Security Group Access Policy

The active security group controls network access to the EC2 instance.

| Traffic | Protocol | Port | Source | Policy |
|---|---|---|---|---|
| HTTP | TCP | 80 | 0.0.0.0/0 | Public access allowed |
| SSH | TCP | 22 | Authorized administrator IPv4 /32 | Restricted |
| PostgreSQL | TCP | 5432 | No inbound rule | External access not permitted |

The outbound security group rule permits all IPv4 traffic to 0.0.0.0/0.

HTTP access was initially restricted to an authorized public IPv4 address on December 11, 2026.

On December 14, 2026, the HTTP inbound rule was updated to allow connections from all IPv4 addresses.

The SSH source restriction was retained.

No inbound rule was added for PostgreSQL.

The updated inbound rules were successfully saved and verified in the AWS Management Console.

The updated access policy aligns with the team integration contract.

No VPC, subnet, route table, or Internet Gateway changes were made as part of this security group update.

The inbound and outbound security group rules were reviewed again on December 16, 2026.

Final runtime connectivity tests confirmed the intended allowed and blocked connections.

Public HTTP access does not grant authenticated application privileges.

Application authentication and role-based authorization protect restricted application functionality.

### Docker Compose Network

The application was deployed through team coordination on December 16, 2026.

The Docker Compose deployment runs two services:

- app: Flask application.
- db: PostgreSQL database.

Host TCP port 80 is mapped to application container port 8000.

PostgreSQL uses port 5432 internally on the Docker Compose network.

The database port is not published to the EC2 host.

The application and database containers run on the same EC2 instance in the public subnet.

The database is not deployed in the private VPC subnet.

Database isolation is provided by:

- Internal Docker Compose communication.
- No published PostgreSQL host port.
- No security group inbound rule for TCP port 5432.

The team integration check on December 16, 2026 confirmed that the database has no published host port and that nothing listens on host TCP port 5432.

Final external connectivity testing also confirmed that TCP port 5432 was not reachable after database deployment.

PostgreSQL data is stored on the separate EBS volume at:

`/mnt/biolab-data/pgdata`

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
    |       Host TCP 80 -> Application TCP 8000
    |       |
    |       Docker Compose Network
    |           |
    |           +-- Flask Application (8000)
    |           |
    |           +-- PostgreSQL Database (5432)
    |                   No published host port
    |                   |
    |                   EBS-backed PostgreSQL data
    |
    +-- Private Subnet (10.0.2.0/24)
            |
            Reserved for future resources
            No default internet route
```

The diagram represents the implemented AWS infrastructure and deployed application container configuration.

The private VPC subnet and the internal Docker Compose network are separate networking concepts.

### Public IPv4 Management

The automatically assigned public IPv4 address changed after the AWS Academy Learner Lab session expired and a new session was started.

The EC2 instance ID remained unchanged.

A controlled EC2 stop/start operation was also successfully performed on December 11, 2026.

| Parameter | Recorded Result |
|---|---|
| Previous Public IPv4 | 100.31.152.158 |
| New Public IPv4 | 3.91.76.67 |
| Private IPv4 | 10.0.1.59 - Unchanged |
| Instance Identity | Unchanged |
| Public IPv4 Changed | Yes |

An additional post-deployment stop/start verification was performed by Bundle 4 on December 16, 2026.

| Parameter | Recorded Result |
|---|---|
| Previous Public IPv4 | 54.91.154.105 |
| New Public IPv4 | 100.27.185.42 |
| Private IPv4 | 10.0.1.59 - Unchanged |
| Application Recovery | Successful |
| External Health Endpoint | HTTP 200 |

The public IPv4 recorded during final Bundle 2 verification was 50.19.46.28.

All recorded public IPv4 addresses represent historical observations.

No Elastic IP was allocated.

The current public IPv4 address must be confirmed before each new deployment or demonstration session.

The observed address changes are documented in:

- `docs/deployment/public-ip-procedure.md`
- `evidence/ec2-run-2026-12-16.md`

## 7. Resource Tagging

The following project resources were verified in the AWS Management Console.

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

All eight listed project resources have the expected Name and Project tags according to the initial verification.

Resource tagging supports identification, CLI automation, and project cleanup.

Resource tagging was verified on December 11, 2026.

A separate full tagging audit was not performed during the final runtime verification.

## 8. Design Rationale

- A custom VPC provides a dedicated network environment for the project.
- Public and private subnets separate internet-facing and future private resources.
- Separate route tables control routing for each subnet.
- The single-AZ design reduces complexity for the academic deployment.
- The Internet Gateway provides an internet route for the public subnet.
- The private subnet has no direct internet route.
- The active security group controls permitted connections to the EC2 instance.
- Public HTTP access supports the application accessibility requirement defined by the integration contract.
- Restricting SSH access to an authorized administrator IPv4 address reduces unnecessary administrative exposure.
- Keeping PostgreSQL inaccessible from external networks protects the database from direct external connections.
- Avoiding a NAT Gateway reduces unnecessary infrastructure costs.
- AWS Systems Manager Session Manager provides administrative access without requiring an inbound SSH connection.
- The internal Docker network supports application-to-database communication without publishing the database port to the host.

## 9. Limitations

- No multi-AZ redundancy.
- No NAT Gateway for private resources.
- No direct internet access from the private subnet.
- The application and database containers share one EC2 instance.
- The private subnet is reserved for future resources.
- The automatically assigned public IPv4 address may change after stop/start.
- No Elastic IP is configured.
- HTTP traffic is not encrypted.
- Port 80 permits connections from all IPv4 addresses.
- Outbound IPv4 traffic is unrestricted.
- Formal network performance, throughput and load testing were not performed.
- Application availability depends on the EC2 instance and active lab resources.

Only synthetic data and dedicated demo accounts should be used over HTTP.

Production credentials, personal information, and sensitive data must not be transmitted over unencrypted HTTP.

HTTPS should be implemented before production use.

Additional infrastructure is not required for the completed core networking verification.

## 10. Validation and Evidence

**Initial Verification Date:** 2026-12-11

**Inbound Rule Update Verification Date:** 2026-12-14

**Final Runtime Verification Date:** 2026-12-16

**Environment:** AWS Academy Learner Lab

**Region:** us-east-1

### Infrastructure and Runtime Verification

| Verification Item | Status |
|---|---|
| VPC creation | Verified |
| DNS settings | Verified on 2026-12-11 |
| Public subnet configuration | Verified |
| Private subnet configuration | Verified |
| Public IPv4 auto-assignment | Verified on 2026-12-11 |
| Private subnet public IPv4 auto-assignment disabled | Verified on 2026-12-11 |
| Public route table | Reverified on 2026-12-16 |
| Private route table | Reverified on 2026-12-16 |
| Main route table | Initially verified on 2026-12-11 |
| Subnet associations | Verified |
| Internet Gateway attachment | Verified |
| Resource names | Verified |
| Project resource tags | 8/8 Verified on 2026-12-11 |
| VPC Resource Map | Reverified on 2026-12-16 |
| EC2 launch in public subnet | Verified |
| EC2 security group association | Verified |
| Security group inbound rules | Reverified on 2026-12-16 |
| Public HTTP inbound rule | Verified on 2026-12-16 |
| Restricted SSH inbound rule | Verified on 2026-12-16 |
| No PostgreSQL inbound rule | Verified on 2026-12-16 |
| Security group outbound rules | Verified on 2026-12-16 |
| EC2 status checks | 3/3 Passed on 2026-12-16 |
| SSM administrative connectivity | Successfully established |
| Outbound package downloads | Successful during bootstrap |
| EC2 bootstrap execution | Successful on 2026-12-11 |
| Docker service availability | Verified during bootstrap and deployment |
| Public IPv4 address change | Observed |
| Controlled EC2 stop/start | Passed |
| HTTP connectivity | PASS |
| Authorized SSH TCP connectivity | PASS |
| Unauthorized SSH blocking | PASS |
| External PostgreSQL blocking after deployment | PASS |
| Database host port isolation | Verified by team integration check |
| Application health endpoint | HTTP 200 |
| Student and technician login | Successful |
| Role-based access restrictions | Verified |

The original infrastructure configuration was verified on December 11, 2026.

The security group inbound configuration was updated and verified on December 14, 2026.

The final verification on December 16, 2026 focused on the deployed application, VPC Resource Map, dedicated route tables, security group configuration and runtime connectivity.

Not every historical infrastructure setting was independently rechecked during the final session.

### VPC Resource Map Verification

The AWS VPC Resource Map confirms:

- One custom VPC with CIDR 10.0.0.0/16.
- Two subnets in us-east-1a.
- Three route tables, including the automatically created main route table.
- One attached Internet Gateway.
- One public subnet with an internet route.
- Zero private subnets with an internet route.
- One explicit subnet association for each dedicated project route table.

The observed configuration matches the documented network design.

### Historical Network Connectivity Results

The following connectivity tests were performed on December 11, 2026, before application deployment.

| Test | Expected Result | Actual Result | Status |
|---|---|---|---|
| Authorized SSH - TCP 22 | Allowed | TCP connection succeeded | PASS |
| Unauthorized SSH - TCP 22 | Blocked | TCP connection failed | PASS |
| External PostgreSQL - TCP 5432 | Blocked | TCP connection failed | Preliminary Pass |
| Authorized SSH after EC2 stop/start | Allowed | TCP connection succeeded | PASS |
| Public HTTP - TCP 80 | Allowed after deployment | Not tested at that time | Historical Pending |

The historical PostgreSQL result was preliminary because the database container had not yet been deployed.

The historical network tests were performed before the HTTP access policy was updated on December 14, 2026.

### Final Network Connectivity Results

The final network connectivity tests were performed on December 16, 2026, after application and database deployment.

Target public IPv4: 50.19.46.28

| Test | Source | Expected TCP Result | Actual TCP Result | Status |
|---|---|---|---|---|
| Public HTTP - TCP 80 | Mobile hotspot | True | True | PASS |
| External PostgreSQL - TCP 5432 | External Wi-Fi | False | False | PASS |
| Authorized SSH - TCP 22 | Authorized Wi-Fi | True | True | PASS |
| Unauthorized SSH - TCP 22 | Mobile hotspot | False | False | PASS |

Summary:

- Tests executed: 4.
- Successful tests: 4.
- Failed tests: 0.

The external PostgreSQL test was repeated after database deployment.

The authorized SSH source matched the configured security group /32 source.

The unauthorized SSH test was performed using a different public source address.

Public HTTP connectivity from the same mobile hotspot served as a positive control for the unauthorized SSH test.

SSH tests demonstrate TCP connectivity behavior and do not verify SSH authentication.

### Application HTTP Verification

| Check | Actual Result |
|---|---|
| External browser access | Successful |
| Root endpoint | Redirected to login |
| Login endpoint | HTTP 200 |
| Health endpoint | HTTP 200 |
| Student login | Successful |
| Technician login | Successful |
| Unauthorized cross-role access | 403 Forbidden displayed |
| Student logout | Successful |
| Unauthenticated protected route access | Redirected to login |

The public health endpoint returned:

```json
{"database":"ok","status":"ok"}
```

The team integration check completed with 21 passed, 0 failed and 0 skipped.

The integration check confirmed that PostgreSQL has no published host port and that the application can communicate with the database.

Detailed commands, expected results, actual results, and test evidence are documented in:

`docs/deployment/network-tests.md`

### Final Configuration Evidence

| Evidence File | Description |
|---|---|
| `evidence/T1/T1-01-ec2-running-status.png` | EC2 running state and status checks |
| `evidence/T1/T1-02-ec2-instance-configuration.png` | EC2 configuration |
| `evidence/T1/T1-03-security-group-inbound.png` | Public HTTP and restricted SSH |
| `evidence/T1/T1-04-security-group-outbound.png` | Outbound IPv4 policy |
| `evidence/T1/T1-05-vpc-resource-map.png` | VPC Resource Map |
| `evidence/T1/T1-06-public-route-table.png` | Public route table |
| `evidence/T1/T1-07-private-route-table.png` | Private route table |

### Final Runtime Evidence

| Evidence File | Description |
|---|---|
| `evidence/T1/T1-08-ec2-public-web-access.png` | Public application access |
| `evidence/T1/T1-09-login-http-200.png` | Login endpoint HTTP 200 |
| `evidence/T1/T1-10-ec2-health-check.png` | Application and database health |
| `evidence/T6/T6-01-postgresql-external-blocked.png` | External PostgreSQL blocking |
| `evidence/T6/T6-02-ssh-authorized-source-allowed.png` | Authorized SSH TCP connectivity |
| `evidence/T6/T6-03-ssh-unauthorized-source-blocked.png` | Unauthorized SSH blocking |
| `evidence/T6/T6-04-http-public-source-allowed.png` | Public HTTP positive control |
| `evidence/ec2-run-2026-12-16.md` | Team deployment evidence |
| `evidence/integration/check-20261216-1808.txt` | Team integration verification |

Additional authentication and role-based access evidence is prepared under `evidence/T1/`.

### Historical Configuration Evidence

The initial infrastructure verification included the following screenshot records:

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

The original security-group-inbound.png documents the initial restricted HTTP and SSH configuration.

The security-group-inbound-updated.png documents the updated public HTTP and restricted SSH configuration verified on December 14, 2026.

### Historical Runtime Evidence

The preliminary network testing and controlled EC2 stop/start verification included:

- ssh-authorized-allowed.png
- ssh-unauthorized-blocked.png
- postgresql-external-blocked.png
- ssh-after-restart.png
- ec2-post-restart-verification.png

These historical filenames are retained for traceability. Their repository locations are not asserted here.

### Evidence Publication Status

The final T1 and T6 network screenshots have been prepared under their corresponding evidence directories.

AWS account identifiers, personal information, and authorized administrator public IP addresses must be redacted before publication.

Credentials, private keys, session cookies and authentication tokens must not be included in the evidence.

Final evidence privacy review and repository commit remain pending.

The network component of T6 has been successfully verified.

Overall T6 completion also depends on the IAM permission evidence maintained by Bundle 3.

Formal test statuses are maintained in:

`docs/testing/test-sheet.md`

Successful outbound connectivity and SSM access do not replace the required inbound connectivity and blocking tests.

Security group configuration verification alone does not establish actual application availability.

The final runtime tests provide additional evidence of the observed connectivity behavior.

## 11. Integration References

- `docs/integration/contracts.md`
- `docs/integration/integration-review.md`
- `docs/deployment/ec2-configuration.md`
- `docs/deployment/security-groups.md`
- `docs/deployment/network-tests.md`
- `docs/deployment/public-ip-procedure.md`
- `docs/deployment/ec2-session-runbook.md`
- `docs/storage/iam-permission-matrix.md`
- `docs/testing/test-sheet.md`
- `scripts/bootstrap_ec2.sh`
- `scripts/deploy.sh`
- `scripts/integration_check.sh`
- `compose.yaml`
- `evidence/ec2-run-2026-12-16.md`
- `evidence/integration/check-20261216-1808.txt`

The implemented network access policy aligns with the integration contract:

- Public HTTP access on TCP port 80.
- Restricted SSH access on TCP port 22.
- No external PostgreSQL inbound rule.
- No published PostgreSQL host port.
- Internal Docker Compose communication between the application and database.

The previous HTTP access discrepancy was resolved on December 14, 2026.

The final network connectivity tests confirmed the intended allowed and blocked connections on December 16, 2026.

## 12. Deployment Status

The custom VPC, public and private subnets, route tables, and Internet Gateway were successfully created.

The networking configuration and subnet associations were verified through the AWS Management Console.

The VPC Resource Map confirms the implemented network architecture.

Name and Project tags were initially verified for all eight listed project resources.

The biolab-ec2 instance was successfully launched in the public subnet and associated with biolab-web-sg.

Administrative access through AWS Systems Manager Session Manager was successfully established.

Outbound connectivity was demonstrated through successful package installation and Docker plugin downloads.

The EC2 bootstrap script was executed successfully.

The initial controlled EC2 stop/start operation confirmed public IPv4 reassignment, instance identity persistence, and Docker tooling availability.

On December 14, 2026, the HTTP inbound rule was updated to allow public IPv4 access from 0.0.0.0/0.

SSH access remains restricted to an authorized administrator IPv4 /32.

No inbound PostgreSQL rule is configured.

The application was successfully deployed through team coordination on December 16, 2026, following completion of the required Bundle 3 storage configuration.

The application and database communicate through the internal Docker Compose network.

The database port is not published to the EC2 host.

The team integration check completed with 21 passed, 0 failed and 0 skipped.

Final Bundle 2 runtime verification confirmed:

- EC2 running state and 3/3 status checks.
- Public application access.
- Successful login and health endpoint responses.
- Authorized SSH TCP connectivity.
- Unauthorized SSH blocking.
- External PostgreSQL blocking after deployment.
- Public HTTP connectivity from an independent external network.
- Application authentication and role-based access restrictions.

All four final network connectivity tests matched the expected results.

### Related Bundle 2 Task Status

| Task | Status |
|---|---|
| 2.2 - VPC and Networking | Complete |
| 2.3 - Security Group Configuration | Complete |
| 2.5 - Network Connectivity Verification | Complete - 4/4 successful |
| 2.6 - Public IPv4 and Stop/Start Verification | Complete |
| 2.7 - Application Login Verification | Complete |
| 2.9 - T1 and T6 Network Evidence | Verification complete; evidence review and commit pending |

The overall T6 status also depends on the corresponding IAM evidence.

The instance was stopped and the Learner Lab session was ended following final verification.

Before the next demonstration, the current public IPv4 address, authorized SSH source, EBS mount and application health must be confirmed.

No additional networking infrastructure is required for the completed core Bundle 2 verification.
