
# Network Connectivity Tests

**Project:** BioLab Portal  
**Course:** CSE363  
**Task:** 2.5 - Network Testing  
**Status:** Partially Executed - Application Deployed (2026-12-16); Post-Deployment Tests Pending  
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
> The post-deployment tests in this document (NET-01 and the final PostgreSQL test) have **not** been re-run in this format and stay pending for their owner; the facts above only remove the "application not deployed" blocker.

## 1. Objective

Verify that the BioLab Portal is publicly accessible
over HTTP while unauthorized SSH and external
database connections are blocked.

Additionally, verify that authorized SSH
connectivity is permitted by the configured
security group.

The final network tests must demonstrate
that public application access is available
without exposing administrative access
or the PostgreSQL database.

## 2. Test Environment

| Parameter | Value |
|---|---|
| EC2 Instance | biolab-ec2 |
| Instance ID | i-08b83b1807e7954af |
| VPC | biolab-vpc |
| Security Group | biolab-web-sg |
| Security Group ID | sg-05371a44031c388e2 |
| Region | us-east-1 |
| Availability Zone | us-east-1a |
| Initial Test Public IPv4 | 100.31.152.158 |
| Public IPv4 After Controlled Stop/Start | 3.91.76.67 |
| Testing Tool | Windows PowerShell |
| Preliminary Test Date | 2026-12-11 |
| Inbound Rule Update Date | 2026-12-14 |
| Environment | AWS Academy Learner Lab |

The recorded public IPv4 addresses represent
historical instance addresses at the time
of testing.

The public IPv4 address is automatically
assigned and may change after stop/start.

The current public IPv4 address must be
confirmed before executing further tests.

## 3. Prerequisites

| Prerequisite | Status |
|---|---|
| EC2 instance running during initial tests | Verified |
| EC2 status checks during initial tests | 3/3 Passed |
| Security group rules configured | Verified |
| Updated public HTTP inbound rule | Verified on 2026-12-14 |
| Restricted SSH inbound rule | Verified on 2026-12-14 |
| No PostgreSQL inbound rule | Verified on 2026-12-14 |
| Docker Engine installed | Verified |
| Docker service active during initial tests | Verified |
| Docker Compose installed | Verified |
| Docker Compose application services running | Pending |
| Historical public IPv4 recorded | Completed |
| Authorized SSH test source available | Verified |
| Unauthorized SSH test source available | Verified |
| Team GitHub repository available locally | Completed |
| EBS data volume mounted | Pending |
| Application deployment | Pending |

The infrastructure prerequisites were
initially verified on December 11, 2026.

The updated inbound rules were verified
on December 14, 2026.

The current EC2 instance state and public
IPv4 must be checked before final testing.

Application deployment remains pending.

## 4. Test Source Verification

The public IPv4 address of each test
source was checked using:

```powershell
Invoke-RestMethod -Uri "https://checkip.amazonaws.com"
```

Two external network sources were used:

| Source | Network | SSH Authorization | Current HTTP Policy |
|---|---|---|---|
| Source A | Original Wi-Fi | Authorized | Allowed |
| Source B | Mobile Data Hotspot | Unauthorized | Allowed |

During the preliminary tests, Source A
matched the /32 IPv4 address configured
in the security group.

Source B used a different public IPv4
address that was not authorized for SSH.

Personal public IP addresses are omitted
from this document for privacy.

No security group rules were modified
during the preliminary connectivity tests
on December 11, 2026.

On December 14, 2026, the HTTP inbound
rule was updated to allow connections
from all IPv4 addresses.

The SSH source restriction remained
unchanged.

Source authorization must be checked
again before the final SSH tests because
public client IP addresses may change.

## 5. Test Cases

### NET-01: Allowed Public HTTP Access

**Source:** External client connected
to an internet-accessible network.

The final HTTP test should also be
performed from Source B or another
network that is not authorized for SSH.

This demonstrates that public HTTP
access does not require an authorized
administrator source IP.

**Command:**

```powershell
Test-NetConnection -ComputerName PUBLIC_IP -Port 80
```

Replace PUBLIC_IP with the current
EC2 public IPv4 address.

**Expected Result:**

TcpTestSucceeded: True

**Additional HTTP verification:**

```powershell
curl.exe -i http://PUBLIC_IP/
```

Expected: A valid application HTTP response,
such as a successful response or an expected
redirect to the login page.

**Health endpoint verification:**

```powershell
curl.exe -i http://PUBLIC_IP/health
```

Expected: HTTP 200 with a healthy
application and database response,
according to the integration contract.

**Browser verification:**

```text
http://PUBLIC_IP/
```

Expected: The BioLab Portal is accessible
through an external web browser.

**Actual Result:** Pending

**Status:** Not Run

**Evidence:** Pending

**Reason:**

The public HTTP inbound rule has been
successfully configured and verified.

However, the Flask application has not
yet been deployed using Docker Compose.

Security group configuration alone does
not demonstrate application availability.

This test will be executed after the
application becomes available.

Only synthetic data and dedicated demo
accounts should be used over HTTP.

### NET-02: Blocked Unauthorized SSH

**Source:** Mobile Data Hotspot with
an unauthorized public IPv4 address.

**Execution Date:** 2026-12-11

**Command:**

```powershell
Test-NetConnection -ComputerName 100.31.152.158 -Port 22
```

**Expected Result:**

TcpTestSucceeded: False

**Actual Result:**

```text
WARNING: TCP connect failed
WARNING: Ping failed with status: TimedOut

RemotePort      : 22
PingSucceeded   : False
TcpTestSucceeded: False
```

**Status:** PASS

**Evidence:**

ssh-unauthorized-blocked.png

**Conclusion:**

The TCP connection to SSH port 22
failed from the unauthorized network.

The result matches the expected
security group behavior.

The successful authorized SSH test
provides a comparison showing that
port 22 was reachable from the
authorized network.

A failed TCP connection alone does
not conclusively identify the security
group as the cause of the failure.

The comparative results are consistent
with the configured source restrictions.

The SSH inbound rule remained restricted
after the HTTP configuration update
on December 14, 2026.

This test should be repeated against
the final deployed environment.

### NET-03: Blocked Database Access

**Source:** External client connected
to the original Wi-Fi network.

**Execution Date:** 2026-12-11

**Command:**

```powershell
Test-NetConnection -ComputerName 100.31.152.158 -Port 5432
```

**Expected Result:**

TcpTestSucceeded: False

**Actual Result:**

```text
RemotePort      : 5432
TcpTestSucceeded: False
```

**Status:** Preliminary Pass

**Evidence:**

postgresql-external-blocked.png

The screenshot was captured and
included in the Bundle 2 evidence PDF.

**Conclusion:**

External TCP connectivity to
PostgreSQL port 5432 failed.

The configured security group does
not contain an inbound rule for
port 5432.

However, PostgreSQL had not yet
been deployed at the time of testing.

Therefore, this result alone does
not demonstrate database isolation
while PostgreSQL is running.

The test must be repeated after
application and database deployment.

Final validation must also confirm:

- PostgreSQL is running internally.
- The application can communicate with
  PostgreSQL through the Docker network.
- PostgreSQL port 5432 is not published
  to the EC2 host.
- External TCP connectivity to port 5432
  remains blocked.

No inbound PostgreSQL rule was added
during the December 14 security
group update.

### NET-04: Allowed Authorized SSH

**Source:** Original Wi-Fi network
with an authorized public IPv4 address.

**Execution Date:** 2026-12-11

**Command:**

```powershell
Test-NetConnection -ComputerName 100.31.152.158 -Port 22
```

**Expected Result:**

TcpTestSucceeded: True

**Actual Result:**

```text
RemotePort      : 22
InterfaceAlias  : Wi-Fi
TcpTestSucceeded: True
```

**Status:** PASS

**Evidence:**

ssh-authorized-allowed.png

**Conclusion:**

The EC2 instance accepted a TCP
connection on SSH port 22 from
the authorized network.

This confirms SSH port reachability.

It does not demonstrate successful
SSH authentication or login.

This test also provides a positive
control for NET-02.

The SSH source restriction remained
unchanged during the HTTP rule update
on December 14, 2026.

The authorized source IPv4 must be
confirmed before repeating this test.

### NET-05: Authorized SSH After EC2 Stop/Start

**Source:** Original authorized Wi-Fi network.

**Execution Date:** 2026-12-11

A controlled EC2 stop/start operation
was successfully performed.

The public IPv4 address changed from
100.31.152.158 to 3.91.76.67.

The private IPv4 address and instance
identity remained unchanged.

**Command:**

```powershell
Test-NetConnection -ComputerName 3.91.76.67 -Port 22
```

**Expected Result:**

TcpTestSucceeded: True

**Actual Result:**

```text
RemotePort      : 22
InterfaceAlias  : Wi-Fi
TcpTestSucceeded: True
```

**Status:** PASS

**Evidence:**

ssh-after-restart.png

**Conclusion:**

Authorized SSH TCP connectivity
remained available after the controlled
EC2 stop/start operation.

The new public IPv4 address was
successfully used for connectivity testing.

This confirms that authorized SSH
port reachability was retained after
the instance restart procedure.

This test does not verify SSH
authentication or application recovery.

Detailed stop/start results are
documented in:

docs/deployment/public-ip-procedure.md

## 6. Results Summary

| Test ID | Description | Port | Expected | Actual | Status |
|---|---|---|---|---|---|
| NET-01 | Public HTTP | 80 | Allowed | Pending | Not Run |
| NET-02 | Unauthorized SSH | 22 | Blocked | Blocked | PASS |
| NET-03 | External PostgreSQL | 5432 | Blocked | Blocked | Preliminary Pass |
| NET-04 | Authorized SSH | 22 | Allowed | Allowed | PASS |
| NET-05 | Authorized SSH After Stop/Start | 22 | Allowed | Allowed | PASS |

### Execution Summary

| Metric | Count |
|---|---|
| Total Test Cases | 5 |
| Executed Tests | 4 |
| Passed Tests | 3 |
| Preliminary Passes | 1 |
| Failed Tests | 0 |
| Not Executed | 1 |

The execution summary includes NET-05
as an additional supporting test
for the controlled EC2 stop/start
procedure.

All executed tests were performed
on December 11, 2026.

No new runtime connectivity tests
were executed as part of the
December 14 HTTP rule update.

The final application-level network
validation remains incomplete.

## 7. Validation Controls

| Validation Control | Status |
|---|---|
| EC2 instance running during initial tests | Verified |
| EC2 status checks passed during initial tests | Verified |
| Initial security group rules reviewed | Verified |
| Authorized source public IP checked | Verified |
| Unauthorized source public IP checked | Verified |
| Authorized SSH TCP connectivity | Verified |
| Unauthorized SSH TCP connectivity blocked | Verified |
| Security group rules unchanged during initial tests | Verified |
| Authorized SSH after controlled stop/start | Verified |
| Updated public HTTP rule | Verified on 2026-12-14 |
| Restricted SSH rule retained | Verified on 2026-12-14 |
| No PostgreSQL inbound rule | Verified on 2026-12-14 |
| Current EC2 public IPv4 | Pending Reverification |
| PostgreSQL running internally | Pending |
| PostgreSQL port not published by Docker | Pending |
| Flask application running | Pending |
| Public HTTP TCP connectivity | Pending |
| HTTP application response | Pending |
| Health endpoint response | Pending |

A failed TCP connection alone does not
prove that the security group caused
the failure.

The authorized and unauthorized SSH
tests provide comparative evidence
consistent with the configured
source-based access restrictions.

The PostgreSQL test remains preliminary
until the database is running internally
and its Docker port configuration
has been verified.

The updated public HTTP rule confirms
the intended network access policy
but does not demonstrate actual
application availability.

## 8. Security Group Verification

The security group configuration was
initially verified on December 11, 2026.

The HTTP inbound rule was subsequently
updated and verified on December 14, 2026.

### Initial Inbound Rules - 2026-12-11

| Type | Protocol | Port | Source |
|---|---|---|---|
| HTTP | TCP | 80 | Authorized IPv4 /32 |
| SSH | TCP | 22 | Authorized IPv4 /32 |

These rules were active during the
preliminary network connectivity tests.

### Updated Inbound Rules - 2026-12-14

| Type | Protocol | Port | Source |
|---|---|---|---|
| HTTP | TCP | 80 | 0.0.0.0/0 |
| SSH | TCP | 22 | Authorized administrator IPv4 /32 |

The HTTP source was updated to
allow connections from all IPv4
addresses.

The SSH source restriction was retained.

The active security group contains
exactly two inbound rules.

No inbound rule permits external
PostgreSQL access on port 5432.

The updated inbound rules were
successfully saved and verified
in the AWS Management Console.

The updated configuration aligns
with the team integration contract.

### Outbound Rules

| Type | Protocol | Port | Destination |
|---|---|---|---|
| All traffic | All | All | 0.0.0.0/0 |

The outbound configuration was
verified on December 11, 2026.

No outbound rule changes were made
as part of the December 14 update.

### Security Group Change Summary

| Date | Change | Verification |
|---|---|---|
| 2026-12-11 | Initial restricted HTTP and SSH rules | Verified |
| 2026-12-14 | HTTP source changed to 0.0.0.0/0 | Verified |
| 2026-12-14 | SSH source restriction retained | Verified |
| 2026-12-14 | No PostgreSQL inbound rule | Verified |

The previous HTTP source discrepancy
with the integration contract has
been resolved.

Final runtime testing remains pending.

## 9. Evidence Collection

| Evidence File | Description | Status |
|---|---|---|
| ssh-authorized-allowed.png | Authorized SSH TCP connection | Captured |
| ssh-unauthorized-blocked.png | Unauthorized SSH TCP connection failure | Captured |
| postgresql-external-blocked.png | Preliminary PostgreSQL connectivity test | Captured |
| ssh-after-restart.png | Authorized SSH after EC2 stop/start | Captured |
| security-group-inbound.png | Initial restricted inbound rules | Captured |
| security-group-inbound-updated.png | Updated public HTTP and restricted SSH rules | Captured |
| security-group-outbound.png | Outbound IPv4 configuration | Captured |
| http-public-allowed.png | Public HTTP connectivity | Pending |
| http-application-response.png | Actual application HTTP response | Pending |
| http-health-response.png | Application health endpoint response | Pending |
| postgresql-external-blocked-final.png | External PostgreSQL test after deployment | Pending |
| docker-network-isolation.png | Internal database networking and port isolation | Pending |

The updated inbound configuration
screenshot was captured on
December 14, 2026.

The preliminary PostgreSQL screenshot
is included in the existing Bundle 2
evidence PDF.

The new security group screenshot
must be added to the updated
Bundle 2 evidence PDF.

Evidence filenames, file extensions,
and storage locations must be confirmed
before final submission.

For each test, record:

- Test ID.
- Execution date and time, if available.
- Source authorization status.
- Destination public IPv4 and port.
- Executed command.
- Expected result.
- Actual result.
- Test status.
- Screenshot reference.

Account identifiers, personal IP addresses,
and personal information should be
redacted before publishing evidence.

No credentials, passwords, private keys,
or session tokens should be included
in the evidence.

## 10. Pending Post-Deployment Tests

After the application and database
containers are deployed:

1. Confirm the current EC2 instance
   state and status checks.

2. Record the current EC2 public IPv4.

3. Confirm that Docker Compose
   application services are running.

4. Confirm PostgreSQL is available
   through the internal Docker network.

5. Confirm PostgreSQL port 5432
   is not published to the EC2 host.

6. Verify the current authorized
   administrator public IPv4.

7. Execute NET-01 for public HTTP
   access from an external network.

8. Verify HTTP access from a network
   that is not authorized for SSH.

9. Verify the application HTTP response
   and browser accessibility.

10. Verify the application health
    endpoint.

11. Repeat NET-02 from an unauthorized
    external network.

12. Repeat NET-03 while PostgreSQL
    is running.

13. Repeat NET-04 from the authorized
    administrator network.

14. Capture the remaining screenshots.

15. Update the test results and
    project test sheet.

16. Complete the required T1 and T6
    evidence.

17. Update the final Bundle 2
    documentation and evidence PDF.

The final network tests must be
performed against the deployed
application environment.

## 11. Integration References

- docs/integration/contracts.md
- docs/integration/integration-review.md
- docs/deployment/security-groups.md
- docs/deployment/networking.md
- docs/deployment/ec2-configuration.md
- docs/deployment/public-ip-procedure.md
- compose.yaml
- scripts/integration_check.sh

The updated network access policy
matches the integration contract:

- HTTP: TCP 80 from 0.0.0.0/0.
- SSH: TCP 22 from an authorized
  administrator IPv4 /32.
- PostgreSQL: No external inbound rule.
- Outbound: All IPv4 traffic permitted.

The previous HTTP source discrepancy
was resolved on December 14, 2026.

## 12. Project Test Sheet

Relevant network test results and
screenshots will be included in the
T1 and T6 evidence required by Task 2.9.

### T1 - Application Accessibility Evidence

The planned evidence includes:

- Successful public HTTP connectivity.
- Successful application HTTP response.
- Browser access to the BioLab Portal.
- Relevant application health evidence.

**Status:** Pending Application Deployment

### T6 - Network Security Evidence

The planned evidence includes:

- Allowed public HTTP access.
- Blocked unauthorized SSH connectivity.
- Blocked external PostgreSQL connectivity.
- Supporting authorized SSH connectivity.
- Verified security group configuration.
- Verified database port isolation.

**Status:** Partially Complete

The existing preliminary network
test results provide supporting
evidence for T6.

Final test sheet entries will be
completed according to the project
test definitions after the remaining
runtime tests are executed.

## 13. Current Status

Network connectivity testing has
been partially completed.

Authorized SSH TCP connectivity
was successfully verified.

Unauthorized SSH TCP connectivity
failed as expected.

External PostgreSQL connectivity
failed as expected in a preliminary
test.

Authorized SSH TCP connectivity
was also successfully verified
after the controlled EC2 stop/start
operation.

On December 14, 2026, the HTTP
inbound rule was updated to allow
public IPv4 access from 0.0.0.0/0.

SSH access remains restricted to
an authorized administrator IPv4 /32.

No inbound PostgreSQL rule is configured.

The updated inbound rules were
successfully saved and verified
in the AWS Management Console.

The security group configuration
now aligns with the integration
contract.

The team GitHub repository is
available and was successfully
cloned to the local development
computer.

The repository has not yet been
deployed to the EC2 instance.

Application deployment remains
dependent on the completion of
the required Bundle 3 storage
configuration.

Final HTTP connectivity validation,
application health verification,
and PostgreSQL isolation testing
remain pending.

Task 2.5 remains partially complete
until the remaining runtime tests
are executed and documented.

Task 2.9 remains partially complete
until the final T1 and T6 evidence
is available.
