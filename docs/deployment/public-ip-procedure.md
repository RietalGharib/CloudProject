
# EC2 Public IP Management Procedure

**Project:** BioLab Portal  
**Course:** CSE363  
**Task:** 2.6 - Public IP After Restart  
**Status:** Infrastructure Validation Completed - Application Validation Pending  
**Test Date:** 2026-12-11  
**Last Updated:** 2026-12-14

## 1. Objective

Document the EC2 public IPv4 behavior
after reboot and stop/start operations,
verify infrastructure persistence,
and maintain access to the application.

Verify that authorized administrative
connectivity remains available after
public IPv4 reassignment.

After application deployment, verify
that public HTTP access and application
availability are restored following
a controlled stop/start operation.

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
| Last Recorded Public IPv4 | 3.91.76.67 |
| Public IPv4 Observation Date | 2026-12-11 |
| Elastic IP | None |
| Security Group | biolab-web-sg |
| Application Port | 80 |
| HTTP Source | 0.0.0.0/0 |
| SSH Port | 22 |
| SSH Source | Authorized administrator IPv4 /32 |
| SSH Username | ec2-user |
| Administration Method | AWS SSM Session Manager |

The recorded public IPv4 address
may change during future stop/start
operations.

The recorded address represents
a historical observation and must
not be assumed to be the current
instance address.

The current instance state and
public IPv4 must be verified before
connecting or performing new tests.

The HTTP inbound rule was updated
and verified on December 14, 2026.

## 3. Public IP Behavior

An automatically assigned public IPv4
address normally remains unchanged
during an EC2 reboot.

Stopping and starting the instance
releases the automatically assigned
public IPv4 address and typically
assigns a new one.

Two public IPv4 address changes
were observed:

- After the AWS Academy Learner Lab
  session expired and was restarted.
- After a deliberate EC2 stop/start
  operation.

The private IPv4 address remained
unchanged during the controlled
stop/start test.

A separate EC2 reboot test was
not performed.

The controlled stop/start operation
provides measured evidence of dynamic
public IPv4 reassignment.

## 4. Verification Procedure

### Before Restart

1. Coordinate the operation with the team.
2. Open the AWS EC2 Console.
3. Select the biolab-ec2 instance.
4. Confirm the instance is running.
5. Record the current public IPv4 address.
6. Record the private IPv4 address.
7. Record the date and time.
8. Capture the instance details.
9. Verify the authorized SSH source IPv4.
10. Verify authorized SSH connectivity.
11. Verify public HTTP access if the
    application is deployed.
12. Verify application and database
    health if deployed.

### Restart Operation

1. Ensure no critical operations are running.
2. Select Instance state.
3. Select Stop instance.
4. Wait until the instance is Stopped.
5. Select Start instance.
6. Wait until the instance is Running.
7. Verify that the instance status
   checks pass.

The instance must not be terminated
during this procedure.

### After Restart

1. Refresh the EC2 instance details.
2. Record the current public IPv4 address.
3. Compare the old and new addresses.
4. Verify the private IPv4 address.
5. Confirm that the instance ID is unchanged.
6. Reconnect using SSM Session Manager.
7. Verify Docker service availability.
8. Verify Docker Compose and Buildx.
9. Verify authorized SSH connectivity.
10. Verify public HTTP access if the
    application is deployed.
11. Verify application and database
    health if deployed.
12. Verify application container recovery
    if the application was previously deployed.
13. Notify the team if the address changes.
14. Capture and retain verification evidence.

## 5. Connectivity Verification

Replace PUBLIC_IP with the current
EC2 public IPv4 address.

### Public HTTP Connectivity

```powershell
Test-NetConnection -ComputerName PUBLIC_IP -Port 80
```

Expected result after application deployment:

```text
TcpTestSucceeded : True
```

HTTP access is permitted from all
IPv4 addresses under the updated
security group configuration.

The HTTP test does not require an
authorized SSH source IP address.

### Application Response

```powershell
curl.exe -i http://PUBLIC_IP/
```

Expected result:

A valid application HTTP response,
such as a successful response or an
expected redirect to the login page.

### Application Health

```powershell
curl.exe -i http://PUBLIC_IP/health
```

Expected result after deployment:

HTTP 200 with a healthy application
and database response according to
the integration contract.

### Authorized SSH Connectivity

```powershell
Test-NetConnection -ComputerName PUBLIC_IP -Port 22
```

Expected result from the authorized
administrator network:

```text
TcpTestSucceeded : True
```

SSH connectivity tests must be performed
from an authorized public IPv4 address
when verifying allowed SSH access.

The authorized client public IPv4
address can be checked using:

```powershell
Invoke-RestMethod -Uri "https://checkip.amazonaws.com"
```

The client public IPv4 must match
the authorized /32 source configured
in the security group.

### Administrative Access

AWS Systems Manager Session Manager
can be used to verify administrative
access independently of the public
IPv4 address.

SSM access does not replace the
required SSH connectivity test.

### Updated Network Access Policy

| Traffic | Port | Source | Expected Policy |
|---|---|---|---|
| HTTP | TCP 80 | 0.0.0.0/0 | Public access allowed |
| SSH | TCP 22 | Authorized administrator IPv4 /32 | Restricted access |
| PostgreSQL | TCP 5432 | No inbound rule | External access blocked |

The updated inbound rules were
verified in the AWS Management Console
on December 14, 2026.

The updated HTTP policy does not
change the public IPv4 management
procedure.

Public HTTP access remains dependent
on the application being deployed
and available.

Only synthetic data and dedicated
demo accounts should be used over
unencrypted HTTP.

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

The existing EC2 instance and previously
installed Git package were preserved.

This observation was not a controlled
EC2 stop/start test.

### Observation 2: Controlled EC2 Stop/Start

| Parameter | Observed Value |
|---|---|
| Test Date | 2026-12-11 |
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

The controlled stop/start operation
successfully demonstrated that the
automatically assigned public IPv4
address can change.

The private IPv4 address and installed
Docker tooling were preserved.

All EC2 status checks passed after
the instance was started.

Both observations represent historical
results recorded on December 11, 2026.

No additional controlled stop/start
test was performed as part of the
December 14 HTTP rule update.

## 7. Post-Restart Docker Verification

Administrative access was restored
using AWS SSM Session Manager.

The following command was used to
switch to the EC2 user:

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

The command executed successfully
without sudo.

No running containers were listed
because the application had not
yet been deployed at the time
of verification.

Docker remained available after
the EC2 stop/start operation without
requiring manual service startup
or reinstallation.

The results confirm infrastructure
and Docker tooling persistence.

They do not demonstrate application
container recovery or database
data persistence.

These checks remain pending until
application deployment.

## 8. Post-Restart SSH Verification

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

**Evidence:** ssh-after-restart.png

The authorized external client
successfully established a TCP
connection to port 22 using the
new EC2 public IPv4 address.

The SourceAddress shown in the
PowerShell output is the client's
local private IPv4 address.

No security group changes were
required after the EC2 public
IPv4 address changed during the
December 11 stop/start operation.

This test confirms SSH port
reachability but does not verify
SSH authentication or login.

The SSH source restriction remained
unchanged during the December 14
HTTP inbound rule update.

The authorized SSH connectivity
result is also documented as NET-05
in docs/deployment/network-tests.md.

## 9. Post-Restart Verification Summary

### Historical Infrastructure Results

The following results were recorded
during the controlled EC2 stop/start
operation on December 11, 2026.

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

All executed infrastructure persistence
and administrative connectivity
checks were successful.

### Updated Application Validation Requirements

The following checks remain pending
under the updated network access
policy verified on December 14, 2026.

| Check | Expected Result | Actual Result | Status |
|---|---|---|---|
| Public HTTP connectivity | Allowed from external IPv4 networks | Pending | Pending |
| Application response | Available | Pending | Pending |
| Application health | HTTP 200 | Pending | Pending |
| Application container recovery | Services restored | Pending | Pending |
| Database connectivity | Available internally | Pending | Pending |
| Database data persistence | Data preserved | Pending | Pending |

Application connectivity and container
recovery cannot be validated until
the application is deployed.

Database persistence must be verified
after the required EBS data volume
has been configured and the database
is running.

The December 14 security group update
does not constitute a new runtime
or restart test.

## 10. Team Communication

If the public IP changes:

- Share the updated IP through the
  approved team communication channel.
- Update application access URLs.
- Update current deployment references.
- Preserve historical IP addresses
  in previously executed test records.
- Confirm that authorized team members
  can reconnect.
- Review authorized source IP restrictions.
- Confirm public application access
  if the application is deployed.
- Never share private SSH keys or credentials.

The last recorded public IPv4
address is:

3.91.76.67

Observation date: December 11, 2026.

This address is an observation,
not a permanent endpoint.

Always verify the current address in
the AWS EC2 Console before connecting.

The application access URL after
deployment will follow this format:

```text
http://PUBLIC_IP/
```

The public HTTP rule allows external
IPv4 clients to access the application
when it is running.

Application authentication and
role-based authorization remain
responsible for protecting restricted
application functionality.

## 11. Design Decision

An automatically assigned public IPv4
address is used for the initial academic
deployment.

This avoids introducing an additional
Elastic IP resource.

The controlled stop/start test
demonstrated the operational limitation
of using a dynamic public IPv4 address.

An Elastic IP may be considered if a
stable public address is required,
subject to AWS Academy permissions,
cost, and team approval.

No Elastic IP was allocated during
this task.

Automatically assigned public IPv4
addresses may also incur AWS charges
depending on the applicable pricing
and lab environment.

The use of a dynamic public IPv4
address requires the team to verify
the current application endpoint
after stop/start operations.

The updated public HTTP access policy
does not eliminate this requirement.

## 12. Evidence Collection

### Learner Lab Restart Evidence

- EC2 instance details before the
  Learner Lab session expired.
- EC2 instance details after the
  new Learner Lab session started.
- Previous and new public IPv4 addresses.
- Successful SSM reconnection.
- Git version verification.

### Controlled Stop/Start Evidence

| Evidence File | Description |
|---|---|
| ec2-before-stop.png | Instance details before stopping |
| ec2-stopped.png | Instance in Stopped state |
| ec2-after-start.png | Instance details with new public IPv4 |
| ec2-post-restart-verification.png | Docker service, Compose, Buildx and docker ps verification |
| ssh-after-restart.png | Successful authorized SSH TCP connectivity using the new public IPv4 |

### Additional Verified Results

- EC2 status checks: 3/3 Passed.
- Private IPv4 address preserved.
- Instance identity preserved.
- SSM administrative access restored.
- Docker tooling preserved.
- Authorized SSH TCP connectivity restored.
- No security group changes required
  during the December 11 stop/start test.

### Updated Security Group Evidence

| Evidence File | Description |
|---|---|
| security-group-inbound-updated.png | Public HTTP and restricted SSH configuration verified on 2026-12-14 |

The updated security group screenshot
documents a subsequent configuration
change and is separate from the
December 11 stop/start evidence.

The screenshots should be retained
with the project evidence.

Screenshot filenames, file extensions,
and storage locations should be
confirmed before final submission.

Account identifiers, personal IP
addresses, and personal information
should be redacted before publishing
evidence.

No credentials, passwords, private
keys, or session tokens should be
included in the evidence.

### Pending Application Evidence

- Public HTTP connectivity after deployment.
- Valid application HTTP response.
- Application health endpoint response.
- Application availability after restart.
- Application container recovery
  after restart.
- Internal database connectivity
  after restart.
- Database data persistence after
  the required storage configuration
  and application deployment.

The pending application checks require
a separate post-deployment validation.

## 13. Integration References

- docs/deployment/ec2-configuration.md
- docs/deployment/networking.md
- docs/deployment/security-groups.md
- docs/deployment/network-tests.md
- docs/integration/contracts.md
- docs/integration/integration-review.md
- scripts/bootstrap_ec2.sh
- scripts/deploy.sh
- scripts/integration_check.sh
- compose.yaml

The public IPv4 management procedure
supports the team integration contract.

The current network access policy
allows public HTTP on TCP port 80
and restricts SSH on TCP port 22
to an authorized administrator
IPv4 address.

No inbound PostgreSQL rule is configured.

The previous HTTP source discrepancy
was resolved on December 14, 2026.

## 14. Current Status

The controlled EC2 stop/start test
was successfully executed on
December 11, 2026.

The public IPv4 address changed
from 100.31.152.158 to 3.91.76.67.

The private IPv4 address remained
unchanged.

The EC2 instance identity remained
unchanged.

All EC2 status checks passed
successfully.

Administrative access was successfully
restored using SSM Session Manager.

Docker Engine, Docker Compose and
Docker Buildx remained available
after the stop/start operation.

Authorized SSH TCP connectivity
was successfully verified using
the new public IPv4 address.

No security group changes or Docker
reinstallation were required during
the controlled stop/start operation.

On December 14, 2026, the HTTP
inbound rule was updated to allow
public IPv4 access from 0.0.0.0/0.

SSH access remains restricted to
an authorized administrator IPv4 /32.

No inbound PostgreSQL rule is configured.

The updated security group configuration
aligns with the team integration contract.

The team GitHub repository is now
available and was successfully cloned
to the local development computer.

The current EC2 public IPv4 and
instance state must be confirmed
before further runtime testing.

The core public IP change and
infrastructure persistence objectives
of Task 2.6 have been achieved.

Task 2.6 infrastructure validation
is complete.

Application deployment remains pending
until the required Bundle 3 storage
configuration is completed.

Public HTTP connectivity, application
container recovery, and database
persistence validation remain pending
application deployment.
