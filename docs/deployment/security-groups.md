# Security Group Configuration

**Project:** BioLab Portal  
**Course:** CSE363  
**Task:** 2.3 - Security Groups  
**Status:** Created, Configured, Associated and Verified - Runtime Validation Pending

## 1. Security Group Details

| Parameter | Value |
|---|---|
| Name | biolab-web-sg |
| Security Group ID | sg-05371a44031c388e2 |
| VPC | biolab-vpc |
| VPC ID | vpc-06690d06b0e10789c |
| Region | us-east-1 |
| Associated Instance | biolab-ec2 |
| Instance ID | i-08b83b1807e7954af |
| Instance Association | Completed |
| Purpose | Security group for BioLab Portal EC2 instance |

## 2. Inbound Rules

| Type | Protocol | Port | Source | Status |
|---|---|---|---|---|
| HTTP | TCP | 80 | Authorized public IPv4 address (/32) | Verified |
| SSH | TCP | 22 | Authorized administrator public IPv4 address (/32) | Verified |

Both inbound rules are restricted
to the same authorized public IPv4
address using a /32 CIDR.

The active security group contains
exactly two inbound rules.

No inbound rule is configured for
PostgreSQL port 5432.

Neither HTTP nor SSH is open to
0.0.0.0/0.

All other new inbound connections are
implicitly denied by this security group
unless explicitly permitted.

The actual rules were verified in the
AWS Management Console on 2026-12-11.

The authorized source IP is omitted
from this document for privacy.

## 3. Outbound Rules

| Type | Protocol | Port | Destination | Status |
|---|---|---|---|---|
| All traffic | All | All | 0.0.0.0/0 | Verified |

The active security group contains
one outbound rule.

The default outbound rule is retained
to support:

- Package installation.
- Docker installation.
- Docker image downloads.
- Operating system updates.
- Required external service access.
- AWS Systems Manager connectivity.

Outbound access does not automatically
permit unsolicited inbound connections.

## 4. Rule Rationale

### HTTP Access - Port 80

Allows authorized users to access the
BioLab Portal through a web browser.

The planned Docker Compose configuration
maps host port 80 to application
container port 8000.

HTTP access is restricted to an authorized
public IPv4 address using a /32 CIDR.

This restriction limits unnecessary
internet exposure during the academic
deployment.

Additional authorized users can be added
after coordination with the project team.

### SSH Access - Port 22

Allows authorized administrators to
manage the EC2 instance remotely.

SSH access is restricted to an authorized
public IPv4 address using a /32 CIDR.

SSH must never be opened to 0.0.0.0/0.

Authorized SSH authentication is also
required for successful login.

Administrative access has been successfully
established using AWS Systems Manager
Session Manager.

SSM access does not require an inbound
SSH rule and does not replace SSH
connectivity validation.

### Database Protection - Port 5432

PostgreSQL is designed to communicate
with the Flask application through the
internal Docker Compose network.

Port 5432 must not be published to
the EC2 host.

No inbound security group rule allows
external access to PostgreSQL.

The actual Docker port configuration
will be verified after deployment.

## 5. Resource Tagging

The following tags were verified
in the AWS Management Console:

| Key | Value | Status |
|---|---|---|
| Name | biolab-web-sg | Verified |
| Project | biolab-portal | Verified |

Verification date: 2026-12-11.

These tags support resource identification,
CLI automation, and project cleanup.

## 6. Security Principles

- Restrict administrative access.
- Restrict web access to authorized sources.
- Do not expose database ports.
- Use authorized SSH authentication.
- Never share private keys or credentials.
- Review rules when authorized IPs change.
- Apply the principle of least privilege.
- Security groups are stateful.

Stateful security groups automatically
allow response traffic for permitted
connections.

## 7. Security Limitations

- HTTP traffic is not encrypted.
- Outbound IPv4 traffic is unrestricted.
- Authorized public IP addresses may change.
- Additional authorized users require
  security group rule updates.

Only synthetic data and dedicated demo
accounts should be used.

HTTPS should be implemented before
production use.

Outbound rules should be reviewed and
restricted further for production use.

## 8. Validation Plan

| Test | Expected Result | Actual Result |
|---|---|---|
| HTTP on port 80 from an authorized IP | Allowed | Pending |
| SSH on port 22 from an unauthorized IP | Blocked | Pending |
| External PostgreSQL connection on port 5432 | Blocked | Pending |

Runtime connectivity tests will be
performed after application deployment.

Test commands, actual results, and
screenshots will be recorded during
Task 2.5.

Successful package installation and
SSM access demonstrate functional
outbound connectivity but do not
replace inbound security tests.

## 9. Configuration Evidence

The active security group configuration
was verified using AWS Management
Console screenshots.

| Evidence File | Verification |
|---|---|
| security-group-inbound.png | Two restricted inbound rules |
| security-group-outbound.png | One outbound rule |
| security-group-tags.png | Name and Project tags |

The screenshots confirm:

- Correct security group name and ID.
- Correct VPC association.
- HTTP access restricted to a /32 source.
- SSH access restricted to a /32 source.
- No inbound PostgreSQL rule.
- Default outbound IPv4 rule.
- Correct Name and Project tags.

The updated screenshots correspond
to the active biolab-web-sg resource.

Account identifiers, personal information,
and authorized source IP addresses should
be redacted before publishing evidence.

These screenshots verify configuration
but do not represent runtime
connectivity test results.

## 10. Integration References

- docs/integration/contracts.md
- docs/deployment/networking.md
- docs/deployment/ec2-configuration.md
- docs/deployment/network-tests.md
- compose.yaml

The implemented HTTP source restriction
differs from the previously documented
public HTTP access policy.

The integration documentation should
be aligned with the implemented
configuration after team confirmation.

## 11. Security Group Consolidation

Two security groups were initially
available for the BioLab Portal.

The redundant security group was removed
to avoid duplicate resources.

| Parameter | Value |
|---|---|
| Removed Security Group | biolab-sg |
| Removed Security Group ID | sg-037c1e5cd3b4ce3c0 |
| Active Security Group | biolab-web-sg |
| Active Security Group ID | sg-05371a44031c388e2 |

The active security group retains
the same inbound and outbound rule
configuration.

This configuration was confirmed
through the AWS Management Console.

The biolab-web-sg security group is
associated with the running EC2 instance.

## 12. Deployment Status

The active security group is associated
with biolab-vpc and biolab-ec2.

The following configuration items
have been verified:

- Correct VPC association.
- Restricted HTTP inbound rule.
- Restricted SSH inbound rule.
- No PostgreSQL inbound rule.
- Default outbound rule.
- Correct resource tags.
- Completed EC2 instance association.
- Updated configuration evidence.

Administrative access through AWS
Systems Manager Session Manager
was successfully established.

The EC2 bootstrap script was executed
successfully, including the installation
of Docker and required dependencies.

Configuration verification date:
2026-12-11.

Task 2.3 security group configuration
and configuration evidence are complete.

Application deployment is pending.

Runtime connectivity validation is
pending Task 2.5.