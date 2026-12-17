
# EC2 Instance Configuration

**Project:** BioLab Portal  
**Course:** CSE363  
**Task:** 2.1 - EC2 Configuration  
**Related Task:** 2.4 - EC2 Launch and Bootstrap  
**Status:** Infrastructure and Application Runtime Verified - Final Evidence Commit Pending  
**Initial Verification Date:** 2026-12-11  
**Final Runtime Verification Date:** 2026-12-16  
**Last Updated:** 2026-12-17

## 1. Selected Configuration

| Parameter | Value |
|---|---|
| Instance Name | biolab-ec2 |
| Region | us-east-1 |
| Availability Zone | us-east-1a |
| AMI | Amazon Linux 2023 |
| AMI ID | ami-00be561c77abfcb70 |
| Instance ID | i-08b83b1807e7954af |
| Architecture | x86_64 |
| Instance Type | t3.small |
| vCPU | 2 |
| Memory | 2 GiB |
| VPC | biolab-vpc |
| Subnet | biolab-public-a |
| Private IPv4 | 10.0.1.59 |
| Public IPv4 Assignment | Automatic |
| Last Recorded Public IPv4 | 50.19.46.28 |
| Elastic IP | None |
| Security Group | biolab-web-sg |
| IAM Role | LabRole |
| IAM Instance Profile | LabInstanceProfile |
| Instance Metadata Service | Enabled |
| IMDSv2 | Required |
| Metadata Hop Limit | 2 |
| SSH Username | ec2-user |
| Project Tag | Project=biolab-portal |
| Root Volume Size | 8 GiB |
| Data Volume | biolab-data, encrypted gp3, 10 GiB |
| Data Volume Mount Point | /mnt/biolab-data |
| PostgreSQL Data Directory | /mnt/biolab-data/pgdata |
| Administration Method | AWS SSM Session Manager |
| Last Verified Running State | Running on 2026-12-16 |
| Last Verified Status Checks | 3/3 Passed on 2026-12-16 |
| Application Deployment | Docker Compose |
| Last Verified Application Health | HTTP 200, database and application OK |

The recorded public IPv4 address is dynamic and may change after future stop/start operations.

The instance state, status checks and public IPv4 listed above represent historical verification results from the final testing session.

The instance was stopped and the Learner Lab session was ended after final verification.

The current instance state and public IPv4 must be confirmed before the next demonstration or deployment session.

## 2. Configuration Rationale

### Region and Availability Zone

The us-east-1 region and us-east-1a Availability Zone were selected according to the team integration contracts.

The EC2 instance and its EBS data volume must be located in the same Availability Zone.

### Amazon Machine Image (AMI)

Amazon Linux 2023 was selected for compatibility with the existing EC2 bootstrap script.

The script uses the DNF package manager to install Docker and other dependencies.

### Instance Type

The t3.small instance provides 2 vCPUs and 2 GiB of memory.

It was selected as an initial configuration for running the Flask application and PostgreSQL using Docker Compose.

The selected instance successfully supported the application deployment and functional verification performed on December 16, 2026.

Formal resource utilization, load testing and performance benchmarking were not performed.

### Network Placement

The instance is deployed in the public subnet to support public application access and authorized administration.

HTTP access on TCP port 80 is permitted from all IPv4 addresses.

SSH access on TCP port 22 remains restricted to an authorized administrator public IPv4 address using a /32 CIDR.

Administrative access was successfully established using AWS Systems Manager Session Manager.

PostgreSQL remains accessible through the internal Docker network without publishing its port to the EC2 host.

No inbound security group rule permits external access to PostgreSQL port 5432.

Final external PostgreSQL isolation was successfully verified after database deployment on December 16, 2026.

### IAM Instance Profile

LabInstanceProfile associates the EC2 instance with the existing LabRole.

This allows supported AWS services to be accessed using temporary credentials without storing permanent access keys.

The instance profile and IAM role were verified in the AWS Management Console.

The team integration check on December 16, 2026 confirmed that the application container could retrieve LabRole credentials.

LabRole is a fixed AWS Learner Lab role. Allowed and denied operation tests demonstrate its observed permission boundaries but do not establish strict least privilege.

### Instance Metadata Security

IMDSv2 is required to improve the security of instance metadata access.

The instance metadata service is enabled.

The HTTP PUT response hop limit is set to 2 to support AWS credential retrieval from the application container.

These settings match the team integration contracts.

Successful in-container credential retrieval was confirmed by the team integration check.

Detailed IAM permission verification is maintained by Bundle 3 in:

`docs/storage/iam-permission-matrix.md`

## 3. Storage Configuration

The EC2 instance was launched with an 8 GiB root volume.

The separate application data volume was configured by Bundle 3.

| Parameter | Configuration |
|---|---|
| Volume Name | biolab-data |
| Volume Type | gp3 |
| Volume Size | 10 GiB |
| Availability Zone | us-east-1a |
| Encryption | Enabled |
| File System | ext4 |
| Mount Point | /mnt/biolab-data |
| Persistent Mount | UUID-based /etc/fstab entry with nofail |
| PostgreSQL Data Directory | /mnt/biolab-data/pgdata |

The separate EBS data volume was prepared and mounted before application deployment.

The team integration check confirmed that PostgreSQL uses the EBS-backed data directory and that the data volume is separate from the root disk.

The application deployment requires the data volume to be correctly mounted.

The mount must be verified before starting or redeploying the application.

Detailed storage configuration, snapshot and recovery verification remain documented by Bundle 3.

References:

- `docs/storage/aws-storage-configuration.md`
- `evidence/ec2-run-2026-12-16.md`
- `evidence/integration/check-20261216-1808.txt`

## 4. Limitations

- Single EC2 instance.
- Single Availability Zone.
- No automatic scaling.
- Limited CPU and memory resources.
- Public IPv4 may change after stop/start.
- No Elastic IP is configured.
- HTTP traffic is not encrypted.
- Formal application performance and load testing have not been performed.
- IAM permissions are constrained by the fixed Learner Lab role.
- Application availability depends on the EC2 instance and active lab resources.

Only synthetic data and dedicated demo accounts should be used over HTTP.

HTTPS should be implemented before production use.

Elastic IP and additional infrastructure are not required for the core Bundle 2 verification and should not be introduced without the required approval.

## 5. Integration Contract Verification

The EC2 configuration was initially reviewed against `docs/integration/contracts.md` on December 11, 2026.

The HTTP inbound rule was updated and verified on December 14, 2026.

Final runtime and network verification was performed on December 16, 2026.

| Requirement | Actual Configuration | Status |
|---|---|---|
| Region | us-east-1 | PASS |
| Availability Zone | us-east-1a | PASS |
| AMI | Amazon Linux 2023 | PASS |
| Instance Type | t3.small | PASS |
| Public Subnet | biolab-public-a | PASS |
| Security Group Name | biolab-web-sg | PASS |
| Project Tag | Project=biolab-portal | PASS |
| IAM Role | LabRole | PASS |
| Instance Profile | LabInstanceProfile | PASS |
| Metadata Service | Enabled | PASS |
| IMDSv2 | Required | PASS |
| Metadata Hop Limit | 2 | PASS |
| SSH Source Restriction | Authorized IPv4 /32 | PASS |
| PostgreSQL Inbound Rule | None | PASS |
| HTTP Source | 0.0.0.0/0 | PASS |
| Application Host Port | TCP 80 | PASS |
| Database Host Port | Not published | PASS |
| EBS Data Mount | /mnt/biolab-data | PASS |
| PostgreSQL Data Directory | /mnt/biolab-data/pgdata | PASS |
| Development Login | Disabled on EC2 | PASS |
| Application Container IAM Credentials | LabRole | PASS |
| Application Health | HTTP 200 | PASS |

The runtime integration results are supported by the team integration check completed on December 16, 2026.

### HTTP Access Policy

The integration contract specifies TCP port 80 from 0.0.0.0/0.

On December 11, 2026, HTTP access was initially restricted to an authorized IPv4 /32 during infrastructure preparation.

Following team coordination, the HTTP source was updated to 0.0.0.0/0 on December 14, 2026.

The existing biolab-web-sg security group was modified without creating a new security group.

SSH access remains restricted to an authorized administrator IPv4 /32.

No inbound PostgreSQL rule is configured.

The updated inbound rules were successfully saved and verified in the AWS Management Console.

The previous HTTP configuration discrepancy has been resolved.

The security group configuration aligns with the documented integration contract.

Public network access does not grant authenticated application privileges.

Application authentication and role-based authorization control access to protected functionality.

Final runtime verification confirmed successful public HTTP connectivity, application login and role-based access restrictions.

## 6. Deployment Status

The EC2 instance was successfully launched on December 11, 2026.

The instance reached the Running state and passed all three AWS status checks.

Administrative access was successfully established using AWS Systems Manager Session Manager.

The existing team bootstrap script was manually copied to the EC2 instance and executed successfully as ec2-user while awaiting the final team GitHub repository.

### Initial Bootstrap Verification

The following results were recorded on December 11, 2026.

| Component | Result |
|---|---|
| Operating System | Amazon Linux 2023 |
| Git | 2.50.1 |
| Docker Engine (Server) | 25.0.18 |
| Docker CLI | 25.0.14 |
| Docker Compose | v2.40.3 |
| Docker Buildx | v0.29.1 |
| Docker Service | Active |
| Docker Startup | Enabled |
| Docker Access Without sudo | Successful |
| Bootstrap Script | Completed Successfully |
| Running Application Containers | None at initial bootstrap |

Docker access was verified after logging out and logging back in as ec2-user.

The docker ps command completed successfully without sudo.

No application containers were running at the time of initial bootstrap because application deployment had not yet been performed.

The component versions above are historical bootstrap measurements and were not independently re-measured during the final runtime session.

### GitHub Repository Availability

Repository:

https://github.com/RietalGharib/CloudProject

The repository was successfully cloned to the local development computer on December 14, 2026.

The local main branch was verified to be up to date with origin/main at that time.

### Final Application Deployment

The application was deployed on the same EC2 instance on December 16, 2026, through team coordination following completion of the required Bundle 3 storage configuration.

Bundle 4 performed the application deployment and runtime integration verification.

The deployment uses Docker Compose and the repository directory:

`/opt/biolab-portal`

The application is exposed through EC2 host TCP port 80.

PostgreSQL communicates with the application through the internal Docker network and does not publish a host port.

PostgreSQL data is stored on the separate EBS volume.

The team integration check completed with:

- 21 passed.
- 0 failed.
- 0 skipped.

### Final Runtime Verification

| Check | Result |
|---|---|
| EC2 Instance Status | Running during verification |
| EC2 Status Checks | 3/3 Passed |
| Application Container | Healthy in team integration check |
| PostgreSQL Container | Healthy in team integration check |
| Database Host Port | Not published |
| Public Browser Access | Successful |
| Login Endpoint | HTTP 200 |
| Health Endpoint | HTTP 200 |
| Database Health | OK |
| Student Login | Successful |
| Technician Login | Successful |
| Student Access to Technician Schedule | 403 Forbidden displayed |
| Technician Access to Student Bookings | 403 Forbidden displayed |
| Student Logout | Successful |
| Unauthenticated Access to Bookings | Redirected to login |
| In-container AWS Credentials | LabRole verified by team integration check |

The final external health endpoint returned:

```json
{"database":"ok","status":"ok"}
```

Bundle 2 performed the final public reachability, authentication and network isolation verification on December 16, 2026.

No new booking creation or application-level S3 upload/download was performed as part of the Bundle 2 final verification.

Deployment and integration references:

- `docs/deployment/ec2-session-runbook.md`
- `evidence/ec2-run-2026-12-16.md`
- `evidence/integration/check-20261216-1808.txt`

## 7. Controlled Stop/Start Verification

A controlled EC2 stop/start operation was successfully performed on December 11, 2026.

### Initial Infrastructure Stop/Start Results

| Check | Result | Status |
|---|---|---|
| Previous Public IPv4 | 100.31.152.158 | Recorded |
| New Public IPv4 | 3.91.76.67 | Recorded |
| Public IPv4 Changed | Yes | PASS |
| Private IPv4 | 10.0.1.59 - Unchanged | PASS |
| Instance Identity | Unchanged | PASS |
| Instance Status Checks | 3/3 Passed | PASS |
| SSM Reconnection | Successful | PASS |
| Docker Service | Active | PASS |
| Docker Compose | v2.40.3 | PASS |
| Docker Buildx | v0.29.1 | PASS |
| Docker Access Without sudo | Successful | PASS |
| Authorized SSH TCP Connectivity | Successful | PASS |

The installed Docker tooling remained available after the stop/start operation.

No Docker reinstallation or manual service startup was required.

### Post-Deployment Stop/Start Results

Bundle 4 performed an additional stop/start verification on December 16, 2026, after application deployment.

| Check | Result |
|---|---|
| Previous Public IPv4 | 54.91.154.105 |
| New Public IPv4 | 100.27.185.42 |
| Private IPv4 | 10.0.1.59 - Unchanged |
| EBS Automatic Mount | Successful |
| Application Container Recovery | Successful |
| PostgreSQL Container Recovery | Successful |
| Database Persistence Marker | Preserved |
| External Health Endpoint | HTTP 200 |

These post-deployment results are documented in the team EC2 deployment evidence.

Real booking persistence across container recreation was also verified separately by Bundle 4.

The final public IPv4 recorded during Bundle 2 verification was 50.19.46.28.

No Elastic IP was allocated.

The public IPv4 must be recorded again whenever the instance is restarted.

References:

- `docs/deployment/public-ip-procedure.md`
- `evidence/ec2-run-2026-12-16.md`

## 8. Network Verification Status

### Historical Verification

The initial SSH and PostgreSQL connectivity tests were performed on December 11, 2026.

The initial PostgreSQL connectivity test was preliminary because the database container had not yet been deployed.

The updated public HTTP inbound rule was verified in the AWS Management Console on December 14, 2026.

### Final Network Verification

The final network tests were performed against the deployed application on December 16, 2026.

Target public IPv4: 50.19.46.28

| Test | Expected | Actual | Result |
|---|---|---|---|
| Public HTTP - TCP 80 | Allowed | True from mobile hotspot | PASS |
| External PostgreSQL - TCP 5432 | Blocked | False from external Wi-Fi | PASS |
| Authorized SSH - TCP 22 | Allowed | True from authorized Wi-Fi | PASS |
| Unauthorized SSH - TCP 22 | Blocked | False from mobile hotspot | PASS |

Final network connectivity results:

- Tests executed: 4.
- Successful tests: 4.
- Failed tests: 0.

Additional application HTTP verification confirmed:

| Endpoint | Actual Result |
|---|---|
| / | Redirected to login |
| /login | HTTP 200 |
| /health | HTTP 200, database and application OK |

The external PostgreSQL test was repeated after database deployment and successfully confirmed that TCP port 5432 was not externally reachable.

The unauthorized SSH test used a different public source address from the authorized security group source.

Public HTTP connectivity from the same mobile hotspot served as a positive control.

SSH tests confirm TCP connectivity and do not verify SSH authentication.

The observed network results match the intended security group configuration.

Detailed test procedures, expected results, actual results and evidence mappings are documented in:

`docs/deployment/network-tests.md`

The formal T1 and T6 test statuses are maintained in:

`docs/testing/test-sheet.md`

## 9. Configuration Evidence

### Final Evidence - December 16, 2026

| Evidence File | Description |
|---|---|
| `evidence/T1/T1-01-ec2-running-status.png` | EC2 running state and status checks |
| `evidence/T1/T1-02-ec2-instance-configuration.png` | Instance configuration and IAM settings |
| `evidence/T1/T1-03-security-group-inbound.png` | Public HTTP and restricted SSH |
| `evidence/T1/T1-04-security-group-outbound.png` | Security group outbound configuration |
| `evidence/T1/T1-05-vpc-resource-map.png` | VPC and subnet configuration |
| `evidence/T1/T1-06-public-route-table.png` | Public subnet internet route |
| `evidence/T1/T1-07-private-route-table.png` | Private subnet local-only route |
| `evidence/T1/T1-08-ec2-public-web-access.png` | External browser access |
| `evidence/T1/T1-09-login-http-200.png` | Login endpoint HTTP 200 |
| `evidence/T1/T1-10-ec2-health-check.png` | Application and database health |
| `evidence/T1/T1-11-ec2-student-login-success.png` | Student login |
| `evidence/T1/T1-12-ec2-student-logout.png` | Student logout |
| `evidence/T1/T1-13-ec2-unauthenticated-access-blocked.png` | Unauthenticated access protection |
| `evidence/T1/T1-14-ec2-technician-login-success.png` | Technician login |
| `evidence/T1/T1-15-ec2-technician-student-route-denied.png` | Technician access restriction |
| `evidence/T1/T1-16-ec2-student-technician-route-denied.png` | Student access restriction |
| `evidence/T6/T6-01-postgresql-external-blocked.png` | External PostgreSQL blocked |
| `evidence/T6/T6-02-ssh-authorized-source-allowed.png` | Authorized SSH TCP connectivity |
| `evidence/T6/T6-03-ssh-unauthorized-source-blocked.png` | Unauthorized SSH blocked |
| `evidence/T6/T6-04-http-public-source-allowed.png` | Public HTTP positive control |
| `evidence/ec2-run-2026-12-16.md` | Team deployment and runtime evidence |
| `evidence/integration/check-20261216-1808.txt` | Team integration check: 21/21 passed |

### Historical Evidence

The initial infrastructure and bootstrap verification included the following screenshot records:

- ec2-tags.png
- ec2-iam-imdsv2.png
- ec2-metadata-options.png
- ec2-instance-profile.png
- 02-bootstrap-verification.png
- ec2-before-stop.png
- ec2-stopped.png
- ec2-after-start.png
- ec2-post-restart-verification.png
- ssh-after-restart.png
- security-group-inbound-updated.png

These are historical evidence filenames. Their repository locations are not asserted here.

The final T1 and T6 screenshots are prepared under their corresponding evidence directories.

Before publication, evidence must be reviewed to ensure AWS account identifiers, personal email addresses and personal source IP addresses are redacted.

Credentials, private keys, session cookies and authentication tokens must not be included in the published evidence.

The final evidence commit and review remain pending.

## 10. Integration References

- `docs/integration/contracts.md`
- `docs/integration/integration-review.md`
- `docs/deployment/networking.md`
- `docs/deployment/security-groups.md`
- `docs/deployment/network-tests.md`
- `docs/deployment/public-ip-procedure.md`
- `docs/deployment/local-verification.md`
- `docs/deployment/ec2-session-runbook.md`
- `docs/storage/aws-storage-configuration.md`
- `docs/storage/iam-permission-matrix.md`
- `docs/testing/test-sheet.md`
- `scripts/bootstrap_ec2.sh`
- `scripts/deploy.sh`
- `scripts/integration_check.sh`
- `compose.yaml`
- `evidence/ec2-run-2026-12-16.md`
- `evidence/integration/check-20261216-1808.txt`

## 11. Remaining Activities

The core EC2 infrastructure, application deployment and final Bundle 2 runtime verification have been completed.

The remaining Bundle 2 submission activities are:

- Review final T1 and T6 evidence for sensitive information.
- Confirm evidence filenames and repository references.
- Review the existing Bundle 3 IAM evidence.
- Complete the final Bundle 2 documentation updates.
- Commit the final evidence and documentation.
- Update the formal verification test statuses after the required evidence is committed.
- Submit the changes through a pull request.

Application-level S3 verification and detailed storage recovery evidence remain the responsibility of Bundle 3.

Formal resource utilization and performance benchmarking have not been performed.

No additional AWS infrastructure is required for the completed core Bundle 2 network verification.

Before the next demonstration:

- Confirm the EC2 instance state.
- Record the current public IPv4 address.
- Verify the authorized SSH source restriction.
- Confirm the EBS data volume is mounted.
- Verify application and database container health.
- Verify the public health endpoint.

## 12. Current Status

The EC2 instance was successfully launched, configured and bootstrapped on December 11, 2026.

The selected infrastructure configuration aligns with the team integration contracts.

The previous HTTP source discrepancy was resolved on December 14, 2026.

HTTP port 80 is open to all IPv4 addresses, while SSH port 22 remains restricted to an authorized administrator IPv4 /32.

No inbound PostgreSQL rule is configured, and the database does not publish a host port.

The IAM role, instance profile, IMDSv2 requirement and metadata hop limit were verified.

The application was successfully deployed through team coordination on December 16, 2026.

The team integration check completed with 21 passed, 0 failed and 0 skipped.

Final Bundle 2 runtime verification confirmed:

- Public application reachability.
- HTTP 200 on the login endpoint.
- HTTP 200 on the health endpoint.
- Successful student and technician login.
- Role-based access restrictions.
- Logout and unauthenticated access protection.
- External PostgreSQL isolation after deployment.
- Authorized SSH TCP connectivity.
- Unauthorized SSH TCP isolation.
- Public HTTP connectivity from an independent external network.

All four final network connectivity tests matched the expected results.

### Bundle 2 Task Completion

| Task | Description | Status |
|---|---|---|
| 2.1 | EC2 configuration | Complete |
| 2.2 | VPC and subnet configuration | Complete |
| 2.3 | Security group configuration | Complete |
| 2.4 | EC2 launch, bootstrap and deployment coordination | Complete |
| 2.5 | Network connectivity verification | Complete - 4/4 successful |
| 2.6 | Stop/start and public IPv4 verification | Complete |
| 2.7 | Application login and role verification | Complete |
| 2.8 | Compute decision record | Documented separately |
| 2.9 | T1 and T6 evidence | Verification complete; evidence review and commit pending |

The network component of T6 has been successfully verified.

The overall T6 status also depends on the corresponding IAM evidence maintained by Bundle 3.

The final formal T1 and T6 statuses must follow the evidence commit rule in `docs/testing/test-sheet.md`.

The instance was stopped and the Learner Lab session was ended following final verification.

The recorded public IPv4 is historical and must not be assumed to remain valid for the next session.
