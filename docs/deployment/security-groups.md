
# Security Group Configuration

**Project:** BioLab Portal  
**Course:** CSE363  
**Task:** 2.3 - Security Groups  
**Status:** Configured, Associated and Runtime Verified - Final Evidence Commit Pending  
**Initial Verification Date:** 2026-12-11  
**Final Runtime Verification Date:** 2026-12-16  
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

The active security group contains exactly two inbound rules.

HTTP access is permitted from all IPv4 addresses to support public access to the BioLab Portal.

SSH access remains restricted to an authorized administrator public IPv4 address using a /32 CIDR.

No inbound rule is configured for PostgreSQL port 5432.

All other new inbound connections are implicitly denied by this security group unless explicitly permitted.

The updated inbound rules were successfully saved and verified in the AWS Management Console on 2026-12-14.

The inbound configuration was reviewed again during final verification on 2026-12-16.

Final runtime connectivity tests confirmed that the configured rules produced the expected allowed and blocked connections.

The authorized administrator source IP is omitted from this document for privacy.

### Configuration Change History

| Date | Change |
|---|---|
| 2026-12-11 | HTTP and SSH initially restricted to an authorized public IPv4 address (/32). |
| 2026-12-14 | HTTP source updated to 0.0.0.0/0 to align with the integration contract. SSH restriction retained. |
| 2026-12-16 | Existing inbound rules reverified and final runtime connectivity tests completed. No additional rule changes were required. |

## 3. Outbound Rules

| Type | Protocol | Port | Destination | Status |
|---|---|---|---|---|
| All traffic | All | All | 0.0.0.0/0 | Verified |

The active security group contains one outbound rule.

The outbound configuration was initially verified on 2026-12-11 and reviewed again on 2026-12-16.

The default outbound rule is retained to support:

- Package installation.
- Docker installation.
- Docker image downloads.
- Operating system updates.
- Required external service access.
- AWS Systems Manager connectivity.

Successful package installation and Docker plugin downloads during EC2 bootstrapping demonstrated functional outbound connectivity.

Outbound access does not automatically permit unsolicited inbound connections.

Security groups are stateful, so response traffic for permitted connections is automatically allowed.

## 4. Rule Rationale

### HTTP Access - Port 80

Allows users to access the BioLab Portal through a web browser.

The deployed Docker Compose configuration maps EC2 host port 80 to application container port 8000.

HTTP access is permitted from 0.0.0.0/0 to support public web access and comply with the project integration contract.

Public network access does not grant authenticated application privileges.

Application authentication and role-based authorization control access to protected functionality.

Final application verification on 2026-12-16 confirmed:

- Successful external browser access.
- HTTP 200 from the login endpoint.
- HTTP 200 from the health endpoint.
- Successful student and technician login.
- Role-based access restrictions.
- Successful student logout.
- Redirection of unauthenticated users to the login page.

TCP port 80 was also successfully reached from a mobile hotspot using a different public source address from the authorized SSH source.

This confirms that public HTTP access is not restricted to the administrator's network.

### SSH Access - Port 22

Allows authorized administrators to manage the EC2 instance remotely.

SSH access is restricted to an authorized public IPv4 address using a /32 CIDR.

SSH must never be opened to 0.0.0.0/0.

Authorized SSH authentication is also required for successful login.

Administrative access has been successfully established using AWS Systems Manager Session Manager.

SSM access does not require an inbound SSH rule and does not replace SSH connectivity validation.

Final connectivity tests on 2026-12-16 confirmed:

- TCP port 22 was reachable from the authorized Wi-Fi network.
- TCP port 22 was not reachable from the unauthorized mobile hotspot.
- The mobile hotspot could successfully reach TCP port 80.

The authorized public source address was checked against the configured security group /32 source.

The unauthorized test was performed using a different public source address.

The successful HTTP connectivity test from the same mobile hotspot served as a positive control.

These SSH tests verify TCP connectivity behavior and do not establish successful SSH authentication.

### Database Protection - Port 5432

PostgreSQL communicates with the Flask application through the internal Docker Compose network.

The application and database containers run on the same EC2 instance in the public subnet.

PostgreSQL is not deployed in the private VPC subnet.

Database isolation is provided by:

- Internal Docker Compose communication.
- No published PostgreSQL host port.
- No inbound security group rule for TCP port 5432.

The team integration check on 2026-12-16 confirmed that:

- The application and database containers were healthy.
- PostgreSQL had no published host port.
- Nothing was listening on host TCP port 5432.
- The application could communicate with PostgreSQL.

The final external PostgreSQL connectivity test was repeated after database deployment.

The external connection attempt to TCP port 5432 failed as expected.

The public application health endpoint returned HTTP 200 and reported successful database connectivity.

This confirms the observed external database isolation while preserving application-to-database communication.

## 5. Resource Tagging

The following tags were verified in the AWS Management Console:

| Key | Value | Status |
|---|---|---|
| Name | biolab-web-sg | Verified |
| Project | biolab-portal | Verified |

Verification date: 2026-12-11.

These tags support resource identification, CLI automation, and project cleanup.

The original tagging verification is retained as a historical result.

A separate full tagging audit was not performed during the final runtime verification.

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

Security groups control network connectivity but do not replace application authentication or authorization.

The application must independently enforce access restrictions for protected functionality.

## 7. Security Limitations

- HTTP traffic is not encrypted.
- Port 80 is accessible from all IPv4 addresses.
- Outbound IPv4 traffic is unrestricted.
- Authorized administrator public IP addresses may change.
- Additional administrative source IPs require security group rule updates.
- The application and database containers share one EC2 instance.
- No Elastic IP is configured.
- Formal penetration testing and network performance benchmarking were not performed.

Only synthetic data and dedicated demo accounts should be used over HTTP.

Production credentials, personal information, and sensitive data must not be transmitted over unencrypted HTTP.

HTTPS should be implemented before production use.

Outbound rules should be reviewed and restricted further for production use.

The automatically assigned EC2 public IPv4 address must be checked after each stop/start operation.

The authorized administrator source IP must also be confirmed before performing SSH connectivity tests.

Additional infrastructure is not required for the completed core security group verification.

## 8. Validation Results

### Historical Connectivity Verification

The following tests were performed on 2026-12-11, before application deployment.

| Test | Expected Result | Actual Result | Status |
|---|---|---|---|
| HTTP on port 80 | Allowed after deployment | Not tested at that time | Historical Pending |
| SSH on port 22 from an authorized IP | Allowed | TCP connection succeeded | PASS |
| SSH on port 22 from an unauthorized IP | Blocked | TCP connection failed | PASS |
| External PostgreSQL connection on port 5432 | Blocked | TCP connection failed before database deployment | Preliminary Pass |

Authorized SSH connectivity was also verified after the controlled EC2 stop/start procedure.

The historical PostgreSQL test was preliminary because the database container had not yet been deployed.

The historical connectivity tests were performed before the HTTP source update on 2026-12-14.

### Final Runtime Connectivity Verification

**Verification Date:** 2026-12-16

**Environment:** AWS Academy Learner Lab

**Target EC2 Public IPv4:** 50.19.46.28

The final tests were performed after successful application and database deployment.

Windows PowerShell Test-NetConnection was used to verify TCP connectivity.

| Test | Source | Expected TCP Result | Actual TCP Result | Status |
|---|---|---|---|---|
| Public HTTP - TCP 80 | Mobile hotspot | True | True | PASS |
| Authorized SSH - TCP 22 | Authorized Wi-Fi | True | True | PASS |
| Unauthorized SSH - TCP 22 | Mobile hotspot | False | False | PASS |
| External PostgreSQL - TCP 5432 | External Wi-Fi | False | False | PASS |

### Final Test Summary

| Metric | Result |
|---|---|
| Total Network Tests | 4 |
| Passed | 4 |
| Failed | 0 |
| Expected Allowed Connections | 2 |
| Successful Allowed Connections | 2 |
| Expected Blocked Connections | 2 |
| Successfully Blocked Connections | 2 |

A blocked connection is considered a successful test when blocking is the expected security behavior.

The unauthorized SSH test and the public HTTP positive control were performed using the same mobile hotspot.

This provides additional evidence that the unauthorized network had connectivity to the EC2 instance on the permitted web port while SSH remained inaccessible.

The final PostgreSQL isolation test was performed after database deployment.

The SSH results demonstrate TCP connectivity only and do not verify SSH authentication.

### Application-Level Verification

| Check | Expected Result | Actual Result | Status |
|---|---|---|---|
| Public browser access | Application reachable | Login page displayed | PASS |
| Login endpoint | HTTP 200 | HTTP 200 | PASS |
| Health endpoint | HTTP 200 | HTTP 200 | PASS |
| Database health | OK | OK | PASS |
| Student login | Allowed | Successful | PASS |
| Technician login | Allowed | Successful | PASS |
| Student access to technician schedule | Denied | 403 Forbidden displayed | PASS |
| Technician access to student bookings | Denied | 403 Forbidden displayed | PASS |
| Student logout | Successful | Signed-out confirmation displayed | PASS |
| Unauthenticated access to bookings | Redirect to login | Redirected to login | PASS |

The public health endpoint returned:

```json
{"database":"ok","status":"ok"}
```

The application-level access restrictions were verified separately from the security group connectivity tests.

### Team Integration Verification

The team integration check completed on 2026-12-16 with:

- 21 passed.
- 0 failed.
- 0 skipped.

Relevant integration results include:

- Public HTTP security group rule verified.
- Restricted SSH security group rule verified.
- No PostgreSQL inbound security group rule.
- No published PostgreSQL host port.
- No listener on host TCP port 5432.
- Healthy application and database containers.
- Successful application health response.
- Successful in-container LabRole credential retrieval.

The integration results are documented in:

`evidence/integration/check-20261216-1808.txt`

Successful package installation and SSM access demonstrate functional outbound connectivity but do not replace inbound security tests.

Detailed test commands, expected results, actual results, and evidence mappings are documented in:

`docs/deployment/network-tests.md`

The recorded EC2 public IPv4 address is historical and must not be assumed to remain valid after stop/start.

## 9. Configuration Evidence

### Historical Configuration Evidence

The initial security group configuration was verified using AWS Management Console screenshots.

| Evidence File | Verification |
|---|---|
| security-group-inbound.png | Initial restricted inbound rules |
| security-group-inbound-updated.png | Public HTTP and restricted SSH rules |
| security-group-outbound.png | One outbound rule |
| security-group-tags.png | Name and Project tags |

The updated inbound configuration was verified on 2026-12-14.

The outbound rule and resource tags were initially verified on 2026-12-11.

These historical filenames are retained for traceability. Their repository locations are not asserted here.

### Final Configuration Evidence

The final security group configuration was reviewed on 2026-12-16.

| Evidence File | Verification |
|---|---|
| `evidence/T1/T1-02-ec2-instance-configuration.png` | EC2 instance configuration |
| `evidence/T1/T1-03-security-group-inbound.png` | Public HTTP and restricted SSH rules |
| `evidence/T1/T1-04-security-group-outbound.png` | One outbound rule permitting all IPv4 traffic |

The final inbound configuration confirms:

- Correct security group name and ID.
- Correct VPC association.
- HTTP access on TCP port 80 from 0.0.0.0/0.
- SSH access on TCP port 22 restricted to a /32 source.
- Exactly two inbound rules.
- No inbound PostgreSQL rule.

The final outbound configuration confirms one rule permitting all IPv4 traffic to 0.0.0.0/0.

### Final Runtime Evidence

| Evidence File | Verification |
|---|---|
| `evidence/T6/T6-01-postgresql-external-blocked.png` | External PostgreSQL connection blocked |
| `evidence/T6/T6-02-ssh-authorized-source-allowed.png` | Authorized SSH TCP connectivity |
| `evidence/T6/T6-03-ssh-unauthorized-source-blocked.png` | Unauthorized SSH connection blocked |
| `evidence/T6/T6-04-http-public-source-allowed.png` | Public HTTP connectivity from mobile hotspot |
| `evidence/T1/T1-08-ec2-public-web-access.png` | Public application browser access |
| `evidence/T1/T1-09-login-http-200.png` | Login endpoint HTTP 200 |
| `evidence/T1/T1-10-ec2-health-check.png` | Application and database health |
| `evidence/T1/T1-13-ec2-unauthenticated-access-blocked.png` | Unauthenticated access protection |
| `evidence/T1/T1-15-ec2-technician-student-route-denied.png` | Technician access restriction |
| `evidence/T1/T1-16-ec2-student-technician-route-denied.png` | Student access restriction |
| `evidence/ec2-run-2026-12-16.md` | Team deployment and runtime evidence |
| `evidence/integration/check-20261216-1808.txt` | Team integration verification |

Additional login and logout evidence is prepared under `evidence/T1/`.

Configuration screenshots do not replace runtime connectivity test results.

The final configuration and runtime evidence together document the observed network access behavior.

### Evidence Publication Status

The final T1 and T6 network screenshots have been prepared under their corresponding evidence directories.

AWS account identifiers, personal information, and personal public source IP addresses must be redacted before publication.

Credentials, private keys, session cookies and authentication tokens must not be included in the published evidence.

Final evidence privacy review and repository commit remain pending.

The network component of T6 has been successfully verified.

Overall T6 completion also depends on the IAM permission evidence maintained by Bundle 3.

Formal test statuses are maintained in:

`docs/testing/test-sheet.md`

## 10. Integration References

- `docs/integration/contracts.md`
- `docs/integration/integration-review.md`
- `docs/deployment/networking.md`
- `docs/deployment/ec2-configuration.md`
- `docs/deployment/network-tests.md`
- `docs/deployment/public-ip-procedure.md`
- `docs/deployment/ec2-session-runbook.md`
- `docs/storage/iam-permission-matrix.md`
- `docs/testing/test-sheet.md`
- `scripts/integration_check.sh`
- `compose.yaml`
- `evidence/ec2-run-2026-12-16.md`
- `evidence/integration/check-20261216-1808.txt`

The updated security group configuration aligns with the documented integration contract:

- HTTP: TCP 80 from 0.0.0.0/0.
- SSH: TCP 22 from an authorized administrator IP (/32).
- PostgreSQL: No external inbound rule.
- Outbound: All IPv4 traffic permitted.

The previous HTTP source restriction discrepancy was resolved on 2026-12-14.

The deployed Docker Compose configuration also satisfies the requirement that PostgreSQL must not publish a host port.

Final runtime verification on 2026-12-16 confirmed the intended allowed and blocked connections.

The security group controls network access and is separate from IAM permission controls.

The detailed IAM permission verification is maintained by Bundle 3.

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

The active security group configuration was reviewed again during final verification on 2026-12-16.

No additional security group creation, consolidation, or rule modification was required during the final runtime verification.

## 12. Deployment Status

The following configuration items have been verified:

- Correct VPC association.
- Public HTTP inbound rule.
- Restricted SSH inbound rule.
- No PostgreSQL inbound rule.
- Default outbound rule.
- Correct resource tags during initial verification.
- Completed EC2 instance association.
- Updated inbound configuration evidence.

Administrative access through AWS Systems Manager Session Manager was successfully established.

The EC2 bootstrap script was executed successfully, including the installation of Docker and required dependencies.

Initial configuration verification date: 2026-12-11.

Updated inbound configuration verification date: 2026-12-14.

Final runtime verification date: 2026-12-16.

The application was successfully deployed through team coordination on 2026-12-16.

Final runtime connectivity verification confirmed:

- Public HTTP access on TCP port 80.
- Authorized SSH TCP connectivity on port 22.
- Unauthorized SSH blocking on port 22.
- External PostgreSQL blocking on port 5432 after database deployment.
- Successful application and database health verification.
- Successful application authentication and role-based access restrictions.

All four final network connectivity tests matched the expected results.

### Related Bundle 2 Task Status

| Task | Status |
|---|---|
| 2.3 - Security Group Configuration | Complete |
| 2.5 - Network Connectivity Verification | Complete - 4/4 successful |
| 2.7 - Application Login Verification | Complete |
| 2.9 - T1 and T6 Network Evidence | Verification complete; evidence review and commit pending |

The network component of T6 has been successfully verified.

The overall T6 status also depends on the corresponding IAM permission evidence maintained by Bundle 3.

Formal T1 and T6 statuses must follow the evidence commit rule in `docs/testing/test-sheet.md`.

The EC2 instance was stopped and the Learner Lab session was ended following final verification.

Before the next demonstration, the current EC2 public IPv4 address and authorized administrator source IP must be confirmed.

No additional security group changes are required for the completed core Bundle 2 verification.
