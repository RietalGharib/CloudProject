
# EC2 Public IP Management Procedure

**Project:** BioLab Portal  
**Course:** CSE363  
**Task:** 2.6 - Public IP After Restart  
**Status:** Infrastructure and Application Recovery Verified - Final Evidence Commit Pending  
**Initial Test Date:** 2026-12-11  
**Post-Deployment Stop/Start Date:** 2026-12-16  
**Final Runtime Verification Date:** 2026-12-16  
**Last Updated:** 2026-12-17

## 1. Objective

Document the EC2 public IPv4 behavior after reboot and stop/start operations, verify infrastructure persistence, and maintain access to the application.

Verify that authorized administrative connectivity remains available after public IPv4 reassignment.

Verify that public HTTP access, application availability, and database connectivity are restored following a controlled post-deployment stop/start operation.

Preserve historical public IPv4 observations and provide a repeatable procedure for future demonstration sessions.

## 2. Instance Details

| Parameter | Value |
|---|---|
| Instance Name | biolab-ec2 |
| Instance ID | i-08b83b1807e7954af |
| Region | us-east-1 |
| Availability Zone | us-east-1a |
| Public Subnet | biolab-public-a |
| Private IPv4 | 10.0.1.59 |
| Public IPv4 Assignment | Automatic |
| Last Recorded Public IPv4 | 50.19.46.28 |
| Public IPv4 Observation Date | 2026-12-16 |
| Elastic IP | None |
| Security Group | biolab-web-sg |
| Application Port | 80 |
| HTTP Source | 0.0.0.0/0 |
| SSH Port | 22 |
| SSH Source | Authorized administrator IPv4 /32 |
| SSH Username | ec2-user |
| Administration Method | AWS SSM Session Manager |

The recorded public IPv4 address represents the final Bundle 2 verification session on December 16, 2026.

The recorded address is a historical observation and must not be assumed to remain valid after the instance is stopped and restarted.

The current instance state and public IPv4 must be verified before connecting or performing new tests.

The HTTP inbound rule was updated on December 14, 2026 and reverified on December 16, 2026.

## 3. Public IP Behavior

An automatically assigned public IPv4 address normally remains unchanged during an EC2 reboot.

Stopping and starting the instance releases the automatically assigned public IPv4 address and typically assigns a new one.

Public IPv4 address changes were observed:

- After the AWS Academy Learner Lab session expired and was restarted on December 11, 2026.
- After a controlled EC2 stop/start operation on December 11, 2026.
- After a post-deployment EC2 stop/start operation performed by Bundle 4 on December 16, 2026.

The private IPv4 address remained unchanged during the documented controlled stop/start operations.

A separate EC2 reboot test was not performed.

The controlled stop/start operations provide measured evidence of dynamic public IPv4 reassignment.

Additional public IPv4 addresses were recorded during application deployment and final runtime verification.

Not every address transition was independently monitored as a controlled stop/start operation.

## 4. Verification Procedure

The following procedure should be used for future approved stop/start operations.

### Before Restart

1. Coordinate the operation with the team.
2. Open the AWS EC2 Console.
3. Select the biolab-ec2 instance.
4. Confirm the instance is running.
5. Record the current public IPv4 address.
6. Record the private IPv4 address.
7. Record the instance ID.
8. Record the date and time.
9. Capture the instance details.
10. Verify the authorized SSH source IPv4.
11. Verify authorized SSH TCP connectivity.
12. Verify public HTTP access if the application is deployed.
13. Verify application and database health if deployed.
14. Confirm that the required EBS data volume is mounted.
15. Confirm that the application uses the intended PostgreSQL data directory.
16. Coordinate any database persistence verification with the responsible team members.

### Restart Operation

1. Ensure no critical operations are running.
2. Select Instance state.
3. Select Stop instance.
4. Wait until the instance is Stopped.
5. Select Start instance.
6. Wait until the instance is Running.
7. Verify that the instance status checks pass.

The instance must not be terminated during this procedure.

### After Restart

1. Refresh the EC2 instance details.
2. Record the current public IPv4 address.
3. Compare the old and new addresses.
4. Verify the private IPv4 address.
5. Confirm that the instance ID is unchanged.
6. Reconnect using SSM Session Manager.
7. Verify Docker service availability.
8. Verify Docker Compose and Buildx availability.
9. Confirm that the required EBS data volume is mounted before starting or modifying database containers.
10. Verify the PostgreSQL data directory.
11. Verify application and database container status.
12. Verify the authorized administrator source IPv4.
13. Verify authorized SSH TCP connectivity.
14. Verify public HTTP access.
15. Verify application and database health.
16. Verify application container recovery.
17. Verify database persistence using an approved test.
18. Notify the team if the public address changes.
19. Capture and retain verification evidence.

The deployed application uses the following EBS mount point:

`/mnt/biolab-data`

The PostgreSQL data directory is:

`/mnt/biolab-data/pgdata`

The data volume must be mounted correctly before any manual deployment or database recovery operation.

Follow the team deployment runbook if any required mount, container, or health check fails.

Do not create a replacement database or modify existing data as part of routine public IP verification.

## 5. Connectivity Verification

Replace PUBLIC_IP with the current EC2 public IPv4 address.

The following commands are intended for future verification sessions.

### Public HTTP Connectivity

```powershell
Test-NetConnection -ComputerName PUBLIC_IP -Port 80
```

Expected result after application deployment:

```text
TcpTestSucceeded : True
```

HTTP access is permitted from all IPv4 addresses under the active security group configuration.

The HTTP test does not require an authorized SSH source IP address.

### Application Response

Open the following URL in a web browser:

```text
http://PUBLIC_IP/
```

Expected result:

- The application is reachable.
- An unauthenticated user is redirected to the login page.

The login endpoint can also be verified using:

```powershell
curl.exe -s -o NUL -w "HTTP Status: %{http_code}\n" http://PUBLIC_IP/login
```

Expected result:

```text
HTTP Status: 200
```

### Application Health

```powershell
curl.exe -sS -w "\nHTTP Status: %{http_code}\n" http://PUBLIC_IP/health
```

Expected result:

```text
{"database":"ok","status":"ok"}
HTTP Status: 200
```

These curl commands avoid printing response headers that may contain session cookies.

Do not publish authentication tokens, session cookies, or sensitive application response data.

### Authorized SSH Connectivity

```powershell
Test-NetConnection -ComputerName PUBLIC_IP -Port 22
```

Expected result from the authorized administrator network:

```text
TcpTestSucceeded : True
```

SSH connectivity tests must be performed from an authorized public IPv4 address when verifying allowed SSH access.

The authorized client public IPv4 address can be checked using:

```powershell
Invoke-RestMethod -Uri "https://checkip.amazonaws.com"
```

The client public IPv4 must match the authorized /32 source configured in the security group.

Personal public source IP addresses must not be published in project evidence.

The TCP connectivity test does not verify SSH authentication or login.

### External PostgreSQL Connectivity

```powershell
Test-NetConnection -ComputerName PUBLIC_IP -Port 5432
```

Expected result from an external network:

```text
TcpTestSucceeded : False
```

PostgreSQL must remain inaccessible through the EC2 public IPv4 address.

The database port is not published to the EC2 host.

### Administrative Access

AWS Systems Manager Session Manager can be used to verify administrative access independently of the public IPv4 address.

SSM access does not replace the required SSH connectivity test.

### Updated Network Access Policy

| Traffic | Port | Source | Expected Policy |
|---|---|---|---|
| HTTP | TCP 80 | 0.0.0.0/0 | Public access allowed |
| SSH | TCP 22 | Authorized administrator IPv4 /32 | Restricted access |
| PostgreSQL | TCP 5432 | No inbound rule | External access blocked |

The updated inbound rules were verified in the AWS Management Console on December 14, 2026.

The configuration was reviewed again on December 16, 2026.

The public HTTP policy does not change the public IPv4 management procedure.

Public HTTP access remains dependent on the application being deployed and available.

Only synthetic data and dedicated demo accounts should be used over unencrypted HTTP.

## 6. Public IP Change Log

### Observation 1: Learner Lab Restart

| Parameter | Observed Value |
|---|---|
| Observation Date | 2026-12-11 |
| Operation | Learner Lab session expiration and restart |
| Previous Public IPv4 | 54.160.170.218 |
| New Public IPv4 | 100.31.152.158 |
| Public IP Changed | Yes |
| Instance ID Changed | No |
| Instance State After Restart | Running |
| AWS Status Checks | 3/3 Passed |
| SSM Reconnection | Successful |
| Previously Installed Git | Preserved |

The existing EC2 instance and previously installed Git package were preserved.

This observation was not a controlled EC2 stop/start test.

### Observation 2: Controlled EC2 Stop/Start

| Parameter | Observed Value |
|---|---|
| Test Date | 2026-12-11 |
| Responsible Bundle | Bundle 2 |
| Operation | Manual EC2 Stop/Start |
| Previous Public IPv4 | 100.31.152.158 |
| New Public IPv4 | 3.91.76.67 |
| Public IP Changed | Yes |
| Previous Private IPv4 | 10.0.1.59 |
| Current Private IPv4 | 10.0.1.59 |
| Private IP Changed | No |
| Instance ID Changed | No |
| Stopped State | Confirmed |
| Running State | Confirmed |
| AWS Status Checks | 3/3 Passed |
| SSM Reconnection | Successful |
| Docker Service | Active |
| Docker Compose | v2.40.3 |
| Docker Buildx | v0.29.1 |
| Authorized SSH Connectivity | Successful |
| Public IP Change Test | PASS |

The controlled stop/start operation successfully demonstrated that the automatically assigned public IPv4 address can change.

The private IPv4 address and installed Docker tooling were preserved.

All EC2 status checks passed after the instance was started.

The application had not yet been deployed during this test.

No additional controlled stop/start test was performed as part of the December 14 HTTP rule update.

### Observation 3: Post-Deployment EC2 Stop/Start

The following verification was performed by Bundle 4 through team coordination on December 16, 2026.

| Parameter | Observed Value |
|---|---|
| Test Date | 2026-12-16 |
| Responsible Bundle | Bundle 4 |
| Operation | Post-deployment EC2 Stop/Start |
| Previous Public IPv4 | 54.91.154.105 |
| New Public IPv4 | 100.27.185.42 |
| Public IP Changed | Yes |
| Private IPv4 | 10.0.1.59 |
| Private IP Changed | No |
| EBS Automatic Mount | Successful |
| Application Container Recovery | Successful |
| Database Container Recovery | Successful |
| Database Marker Persistence | Successful |
| External Health Endpoint | HTTP 200 |
| Post-Deployment Recovery Test | PASS |

The team deployment evidence confirms that the EBS volume was automatically mounted after the instance restarted.

The application and database containers recovered using the configured restart policy.

A database marker record was preserved across the EC2 stop/start operation.

The external application health endpoint returned HTTP 200 after recovery.

The detailed team evidence is available in:

`evidence/ec2-run-2026-12-16.md`

These results are attributed to Bundle 4 and are not presented as independently executed Bundle 2 tests.

### Observation 4: Final Bundle 2 Runtime Verification

| Parameter | Observed Value |
|---|---|
| Observation Date | 2026-12-16 |
| Responsible Bundle | Bundle 2 |
| Instance Name | biolab-ec2 |
| Instance ID | i-08b83b1807e7954af |
| Public IPv4 | 50.19.46.28 |
| Private IPv4 | 10.0.1.59 |
| Instance State | Running |
| AWS Status Checks | 3/3 Passed |
| Public Application Access | Successful |
| Login Endpoint | HTTP 200 |
| Health Endpoint | HTTP 200 |
| Authorized SSH TCP Connectivity | Successful |
| Final Network Tests | 4/4 PASS |

This observation records the public IPv4 address used during final T1 and T6 network verification.

It is not presented as an additional independently controlled stop/start test.

### Public IPv4 History Summary

| Date | Observation | Public IPv4 |
|---|---|---|
| 2026-12-11 | Initial EC2 address | 54.160.170.218 |
| 2026-12-11 | Learner Lab restart | 100.31.152.158 |
| 2026-12-11 | Bundle 2 controlled stop/start | 3.91.76.67 |
| 2026-12-16 | Team application deployment | 54.91.154.105 |
| 2026-12-16 | Bundle 4 post-deployment stop/start | 100.27.185.42 |
| 2026-12-16 | Final Bundle 2 verification | 50.19.46.28 |

All recorded public IPv4 addresses are historical observations.

No Elastic IP was allocated.

## 7. Post-Restart Docker Verification

### Historical Bundle 2 Infrastructure Verification

**Verification Date:** 2026-12-11

Administrative access was restored using AWS SSM Session Manager.

The following command was used to switch to the EC2 user:

```bash
sudo -iu ec2-user
```

### Docker Service

```bash
systemctl is-active docker
```

Actual result:

```text
active
```

Status: PASS

### Docker Compose

```bash
docker compose version
```

Actual result:

```text
Docker Compose version v2.40.3
```

Status: PASS

### Docker Buildx

```bash
docker buildx version
```

Actual result:

```text
github.com/docker/buildx v0.29.1 a32761aeb3debd39be1eca514af3693af0db334b
```

Status: PASS

### Docker User Access

```bash
docker ps
```

Actual result:

```text
CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES
```

Status: PASS

The command executed successfully without sudo.

No running containers were listed because the application had not yet been deployed at the time of verification.

Docker remained available after the EC2 stop/start operation without requiring manual service startup or reinstallation.

These historical results confirm infrastructure and Docker tooling persistence.

They do not independently demonstrate application container recovery or database data persistence.

### Post-Deployment Container Recovery

**Verification Date:** 2026-12-16

**Responsible Bundle:** Bundle 4

The team post-deployment stop/start verification confirmed:

- Successful automatic EBS mounting.
- Recovery of the application container.
- Recovery of the PostgreSQL container.
- Healthy application and database services.
- Database marker persistence.
- Successful external HTTP health response.

The configured container restart policy is `unless-stopped`.

The post-deployment recovery results are documented in:

`evidence/ec2-run-2026-12-16.md`

## 8. Post-Restart SSH Verification

### Historical Bundle 2 Test

**Test Date:** 2026-12-11

**Source:** Authorized Wi-Fi network.

**Destination:** 3.91.76.67

**Destination Port:** TCP 22

### Executed Command

```powershell
Test-NetConnection -ComputerName 3.91.76.67 -Port 22
```

### Expected Result

```text
TcpTestSucceeded : True
```

### Actual Result

```text
ComputerName     : 3.91.76.67
RemoteAddress    : 3.91.76.67
RemotePort       : 22
InterfaceAlias   : Wi-Fi
SourceAddress    : 192.168.1.7
TcpTestSucceeded : True
```

**Status:** PASS

**Historical Evidence Filename:** ssh-after-restart.png

The authorized external client successfully established a TCP connection to port 22 using the new EC2 public IPv4 address.

The SourceAddress shown in the PowerShell output is the client's local private IPv4 address.

No security group changes were required after the EC2 public IPv4 address changed during the December 11 stop/start operation.

This test confirms SSH port reachability but does not verify SSH authentication or login.

The SSH source restriction remained unchanged during the December 14 HTTP inbound rule update.

The authorized SSH connectivity result is also documented as NET-05 in:

`docs/deployment/network-tests.md`

### Final Authorized SSH Verification

**Test Date:** 2026-12-16

**Source:** Authorized Wi-Fi network.

**Destination:** 50.19.46.28

**Destination Port:** TCP 22

Executed command:

```powershell
Test-NetConnection -ComputerName 50.19.46.28 -Port 22
```

Actual result:

```text
TcpTestSucceeded : True
```

**Status:** PASS

The authorized public source address matched the security group /32 source.

An additional SSH test from an unauthorized mobile hotspot returned:

```text
TcpTestSucceeded : False
```

Public HTTP connectivity from the same mobile hotspot returned:

```text
TcpTestSucceeded : True
```

The final SSH tests confirm the intended allowed and blocked TCP connectivity behavior.

These results do not establish successful SSH authentication.

The final verification did not include a separate controlled stop/start operation.

Final evidence:

- `evidence/T6/T6-02-ssh-authorized-source-allowed.png`
- `evidence/T6/T6-03-ssh-unauthorized-source-blocked.png`
- `evidence/T6/T6-04-http-public-source-allowed.png`

## 9. Post-Restart Verification Summary

### Historical Infrastructure Results

The following results were recorded during the controlled EC2 stop/start operation on December 11, 2026.

| Check | Expected Result | Actual Result | Status |
|---|---|---|---|
| EC2 stop operation | Stopped | Stopped | PASS |
| EC2 start operation | Running | Running | PASS |
| Public IPv4 | New address | 3.91.76.67 | PASS |
| Private IPv4 | Unchanged | 10.0.1.59 | PASS |
| Instance identity | Unchanged | Same instance selected | PASS |
| EC2 status checks | 3/3 Passed | 3/3 Passed | PASS |
| SSM administrative access | Available | Successful | PASS |
| Docker service | Active | Active | PASS |
| Docker Compose | Preserved | v2.40.3 | PASS |
| Docker Buildx | Preserved | v0.29.1 | PASS |
| Docker access without sudo | Available | Successful | PASS |
| Authorized SSH | Allowed | TcpTestSucceeded: True | PASS |

All executed infrastructure persistence and administrative connectivity checks were successful.

### Post-Deployment Recovery Results

The following results were recorded by Bundle 4 on December 16, 2026.

| Check | Expected Result | Actual Result | Status |
|---|---|---|---|
| Public IPv4 reassignment | New address | 100.27.185.42 | PASS |
| Private IPv4 | Unchanged | 10.0.1.59 | PASS |
| EBS mount recovery | Automatically mounted | Successful | PASS |
| Application container recovery | Service restored | Healthy | PASS |
| Database container recovery | Service restored | Healthy | PASS |
| External application health | HTTP 200 | HTTP 200 | PASS |
| Database connectivity | Available internally | Successful | PASS |
| Database marker persistence | Marker preserved | Preserved | PASS |

The team also verified that real booking records survived container recreation.

The real booking recreation test is separate from the database marker persistence test performed across EC2 stop/start.

The evidence does not independently establish that the real booking records were tested across an additional EC2 stop/start operation.

### Final Bundle 2 Runtime Results

The following results were recorded on December 16, 2026 using public IPv4 address 50.19.46.28.

| Check | Expected Result | Actual Result | Status |
|---|---|---|---|
| EC2 status checks | 3/3 Passed | 3/3 Passed | PASS |
| External browser access | Application reachable | Login page displayed | PASS |
| Login endpoint | HTTP 200 | HTTP 200 | PASS |
| Health endpoint | HTTP 200 | HTTP 200 | PASS |
| Database health | OK | OK | PASS |
| Public HTTP TCP connectivity | Allowed | True | PASS |
| Authorized SSH TCP connectivity | Allowed | True | PASS |
| Unauthorized SSH TCP connectivity | Blocked | False | PASS |
| External PostgreSQL TCP connectivity | Blocked | False | PASS |
| Student login | Successful | Successful | PASS |
| Technician login | Successful | Successful | PASS |
| Cross-role access | Denied | 403 Forbidden displayed | PASS |
| Student logout | Successful | Successful | PASS |
| Unauthenticated protected route | Redirect to login | Redirected to login | PASS |

The public health endpoint returned:

```json
{"database":"ok","status":"ok"}
```

All four final network connectivity tests matched their expected results.

The team integration check on December 16, 2026 completed with:

- 21 passed.
- 0 failed.
- 0 skipped.

The integration results are documented in:

`evidence/integration/check-20261216-1808.txt`

The final Bundle 2 runtime results establish application availability and network connectivity during the recorded session.

They are separate from the controlled post-deployment stop/start results maintained by Bundle 4.

## 10. Team Communication

If the public IP changes:

- Share the updated IP through the approved team communication channel.
- Update application access URLs.
- Update current deployment references.
- Preserve historical IP addresses in previously executed test records.
- Confirm that authorized team members can reconnect.
- Review authorized source IP restrictions.
- Confirm the required EBS mount.
- Confirm application and database container health.
- Confirm public application access.
- Never share private SSH keys or credentials.

The last recorded public IPv4 address is:

`50.19.46.28`

Observation date: December 16, 2026.

This address is an observation, not a permanent endpoint.

Always verify the current address in the AWS EC2 Console before connecting.

The application access URL follows this format:

```text
http://PUBLIC_IP/
```

The public HTTP rule allows external IPv4 clients to access the application when it is running.

Application authentication and role-based authorization remain responsible for protecting restricted application functionality.

The instance was stopped and the Learner Lab session was ended following final Bundle 2 verification.

The team must obtain the current public IPv4 address before the next approved demonstration.

## 11. Design Decision

An automatically assigned public IPv4 address is used for the academic deployment.

This avoids introducing an additional Elastic IP resource.

The controlled stop/start tests demonstrated the operational limitation of using a dynamic public IPv4 address.

An Elastic IP may be considered if a stable public address is required, subject to AWS Academy permissions, cost considerations, instructor approval, and team coordination.

No Elastic IP was allocated during this task.

Automatically assigned public IPv4 addresses may also incur AWS charges depending on the applicable pricing and lab environment.

The use of a dynamic public IPv4 address requires the team to verify the current application endpoint after stop/start operations.

The public HTTP access policy does not eliminate this requirement.

The existing dynamic IPv4 configuration satisfies the completed core public IP verification requirements.

No additional networking infrastructure is required for this task.

## 12. Evidence Collection

### Learner Lab Restart Evidence

The initial verification included:

- EC2 instance details before the Learner Lab session expired.
- EC2 instance details after the new Learner Lab session started.
- Previous and new public IPv4 addresses.
- Successful SSM reconnection.
- Git version verification.

### Historical Controlled Stop/Start Evidence

| Evidence File | Description |
|---|---|
| ec2-before-stop.png | Instance details before stopping |
| ec2-stopped.png | Instance in Stopped state |
| ec2-after-start.png | Instance details with new public IPv4 |
| ec2-post-restart-verification.png | Docker service, Compose, Buildx and docker ps verification |
| ssh-after-restart.png | Successful authorized SSH TCP connectivity using the new public IPv4 |

Additional historical verified results:

- EC2 status checks: 3/3 Passed.
- Private IPv4 address preserved.
- Instance identity preserved.
- SSM administrative access restored.
- Docker tooling preserved.
- Authorized SSH TCP connectivity restored.
- No security group changes required during the December 11 stop/start test.

### Historical Security Group Evidence

| Evidence File | Description |
|---|---|
| security-group-inbound-updated.png | Public HTTP and restricted SSH configuration verified on 2026-12-14 |

The updated security group screenshot documents a subsequent configuration change and is separate from the December 11 stop/start evidence.

Historical screenshot filenames are retained for traceability. Their repository locations are not asserted here.

### Post-Deployment Recovery Evidence

| Evidence File | Description |
|---|---|
| `evidence/ec2-run-2026-12-16.md` | Team deployment, EC2 stop/start, EBS mounting, container recovery and database persistence evidence |
| `evidence/integration/check-20261216-1808.txt` | Team integration verification with 21 successful checks |

### Final Bundle 2 Evidence

| Evidence File | Description |
|---|---|
| `evidence/T1/T1-01-ec2-running-status.png` | EC2 running state and status checks |
| `evidence/T1/T1-02-ec2-instance-configuration.png` | Final recorded public IPv4 and instance configuration |
| `evidence/T1/T1-03-security-group-inbound.png` | Public HTTP and restricted SSH rules |
| `evidence/T1/T1-08-ec2-public-web-access.png` | Public application browser access |
| `evidence/T1/T1-09-login-http-200.png` | Login endpoint HTTP 200 |
| `evidence/T1/T1-10-ec2-health-check.png` | Application and database health |
| `evidence/T6/T6-01-postgresql-external-blocked.png` | External PostgreSQL connection blocked |
| `evidence/T6/T6-02-ssh-authorized-source-allowed.png` | Authorized SSH TCP connectivity |
| `evidence/T6/T6-03-ssh-unauthorized-source-blocked.png` | Unauthorized SSH connection blocked |
| `evidence/T6/T6-04-http-public-source-allowed.png` | Public HTTP connectivity from mobile hotspot |

Additional authentication and role-based access evidence is prepared under `evidence/T1/`.

### Evidence Publication Status

The final T1 and T6 network screenshots have been prepared under their corresponding evidence directories.

Account identifiers, personal public source IP addresses, and personal information must be redacted before publication.

No credentials, passwords, private keys, session cookies, or authentication tokens should be included in the evidence.

Final evidence privacy review and repository commit remain pending.

The overall T6 status also depends on the corresponding IAM permission evidence maintained by Bundle 3.

Formal test statuses are maintained in:

`docs/testing/test-sheet.md`

## 13. Integration References

- `docs/deployment/ec2-configuration.md`
- `docs/deployment/networking.md`
- `docs/deployment/security-groups.md`
- `docs/deployment/network-tests.md`
- `docs/deployment/ec2-session-runbook.md`
- `docs/integration/contracts.md`
- `docs/integration/integration-review.md`
- `docs/testing/test-sheet.md`
- `scripts/bootstrap_ec2.sh`
- `scripts/deploy.sh`
- `scripts/integration_check.sh`
- `compose.yaml`
- `evidence/ec2-run-2026-12-16.md`
- `evidence/integration/check-20261216-1808.txt`

The public IPv4 management procedure supports the team integration contract.

The active network access policy allows public HTTP on TCP port 80 and restricts SSH on TCP port 22 to an authorized administrator IPv4 address.

No inbound PostgreSQL rule is configured.

PostgreSQL is not published to the EC2 host.

The previous HTTP source discrepancy was resolved on December 14, 2026.

Final network connectivity verification on December 16, 2026 confirmed the intended allowed and blocked connections.

## 14. Current Status

The initial controlled EC2 stop/start test was successfully executed by Bundle 2 on December 11, 2026.

The public IPv4 address changed from 100.31.152.158 to 3.91.76.67.

The private IPv4 address and EC2 instance identity remained unchanged.

All EC2 status checks passed successfully.

Administrative access was successfully restored using SSM Session Manager.

Docker Engine, Docker Compose and Docker Buildx remained available after the stop/start operation.

Authorized SSH TCP connectivity was successfully verified using the new public IPv4 address.

No security group changes or Docker reinstallation were required during the controlled stop/start operation.

On December 14, 2026, the HTTP inbound rule was updated to allow public IPv4 access from 0.0.0.0/0.

SSH access remains restricted to an authorized administrator IPv4 /32.

No inbound PostgreSQL rule is configured.

The application was successfully deployed through team coordination on December 16, 2026.

Bundle 4 performed a post-deployment EC2 stop/start verification on December 16, 2026.

The public IPv4 address changed from 54.91.154.105 to 100.27.185.42.

The team verified EBS automatic mounting, application and database container recovery, database marker persistence, and external HTTP health availability.

Final Bundle 2 runtime verification was performed on December 16, 2026 using public IPv4 address 50.19.46.28.

The final verification confirmed:

- EC2 running state and 3/3 status checks.
- Public application access.
- Successful login and health endpoint responses.
- Authorized SSH TCP connectivity.
- Unauthorized SSH blocking.
- External PostgreSQL blocking after database deployment.
- Public HTTP connectivity from an independent external network.
- Successful application authentication and role-based access restrictions.

All four final network connectivity tests matched the expected results.

### Related Bundle 2 Task Status

| Task | Status |
|---|---|
| 2.5 - Network Connectivity Verification | Complete - 4/4 successful |
| 2.6 - Public IPv4 and Stop/Start Verification | Complete |
| 2.7 - Application Login Verification | Complete |
| 2.9 - T1 and T6 Network Evidence | Verification complete; evidence review and commit pending |

Task 2.6 infrastructure persistence and public IPv4 reassignment objectives have been achieved.

Post-deployment application recovery is supported by the corresponding Bundle 4 evidence.

No separate reboot test was performed.

No Elastic IP was allocated.

The final recorded public IPv4 address must not be assumed to remain valid after stop/start.

The EC2 instance was stopped and the Learner Lab session was ended following final verification.

Before the next demonstration, the current instance state, public IPv4 address, authorized SSH source, EBS mount, container status and application health must be confirmed.

No additional infrastructure changes are required for the completed core Task 2.6 verification.
