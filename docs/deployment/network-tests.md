# Network Connectivity Tests

**Project:** BioLab Portal  
**Course:** CSE363  
**Task:** 2.5 — Network Testing  
**Owner:** Bundle 2 — Compute & Networking  
**Status:** Final network verification completed  
**Last Updated:** 2026-12-17  
**Final Execution Date:** 2026-12-16

## 1. Objective

Verify that the deployed BioLab Portal is publicly accessible over HTTP while unauthorized SSH and external PostgreSQL connections are blocked.

Additionally, verify that authorized SSH connectivity is permitted by the configured security group.

The tests provide practical evidence of network isolation and application reachability after deployment.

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
| Instance Type | t3.small |
| Operating System | Amazon Linux 2023 |
| Initial Test Public IPv4 | 100.31.152.158 |
| Public IPv4 After Controlled Stop/Start | 3.91.76.67 |
| Final Test Public IPv4 | 50.19.46.28 |
| Private IPv4 | 10.0.1.59 |
| Testing Tools | Windows PowerShell, curl.exe, Web Browser |
| Preliminary Test Date | 2026-12-11 |
| HTTP Rule Update Date | 2026-12-14 |
| Final Test Date | 2026-12-16 |
| Environment | AWS Academy Learner Lab |

All recorded public IPv4 addresses are historical addresses associated with their respective test sessions.

The instance uses an automatically assigned public IPv4 address rather than an Elastic IP. The address must be confirmed before future testing.

## 3. Prerequisites

| Prerequisite | Status |
|---|---|
| EC2 instance running during final tests | Verified |
| EC2 status checks | 3/3 Passed |
| Custom VPC and subnets | Verified |
| Public route through Internet Gateway | Verified |
| Private route table without internet default route | Verified |
| Public HTTP inbound rule | Verified |
| Restricted SSH inbound rule | Verified |
| No PostgreSQL inbound rule | Verified |
| Docker Engine and Compose installed | Verified |
| Application deployment | Verified |
| Application-to-database connectivity | Verified through /health |
| PostgreSQL host port isolation | Verified in team integration check |
| EBS data volume mounted | Verified in team integration check |
| Authorized and unauthorized test sources | Verified |

The final EC2 configuration and security group screenshots are stored under `evidence/T1/`.

The container, database port mapping, and EBS mount checks are supported by the team integration run:

`evidence/integration/check-20261216-1808.txt`

## 4. Test Source Verification

The public IPv4 address of each external network was checked using:

```powershell
Invoke-RestMethod https://checkip.amazonaws.com
```

Two external network sources were used.

| Source | Network | SSH Authorization | HTTP Policy |
|---|---|---|---|
| Source A | Original Wi-Fi | Authorized | Allowed |
| Source B | Mobile Data Hotspot | Unauthorized | Allowed |

Source A matched the authorized IPv4 /32 configured in the SSH inbound rule.

Source B used a different public IPv4 address that was not authorized for SSH.

Personal public IP addresses are omitted for privacy.

No security group rules were modified during the final connectivity tests.

## 5. Historical Verification

### 5.1 Preliminary Tests — 2026-12-11

| Test | Actual Result | Status |
|---|---|---|
| Authorized SSH | TCP connection succeeded | PASS |
| Unauthorized SSH | TCP connection failed | PASS |
| External PostgreSQL | TCP connection failed before database deployment | Preliminary Pass |
| Authorized SSH after EC2 stop/start | TCP connection succeeded | PASS |

The preliminary PostgreSQL result was not considered sufficient to demonstrate isolation while the database was running.

A controlled EC2 stop/start changed the public IPv4 address from `100.31.152.158` to `3.91.76.67`.

The instance identity and private IPv4 remained unchanged.

### 5.2 Security Group Update — 2026-12-14

The HTTP inbound source was changed from an authorized IPv4 /32 to `0.0.0.0/0` to align with the team integration contract.

The SSH source restriction remained unchanged.

No PostgreSQL inbound rule was added.

No new runtime connectivity tests were performed as part of this configuration update.

## 6. Final Test Cases — 2026-12-16

### NET-01: Allowed Public HTTP Access

**Source:** External Wi-Fi and unauthorized SSH source (Mobile Data Hotspot).

**Destination:** 50.19.46.28, TCP port 80.

**Commands:**

```powershell
Test-NetConnection -ComputerName 50.19.46.28 -Port 80
```

```powershell
curl.exe -s -o NUL -w "HTTP Status: %{http_code}\n" http://50.19.46.28/login
```

```powershell
curl.exe -sS -w "\nHTTP Status: %{http_code}\n" http://50.19.46.28/health
```

**Expected Result:**

- Public HTTP TCP connectivity succeeds.
- The application login page is accessible.
- The login endpoint returns HTTP 200.
- The health endpoint returns HTTP 200 with healthy application and database status.

**Actual Result:**

```text
RemotePort       : 80
TcpTestSucceeded : True
```

Login endpoint:

```text
HTTP Status: 200
```

Health endpoint:

```json
{"database":"ok","status":"ok"}
```

```text
HTTP Status: 200
```

Browser access to the application succeeded.

**Status:** PASS

**Evidence:**

- `evidence/T6/T6-04-http-public-source-allowed.png`
- `evidence/T1/T1-08-ec2-public-web-access.png`
- `evidence/T1/T1-09-login-http-200.png`
- `evidence/T1/T1-10-ec2-health-check.png`

**Conclusion:**

The application was reachable from outside AWS. TCP port 80 was also reachable from a network that was not authorized for SSH.

The HTTP endpoint checks and the hotspot TCP connectivity check provide complementary evidence.

Only synthetic data and dedicated demo accounts were used for application testing over HTTP.

### NET-02: Blocked Unauthorized SSH

**Source:** Mobile Data Hotspot with an unauthorized public IPv4 address.

**Destination:** 50.19.46.28, TCP port 22.

**Command:**

```powershell
Test-NetConnection -ComputerName 50.19.46.28 -Port 22
```

**Expected Result:**

```text
TcpTestSucceeded : False
```

**Actual Result:**

```text
WARNING: TCP connect failed
RemotePort       : 22
PingSucceeded    : False
TcpTestSucceeded : False
```

**Status:** PASS

**Evidence:**

`evidence/T6/T6-03-ssh-unauthorized-source-blocked.png`

**Conclusion:**

The TCP connection failed from the unauthorized network.

The successful HTTP connection from the same network and the successful SSH connection from the authorized network provide comparative evidence consistent with the configured source restrictions.

A failed TCP connection alone does not conclusively identify the security group as the cause.

### NET-03: Blocked External PostgreSQL Access

**Source:** Original Wi-Fi network.

**Destination:** 50.19.46.28, TCP port 5432.

**Command:**

```powershell
Test-NetConnection -ComputerName 50.19.46.28 -Port 5432
```

**Expected Result:**

```text
TcpTestSucceeded : False
```

**Actual Result:**

```text
WARNING: TCP connect failed
RemotePort       : 5432
PingSucceeded    : False
TcpTestSucceeded : False
```

**Status:** PASS

**Evidence:**

- `evidence/T6/T6-01-postgresql-external-blocked.png`
- `evidence/T1/T1-10-ec2-health-check.png`
- `evidence/integration/check-20261216-1808.txt`

**Conclusion:**

External PostgreSQL connectivity failed after application and database deployment.

The successful health endpoint response confirmed application-to-database connectivity.

The team integration check separately confirmed that PostgreSQL was running internally, no database host port was published, and no inbound security group rule permitted port 5432.

Together, these results support database isolation from external clients.

### NET-04: Allowed Authorized SSH

**Source:** Original Wi-Fi network with an authorized public IPv4 address.

**Destination:** 50.19.46.28, TCP port 22.

**Command:**

```powershell
Test-NetConnection -ComputerName 50.19.46.28 -Port 22
```

**Expected Result:**

```text
TcpTestSucceeded : True
```

**Actual Result:**

```text
RemotePort       : 22
InterfaceAlias   : Wi-Fi
TcpTestSucceeded : True
```

**Status:** PASS

**Evidence:**

`evidence/T6/T6-02-ssh-authorized-source-allowed.png`

**Conclusion:**

SSH TCP connectivity was permitted from the authorized network.

This test confirms port reachability, not successful SSH authentication or login.

It also provides a positive control for NET-02.

### NET-05: Authorized SSH After EC2 Stop/Start

**Execution Date:** 2026-12-11.

**Source:** Original authorized Wi-Fi network.

The EC2 instance was stopped and restarted during the preliminary verification.

The public IPv4 address changed from `100.31.152.158` to `3.91.76.67`.

**Command:**

```powershell
Test-NetConnection -ComputerName 3.91.76.67 -Port 22
```

**Expected Result:**

```text
TcpTestSucceeded : True
```

**Actual Result:**

```text
RemotePort       : 22
InterfaceAlias   : Wi-Fi
TcpTestSucceeded : True
```

**Status:** PASS — Historical supporting test.

**Historical Evidence:** `ssh-after-restart.png` (previous Bundle 2 evidence collection).

**Reference:** `docs/deployment/public-ip-procedure.md`

**Conclusion:**

Authorized SSH TCP connectivity remained available after the controlled stop/start operation using the newly assigned public IPv4 address.

This test does not independently verify SSH authentication or application recovery.

## 7. Results Summary

| Test ID | Description | Port | Expected | Actual | Status | Date |
|---|---|---|---|---|---|---|
| NET-01 | Public HTTP | 80 | Allowed | Allowed | PASS | 2026-12-16 |
| NET-02 | Unauthorized SSH | 22 | Blocked | Blocked | PASS | 2026-12-16 |
| NET-03 | External PostgreSQL | 5432 | Blocked | Blocked | PASS | 2026-12-16 |
| NET-04 | Authorized SSH | 22 | Allowed | Allowed | PASS | 2026-12-16 |
| NET-05 | Authorized SSH after stop/start | 22 | Allowed | Allowed | PASS | 2026-12-11 |

### Execution Summary

| Metric | Count |
|---|---|
| Final runtime network test cases | 4 |
| Final runtime tests passed | 4 |
| Final runtime tests failed | 0 |
| Historical supporting tests | 1 |
| Historical supporting tests passed | 1 |

The required one allowed and two blocked network paths were successfully verified.

Authorized SSH was additionally tested as a positive control.

## 8. Security Group Verification

### Initial Inbound Rules — 2026-12-11

| Type | Protocol | Port | Source |
|---|---|---|---|
| HTTP | TCP | 80 | Authorized IPv4 /32 |
| SSH | TCP | 22 | Authorized IPv4 /32 |

### Final Inbound Rules

Updated on 2026-12-14 and reviewed on 2026-12-16.

| Type | Protocol | Port | Source |
|---|---|---|---|
| HTTP | TCP | 80 | 0.0.0.0/0 |
| SSH | TCP | 22 | Authorized administrator IPv4 /32 |

No inbound rule permits external PostgreSQL access on port 5432.

### Outbound Rules

| Type | Protocol | Port | Destination |
|---|---|---|---|
| All traffic | All | All | 0.0.0.0/0 |

The final configuration aligns with the team integration contract.

**Evidence:**

- `evidence/T1/T1-03-security-group-inbound.png`
- `evidence/T1/T1-04-security-group-outbound.png`

## 9. Final Evidence Collection

| Evidence File | Description |
|---|---|
| `evidence/T1/T1-01-ec2-running-status.png` | EC2 running and status checks |
| `evidence/T1/T1-02-ec2-instance-configuration.png` | Instance configuration |
| `evidence/T1/T1-03-security-group-inbound.png` | Inbound rules |
| `evidence/T1/T1-04-security-group-outbound.png` | Outbound rules |
| `evidence/T1/T1-05-vpc-resource-map.png` | VPC resource map |
| `evidence/T1/T1-06-public-route-table.png` | Public routing |
| `evidence/T1/T1-07-private-route-table.png` | Private routing |
| `evidence/T1/T1-08-ec2-public-web-access.png` | Browser accessibility |
| `evidence/T1/T1-09-login-http-200.png` | Login HTTP response |
| `evidence/T1/T1-10-ec2-health-check.png` | Application and database health |
| `evidence/T6/T6-01-postgresql-external-blocked.png` | External database connection blocked |
| `evidence/T6/T6-02-ssh-authorized-source-allowed.png` | Authorized SSH connection allowed |
| `evidence/T6/T6-03-ssh-unauthorized-source-blocked.png` | Unauthorized SSH connection blocked |
| `evidence/T6/T6-04-http-public-source-allowed.png` | Public HTTP TCP connectivity |
| `evidence/integration/check-20261216-1808.txt` | Team integration verification |

Personal public IP addresses and AWS account identifiers are redacted from the prepared screenshots.

No credentials, passwords, private keys, or session tokens should be committed.

## 10. Validation Controls and Limitations

- The authorized and unauthorized source addresses were checked before the corresponding SSH tests.
- No security group rules were modified during final connectivity testing.
- TCP connectivity tests verify port reachability, not successful protocol authentication.
- Failed TCP connectivity alone does not establish the exact cause of a connection failure.
- Application health and team integration evidence support the database isolation result.
- Public IPv4 addresses may change after EC2 stop/start.
- HTTP traffic is not encrypted. Only dedicated demo accounts and synthetic data were used.
- The final tests represent the observed deployment state on 2026-12-16.

## 11. Integration References

- `docs/integration/contracts.md`
- `docs/integration/integration-review.md`
- `docs/deployment/security-groups.md`
- `docs/deployment/networking.md`
- `docs/deployment/ec2-configuration.md`
- `docs/deployment/public-ip-procedure.md`
- `docs/storage/iam-permission-matrix.md`
- `docs/testing/test-sheet.md`
- `compose.yaml`
- `scripts/integration_check.sh`

## 12. Project Test Sheet Mapping

### T1 — Application Accessibility

The following requirements were verified:

- Public HTTP access.
- Login endpoint returning HTTP 200.
- Health endpoint returning HTTP 200.
- Successful student and technician authentication.
- Role-restricted page access.
- Logout and unauthenticated access protection.

Evidence is stored under `evidence/T1/`.

**Execution Status:** PASS — Final evidence commit required.

### T6 — Network Isolation and IAM

The Bundle 2 network verification requirements were successfully executed:

- Allowed public HTTP access.
- Blocked unauthorized SSH connectivity.
- Blocked external PostgreSQL connectivity.
- Supporting authorized SSH connectivity.
- Security group configuration verification.
- Database port isolation supported by team integration evidence.

Evidence is stored under `evidence/T6/`, with supporting references under `evidence/T1/` and `evidence/integration/`.

**Bundle 2 Network Execution Status:** PASS — Final evidence commit required.

IAM allowed and denied operation checks belong to Bundle 3 and are documented separately.

The overall T6 result requires both network and IAM evidence. Network verification alone does not establish full T6 completion.

## 13. Current Status

The final network connectivity tests were successfully executed on December 16, 2026, against the deployed BioLab Portal application.

Public HTTP access and application health were verified.

Authorized SSH connectivity succeeded, unauthorized SSH connectivity failed, and external PostgreSQL connectivity failed as expected.

Task 2.5 runtime verification is complete.

The Bundle 2 execution requirements for T1 and the networking portion of T6 have been satisfied.

Formal test-sheet completion remains subject to committing the final evidence and reviewing the shared IAM requirements for T6.