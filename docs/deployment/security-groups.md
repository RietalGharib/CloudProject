
# Security Group Configuration

**Project:** BioLab Portal  
**Course:** CSE363  
**Task:** 2.3 - Security Groups  
**Status:** Created, Configured, Associated and Verified - Application deployed and reachable over HTTP (2026-12-16); final external PostgreSQL test pending  
**Last Updated:** 2026-12-17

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
| HTTP | TCP | 80 | 0.0.0.0/0 | Verified |
| SSH | TCP | 22 | Authorized administrator public IPv4 address (/32) | Verified |
| HTTPS | TCP | 443 | 0.0.0.0/0 | Added 2026-12-17 (bonus) |

The active security group contains three inbound rules: HTTP and SSH for the required deployment, and HTTPS (added 2026-12-17) for the bonus MCP endpoint.

HTTP access is permitted from all IPv4 addresses to support public access to the BioLab Portal.

SSH access remains restricted to an authorized administrator public IPv4 address using a /32 CIDR.

No inbound rule is configured for PostgreSQL port 5432.

All other new inbound connections are implicitly denied by this security group unless explicitly permitted.

The updated inbound rules were successfully saved and verified in the AWS Management Console on 2026-12-14.

The authorized administrator source IP is omitted from this document for privacy.

### Configuration Change History

| Date | Change |
|---|---|
| 2026-12-11 | HTTP and SSH initially restricted to an authorized public IPv4 address (/32). |
| 2026-12-14 | HTTP source updated to 0.0.0.0/0 to align with the integration contract. SSH restriction retained. |
| 2026-12-17 | HTTPS (TCP 443) from 0.0.0.0/0 added for the bonus Caddy proxy in front of the MCP server. Added by Rietal Kamal with the account owner's agreement. |

## 3. Outbound Rules

| Type | Protocol | Port | Destination | Status |
|---|---|---|---|---|
| All traffic | All | All | 0.0.0.0/0 | Verified |

The active security group contains one outbound rule, as verified on 2026-12-11.

The default outbound rule is retained to support:

- Package installation.
- Docker installation.
- Docker image downloads.
- Operating system updates.
- Required external service access.
- AWS Systems Manager connectivity.

Outbound access does not automatically permit unsolicited inbound connections.

## 4. Rule Rationale

### HTTP Access - Port 80

Allows users to access the BioLab Portal through a web browser.

The planned Docker Compose configuration maps host port 80 to application container port 8000.

HTTP access is permitted from 0.0.0.0/0 to support public web access and comply with the project integration contract.

Public network access does not grant authenticated application privileges. Application authentication and role-based authorization must control access to protected functionality.

HTTP connectivity and application access were verified after deployment on 2026-12-16: `/health` and `/login` returned 200 from outside AWS (`evidence/ec2-run-2026-12-16.md`).

### HTTPS Access - Port 443 (bonus)

Allows Claude and Codex to reach the remote MCP server at `https://<MCP_DOMAIN>/mcp` through the Caddy reverse proxy (Compose profile `bonus`).

Caddy obtains its Let's Encrypt certificate with the TLS-ALPN challenge on port 443, so port 80 stays with the application.

The MCP and agent containers publish no ports; only Caddy listens on 443. Every MCP request needs a per-user bearer token, and requests without one get 401.

If the bonus is not deployed, this rule can be removed without affecting the required application.

### SSH Access - Port 22

Allows authorized administrators to manage the EC2 instance remotely.

SSH access is restricted to an authorized public IPv4 address using a /32 CIDR.

SSH must never be opened to 0.0.0.0/0.

Authorized SSH authentication is also required for successful login.

Administrative access has been successfully established using AWS Systems Manager Session Manager.

SSM access does not require an inbound SSH rule and does not replace SSH connectivity validation.

### Database Protection - Port 5432

PostgreSQL is designed to communicate with the Flask application through the internal Docker Compose network.

Port 5432 must not be published to the EC2 host.

No inbound security group rule allows external access to PostgreSQL.

The actual Docker port configuration was verified after deployment: only the app publishes a host port (80); `db` publishes none (`evidence/T2/ports.txt`), and the integration check confirmed nothing listens on host port 5432 (`evidence/integration/check-20261216-1808.txt`).

## 5. Resource Tagging

The following tags were verified in the AWS Management Console:

| Key | Value | Status |
|---|---|---|
| Name | biolab-web-sg | Verified |
| Project | biolab-portal | Verified |

Verification date: 2026-12-11.

These tags support resource identification, CLI automation, and project cleanup.

## 6. Security Principles

- Restrict administrative access to authorized sources.
- Expose only the required public web port.
- Do not expose database ports.
- Enforce application authentication and role-based authorization.
- Use authorized SSH authentication.
- Never share private keys or credentials.
- Review rules when authorized administrator IPs change.
- Apply the principle of least privilege.
- Security groups are stateful.

Stateful security groups automatically allow response traffic for permitted connections.

## 7. Security Limitations

- HTTP traffic is not encrypted.
- Port 80 is accessible from all IPv4 addresses.
- Outbound IPv4 traffic is unrestricted.
- Authorized administrator public IP addresses may change.
- Additional administrative source IPs require security group rule updates.

Only synthetic data and dedicated demo accounts should be used.

Real passwords, personal information, and sensitive data must not be transmitted over unencrypted HTTP.

HTTPS should be implemented before production use.

Outbound rules should be reviewed and restricted further for production use.

## 8. Validation Results

| Test | Expected Result | Actual Result | Status |
|---|---|---|---|
| HTTP on port 80 from an external network | Allowed | `/health` and `/login` returned 200 from outside AWS on 2026-12-16 | Pass |
| SSH on port 22 from an authorized IP | Allowed | TCP connection succeeded | Pass |
| SSH on port 22 from an unauthorized IP | Blocked | TCP connection failed | Pass |
| External PostgreSQL connection on port 5432 | Blocked | TCP connection failed before database deployment | Preliminary Pass |

The SSH and preliminary PostgreSQL connectivity tests were performed on 2026-12-11.

Authorized SSH connectivity was also verified after the controlled EC2 stop/start procedure.

The HTTP connectivity test was performed after application deployment on 2026-12-16 (`evidence/ec2-run-2026-12-16.md`). For PostgreSQL, the integration check confirmed that no host port 5432 is published and no security-group rule opens it; a final external TCP 5432 connection attempt against the running database is still to be recorded (Task 2.5).

The historical connectivity tests were performed before the HTTP source update on 2026-12-14.

The complete network validation should be repeated against the final deployed environment.

Test commands, actual results, and screenshots are documented in Task 2.5.

Successful package installation and SSM access demonstrate functional outbound connectivity but do not replace inbound security tests.

## 9. Configuration Evidence

The active security group configuration was verified using AWS Management Console screenshots.

| Evidence File | Verification |
|---|---|
| security-group-inbound.png | Initial restricted inbound rules |
| security-group-inbound-updated.png | Public HTTP and restricted SSH rules |
| security-group-outbound.png | One outbound rule |
| security-group-tags.png | Name and Project tags |

The updated inbound configuration screenshot confirms:

- Correct security group name and ID.
- Correct VPC association.
- HTTP access on TCP port 80 from 0.0.0.0/0.
- SSH access on TCP port 22 restricted to a /32 source.
- Exactly two inbound rules (a third rule, HTTPS 443 for the bonus, was added on 2026-12-17; see section 2).
- No inbound PostgreSQL rule.
- Successful modification of the inbound rules.

The updated inbound configuration was verified on 2026-12-14.

The outbound rule and resource tags were previously verified on 2026-12-11.

Account identifiers, personal information, and authorized source IP addresses should be redacted before publishing evidence.

Configuration screenshots do not replace runtime connectivity test results.

## 10. Integration References

- docs/integration/contracts.md
- docs/deployment/networking.md
- docs/deployment/ec2-configuration.md
- docs/deployment/network-tests.md
- compose.yaml

The updated security group configuration aligns with the documented integration contract:

- HTTP: TCP 80 from 0.0.0.0/0.
- SSH: TCP 22 from an authorized administrator IP (/32).
- PostgreSQL: No external inbound rule.
- Outbound: All IPv4 traffic permitted.

The previous HTTP source restriction discrepancy was resolved on 2026-12-14.

## 11. Security Group Consolidation

Two security groups were initially available for the BioLab Portal.

The redundant security group was removed to avoid duplicate resources.

| Parameter | Value |
|---|---|
| Removed Security Group | biolab-sg |
| Removed Security Group ID | sg-037c1e5cd3b4ce3c0 |
| Active Security Group | biolab-web-sg |
| Active Security Group ID | sg-05371a44031c388e2 |

The active security group was retained and its HTTP inbound rule was subsequently updated on 2026-12-14.

The biolab-web-sg security group was previously verified as associated with the BioLab Portal EC2 instance.

## 12. Deployment Status

The following configuration items have been verified:

- Correct VPC association.
- Public HTTP inbound rule.
- Restricted SSH inbound rule.
- No PostgreSQL inbound rule.
- Default outbound rule.
- Correct resource tags.
- Completed EC2 instance association.
- Updated inbound configuration evidence.

Administrative access through AWS Systems Manager Session Manager was successfully established.

The EC2 bootstrap script was executed successfully, including the installation of Docker and required dependencies.

Initial configuration verification date: 2026-12-11.

Updated inbound configuration verification date: 2026-12-14.

Task 2.3 security group configuration is complete.

The application was deployed on 2026-12-16 and is reachable over HTTP. The final external PostgreSQL connection test (Task 2.5) remains pending.
