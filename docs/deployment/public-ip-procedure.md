# EC2 Public IP Management Procedure

**Project:** BioLab Portal  
**Course:** CSE363  
**Task:** 2.6 - Public IP After Restart  
**Status:** Infrastructure Validation Completed - Application Validation Pending

## 1. Objective

Document the EC2 public IPv4 behavior
after reboot and stop/start operations,
verify infrastructure persistence,
and maintain access to the application.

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
| Latest Public IPv4 | 3.91.76.67 |
| Elastic IP | None |
| Application Port | 80 |
| SSH Port | 22 |
| SSH Username | ec2-user |
| Administration Method | AWS SSM Session Manager |

The recorded public IPv4 address
may change during future stop/start
operations.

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

## 4. Verification Procedure

### Before Restart

1. Open the AWS EC2 Console.
2. Select the biolab-ec2 instance.
3. Record the current public IPv4 address.
4. Record the private IPv4 address.
5. Record the date and time.
6. Capture the instance details.
7. Verify authorized SSH connectivity.
8. Verify application access if deployed.

### Restart Operation

1. Coordinate the operation with the team.
2. Ensure no critical operations are running.
3. Select Instance state.
4. Select Stop instance.
5. Wait until the instance is Stopped.
6. Select Start instance.
7. Wait until the instance is Running.
8. Verify that the instance status
   checks pass.

### After Restart

1. Refresh the EC2 instance details.
2. Record the current public IPv4 address.
3. Compare the old and new addresses.
4. Verify the private IPv4 address.
5. Reconnect using SSM Session Manager.
6. Verify Docker service availability.
7. Verify Docker Compose and Buildx.
8. Verify authorized SSH connectivity.
9. Verify HTTP access if the application
   is deployed.
10. Notify the team if the address changes.

## 5. Connectivity Verification

Replace PUBLIC_IP with the current
EC2 public IPv4 address.

### HTTP Connectivity

```powershell
Test-NetConnection -ComputerName PUBLIC_IP -Port 80
```

### Application Response

```powershell
curl.exe -i http://PUBLIC_IP/
```

### Authorized SSH Connectivity

```powershell
Test-NetConnection -ComputerName PUBLIC_IP -Port 22
```

Run the connectivity tests from an
authorized source IP address.

### Administrative Access

AWS Systems Manager Session Manager
can be used to verify administrative
access independently of the public
IPv4 address.

SSM access does not replace the
required SSH connectivity test.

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
because the application has not
yet been deployed.

Docker remained available after
the EC2 stop/start operation without
requiring manual service startup
or reinstallation.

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
IPv4 address changed.

This test confirms SSH port
reachability but does not verify
SSH authentication or login.

## 9. Post-Restart Verification Summary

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
| HTTP connectivity | Allowed from authorized IP | Pending | Pending |
| Application response | Available | Pending | Pending |

All infrastructure persistence
and administrative connectivity
checks were successful.

Application connectivity and container
recovery cannot be validated until
the application is deployed.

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
- Never share private SSH keys or credentials.

The latest recorded public IPv4
address is:

3.91.76.67

This address is an observation,
not a permanent endpoint.

Always verify the current address in
the AWS EC2 Console before connecting.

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
- SSM administrative access restored.
- Docker tooling preserved.
- Authorized SSH TCP connectivity restored.
- No security group changes required.

The screenshots should be retained
with the project evidence.

Screenshot filenames should be
confirmed before final submission.

Account identifiers and personal
information should be redacted
before publishing evidence.

### Pending Application Evidence

- HTTP connectivity after deployment.
- Valid application HTTP response.
- Application availability after restart.
- Application container recovery
  after restart.

## 13. Integration References

- docs/deployment/ec2-configuration.md
- docs/deployment/networking.md
- docs/deployment/security-groups.md
- docs/deployment/network-tests.md
- docs/integration/contracts.md
- scripts/bootstrap_ec2.sh
- scripts/deploy.sh

## 14. Current Status

The controlled EC2 stop/start test
was successfully executed.

The public IPv4 address changed
from 100.31.152.158 to 3.91.76.67.

The private IPv4 address remained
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
reinstallation were required.

The core public IP change and
infrastructure persistence objectives
of Task 2.6 have been achieved.

Infrastructure validation is complete.

Application connectivity and container
recovery validation remain dependent
on application deployment.