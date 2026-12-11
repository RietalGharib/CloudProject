# Network Connectivity Tests

**Project:** BioLab Portal  
**Course:** CSE363  
**Task:** 2.5 - Network Testing  
**Status:** Partially Executed - Application Validation Pending

## 1. Objective

Verify that the BioLab Portal is accessible
over HTTP while unauthorized SSH and external
database connections are blocked.

Additionally, verify that authorized SSH
connectivity is permitted by the configured
security group.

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
| Public IPv4 | 100.31.152.158 |
| Testing Tool | Windows PowerShell |
| Test Date | 2026-12-11 |
| Environment | AWS Academy Learner Lab |

The public IPv4 address represents the
instance address at the time of testing
and may change after stop/start.

## 3. Prerequisites

| Prerequisite | Status |
|---|---|
| EC2 instance is running | Verified |
| EC2 status checks | 3/3 Passed |
| Security group rules configured | Verified |
| Docker Engine installed | Verified |
| Docker service active | Verified |
| Docker Compose installed | Verified |
| Docker Compose application services running | Pending |
| Public IPv4 recorded | Completed |
| Authorized SSH test source available | Verified |
| Unauthorized SSH test source available | Verified |

The EC2 instance and security group
are ready for network testing.

Application deployment remains pending.

## 4. Test Source Verification

The public IPv4 address of each test
source was checked using:

```powershell
Invoke-RestMethod -Uri "https://checkip.amazonaws.com"
```

Two external network sources were used:

| Source | Network | Authorization |
|---|---|---|
| Source A | Original Wi-Fi | Authorized |
| Source B | Mobile Data Hotspot | Unauthorized |

Source A matched the /32 IPv4 address
configured in the security group.

Source B used a different public IPv4
address that was not authorized.

Personal public IP addresses are omitted
from this document for privacy.

No security group rules were modified
during the tests.

## 5. Test Cases

### NET-01: Allowed HTTP Access

**Source:** Authorized external client
connected to the original Wi-Fi network.

**Command:**

```powershell
Test-NetConnection -ComputerName PUBLIC_IP -Port 80
```

**Expected Result:**

TcpTestSucceeded: True

**Additional HTTP verification:**

```powershell
curl.exe -i http://PUBLIC_IP/
```

Expected: A valid application HTTP response,
such as a successful response or an expected
redirect to the login page.

**Actual Result:** Pending

**Status:** Not Run

**Evidence:** Pending

**Reason:**

The Flask application has not yet been
deployed using Docker Compose.

This test will be executed after the
application becomes available.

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

**Reported Actual Result:**

TcpTestSucceeded: False

**Status:** Preliminary Pass

**Evidence:**

postgresql-external-blocked.png

**Conclusion:**

External TCP connectivity to
PostgreSQL port 5432 failed.

The configured security group does
not contain an inbound rule for
port 5432.

However, PostgreSQL has not yet
been deployed.

Therefore, this result alone does
not demonstrate database isolation
while PostgreSQL is running.

The test must be repeated after
application and database deployment.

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

## 6. Results Summary

| Test ID | Description | Port | Expected | Actual | Status |
|---|---|---|---|---|---|
| NET-01 | Authorized HTTP | 80 | Allowed | Pending | Not Run |
| NET-02 | Unauthorized SSH | 22 | Blocked | Blocked | PASS |
| NET-03 | External PostgreSQL | 5432 | Blocked | Blocked | Preliminary Pass |
| NET-04 | Authorized SSH | 22 | Allowed | Allowed | PASS |

### Execution Summary

| Metric | Count |
|---|---|
| Total Test Cases | 4 |
| Executed Tests | 3 |
| Passed Tests | 2 |
| Preliminary Passes | 1 |
| Failed Tests | 0 |
| Not Executed | 1 |

## 7. Validation Controls

| Validation Control | Status |
|---|---|
| EC2 instance running | Verified |
| EC2 status checks passed | Verified |
| Actual security group rules reviewed | Verified |
| Authorized source public IP checked | Verified |
| Unauthorized source public IP checked | Verified |
| Authorized SSH TCP connectivity | Verified |
| Unauthorized SSH TCP connectivity blocked | Verified |
| Security group rules unchanged during tests | Verified |
| PostgreSQL running internally | Pending |
| PostgreSQL port not published by Docker | Pending |
| Flask application running | Pending |
| HTTP application response | Pending |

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

## 8. Security Group Verification

The following rules were verified
in the AWS Management Console.

### Inbound Rules

| Type | Protocol | Port | Source |
|---|---|---|---|
| HTTP | TCP | 80 | Authorized IPv4 /32 |
| SSH | TCP | 22 | Authorized IPv4 /32 |

No inbound rule permits external
PostgreSQL access on port 5432.

### Outbound Rules

| Type | Protocol | Port | Destination |
|---|---|---|---|
| All traffic | All | All | 0.0.0.0/0 |

No security group configuration
changes were required during testing.

## 9. Evidence Collection

| Evidence File | Description | Status |
|---|---|---|
| ssh-authorized-allowed.png | Authorized SSH TCP connection | Captured |
| ssh-unauthorized-blocked.png | Unauthorized SSH TCP connection failure | Captured |
| postgresql-external-blocked.png | Preliminary PostgreSQL connectivity test | Pending evidence confirmation |
| http-authorized-allowed.png | Authorized HTTP connectivity | Pending |
| http-application-response.png | Actual application HTTP response | Pending |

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

## 10. Pending Post-Deployment Tests

After the application and database
containers are deployed:

1. Confirm Docker Compose services
   are running.

2. Confirm PostgreSQL is available
   through the internal Docker network.

3. Confirm PostgreSQL port 5432
   is not published to the EC2 host.

4. Verify the current EC2 public IPv4.

5. Verify the authorized source IPv4.

6. Execute NET-01 for HTTP access.

7. Repeat NET-03 while PostgreSQL
   is running.

8. Capture the remaining screenshots.

9. Update the test results and
   project test sheet.

## 11. Integration References

- docs/integration/contracts.md
- docs/deployment/security-groups.md
- docs/deployment/networking.md
- docs/deployment/ec2-configuration.md
- docs/deployment/public-ip-procedure.md
- compose.yaml
- scripts/integration_check.sh

## 12. Project Test Sheet

Relevant network test results and
screenshots will be included in the
T1 and T6 evidence required by Task 2.9.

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
was successfully blocked.

External PostgreSQL connectivity
failed as expected in a preliminary
test.

The implemented security group rules
remain unchanged.

Final HTTP connectivity validation
and PostgreSQL isolation testing
are pending application deployment.

Application deployment depends on
the final team repository and EBS
data volume configuration.

Task 2.5 remains partially complete
until the remaining runtime tests
are executed and documented.