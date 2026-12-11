# VPC and Networking Configuration

**Project:** BioLab Portal  
**Course:** CSE363  
**Task:** 2.2 - VPC and Networking  
**Status:** Created, Configured and Verified - Runtime Validation Pending

## 1. VPC Configuration

| Parameter | Value |
|---|---|
| VPC Name | biolab-vpc |
| VPC ID | vpc-06690d06b0e10789c |
| Region | us-east-1 |
| IPv4 CIDR | 10.0.0.0/16 |
| DNS Resolution | Enabled |
| DNS Hostnames | Enabled |
| Project Tag | Project=biolab-portal |
| State | Available |

## 2. Subnet Configuration

| Parameter | Public Subnet | Private Subnet |
|---|---|---|
| Name | biolab-public-a | biolab-private-a |
| Subnet ID | subnet-0d0cf4918c8875572 | subnet-04c08a7bb5c958266 |
| CIDR | 10.0.1.0/24 | 10.0.2.0/24 |
| Availability Zone | us-east-1a | us-east-1a |
| Auto-assign Public IPv4 | Enabled | Disabled |
| State | Available | Available |
| Purpose | EC2 application hosting | Future private resources |

## 3. Internet Gateway

| Parameter | Value |
|---|---|
| Name | biolab-igw |
| Internet Gateway ID | igw-0db61a6dbe6918a68 |
| Attached VPC | biolab-vpc |
| State | Attached |

The Internet Gateway enables internet
connectivity for resources in the public
subnet that have public IP addresses and
appropriate routing and security rules.

The Internet Gateway attachment was
verified in the AWS Management Console.

Outbound internet connectivity was
demonstrated through successful package
installation and Docker plugin downloads
during EC2 bootstrapping.

## 4. Route Tables

### Public Route Table

**Name:** biolab-public-rt

**Route Table ID:** rtb-0dbf9eab0bc512227

**Associated Subnet:** biolab-public-a

| Destination | Target | Status |
|---|---|---|
| 10.0.0.0/16 | local | Active |
| 0.0.0.0/0 | biolab-igw | Active |

The local route supports communication
within the VPC, subject to applicable
security rules.

The default route directs internet-bound
traffic to the Internet Gateway.

### Private Route Table

**Name:** biolab-private-rt

**Route Table ID:** rtb-049aa23c1120e6ae6

**Associated Subnet:** biolab-private-a

| Destination | Target | Status |
|---|---|---|
| 10.0.0.0/16 | local | Active |

The private subnet has no default route
to the internet.

### Main Route Table

| Parameter | Value |
|---|---|
| Route Table ID | rtb-0829bcf0344255bad |
| Main | Yes |
| Subnet Associations | None |
| Routes | Local route only |

The main route table was automatically
created by AWS during VPC creation.

Both project subnets are explicitly
associated with their dedicated
route tables.

All route tables and subnet associations
were verified in the AWS Management
Console and VPC Resource Map.

## 5. Additional Networking Settings

| Parameter | Value |
|---|---|
| NAT Gateway | None |
| VPC Endpoints | None |
| Availability Zones | 1 |

No NAT Gateway is currently required
because the application EC2 instance
is hosted in the public subnet.

The private subnet is reserved for
future resources.

This also avoids additional NAT Gateway
charges.

## 6. Application Network Design

The EC2 instance was successfully
launched in the public subnet with
an automatically assigned public
IPv4 address.

### EC2 Network Configuration

| Parameter | Value |
|---|---|
| Instance Name | biolab-ec2 |
| Instance ID | i-08b83b1807e7954af |
| VPC | biolab-vpc |
| Subnet | biolab-public-a |
| Private IPv4 | 10.0.1.59 |
| Public IPv4 Assignment | Automatic |
| Elastic IP | None |
| Security Group | biolab-web-sg |
| Security Group ID | sg-05371a44031c388e2 |
| Administrative Access | AWS SSM Session Manager |

The planned Docker Compose deployment
runs two services:

- app: Flask application.
- db: PostgreSQL database.

Host TCP port 80 will be mapped to
application container port 8000.

PostgreSQL will use port 5432 internally
on the Docker Compose network.

The database port will not be published
to the EC2 host or exposed to the internet.

Application deployment and actual
container port configuration remain
pending.

### Network Architecture

```text
Internet
    |
Internet Gateway (biolab-igw)
    |
VPC (10.0.0.0/16)
    |
    +-- Public Subnet (10.0.1.0/24)
    |       |
    |       Security Group (biolab-web-sg)
    |       |
    |       EC2 Instance (biolab-ec2)
    |       |
    |       Docker Compose Network (Planned)
    |           |
    |           +-- Flask Application
    |           +-- PostgreSQL Database
    |
    +-- Private Subnet (10.0.2.0/24)
            |
            Reserved for future resources
            No default internet route
```

### Public IPv4 Management

The automatically assigned public IPv4
address changed after the AWS Academy
Learner Lab session expired and a new
session was started.

The EC2 instance ID remained unchanged.

The observed address change is documented
in docs/deployment/public-ip-procedure.md.

## 7. Resource Tagging

The following project resources were
verified in the AWS Management Console.

| Resource | Name Tag | Project Tag | Status |
|---|---|---|---|
| VPC | biolab-vpc | biolab-portal | Verified |
| Public Subnet | biolab-public-a | biolab-portal | Verified |
| Private Subnet | biolab-private-a | biolab-portal | Verified |
| Public Route Table | biolab-public-rt | biolab-portal | Verified |
| Private Route Table | biolab-private-rt | biolab-portal | Verified |
| Internet Gateway | biolab-igw | biolab-portal | Verified |
| Security Group | biolab-web-sg | biolab-portal | Verified |
| EC2 Instance | biolab-ec2 | biolab-portal | Verified |

All eight listed project resources
have the expected Name and Project tags.

Resource tagging supports identification,
CLI automation, and project cleanup.

## 8. Design Rationale

- A custom VPC provides a dedicated
  network environment for the project.

- Public and private subnets separate
  internet-facing and future private resources.

- Separate route tables control routing
  for each subnet.

- The single-AZ design reduces complexity
  for the academic deployment.

- The Internet Gateway provides an internet
  route for the public subnet.

- The private subnet has no direct
  internet route.

- The active security group controls
  permitted connections to the EC2 instance.

- Avoiding a NAT Gateway reduces
  unnecessary infrastructure costs.

- AWS Systems Manager Session Manager
  provides administrative access without
  requiring an inbound SSH connection.

## 9. Limitations

- No multi-AZ redundancy.
- No NAT Gateway for private resources.
- No direct internet access from the
  private subnet.
- The planned application and database
  containers share one EC2 instance.
- The private subnet is reserved for
  future resources.
- The automatically assigned public IPv4
  address may change after stop/start.
- Application-level connectivity and
  database isolation remain unverified.

## 10. Validation and Evidence

**Verification Date:** 2026-12-11

**Environment:** AWS Academy Learner Lab

**Region:** us-east-1

| Verification Item | Status |
|---|---|
| VPC creation | Verified |
| DNS settings | Verified |
| Public subnet configuration | Verified |
| Private subnet configuration | Verified |
| Public IPv4 auto-assignment | Verified |
| Private IPv4 auto-assignment disabled | Verified |
| Public route table | Verified |
| Private route table | Verified |
| Main route table | Verified |
| Subnet associations | Verified |
| Internet Gateway attachment | Verified |
| Resource names | Verified |
| Project resource tags | 8/8 Verified |
| VPC Resource Map | Verified |
| EC2 launch in public subnet | Verified |
| EC2 security group association | Verified |
| Security group inbound rules | Verified |
| Security group outbound rules | Verified |
| EC2 status checks | 3/3 Passed |
| SSM administrative connectivity | Successful |
| Outbound package downloads | Successful |
| EC2 bootstrap execution | Successful |
| Docker service availability | Active |
| Public IPv4 address change | Observed |
| HTTP connectivity | Pending |
| Authorized SSH connectivity | Pending |
| Unauthorized SSH blocking | Pending |
| External PostgreSQL blocking | Pending |
| Docker network isolation | Pending |

### VPC Resource Map Verification

The AWS VPC Resource Map confirms:

- One custom VPC with CIDR 10.0.0.0/16.
- Two subnets in us-east-1a.
- Three route tables, including the
  automatically created main route table.
- One attached Internet Gateway.
- One public subnet routed to the internet.
- Zero private subnets routed to the internet.
- One explicit subnet association for
  each dedicated project route table.

The observed configuration matches
the documented network design.

### Configuration Evidence

AWS Management Console screenshots
document the networking configuration.

Additional evidence filenames:

- vpc-resource-map.png
- vpc-tags.png
- public-subnet-tags.png
- private-subnet-tags.png
- public-route-table-tags.png
- private-route-table-tags.png
- internet-gateway-tags.png
- security-group-tags.png
- security-group-inbound.png
- security-group-outbound.png
- ec2-tags.png

Account identifiers and personal
information should be redacted before
publishing screenshots.

### Pending Runtime Evidence

- Authorized HTTP connectivity results.
- Authorized SSH connectivity results.
- Unauthorized SSH blocking results.
- External PostgreSQL blocking results.
- Docker network configuration.

Formal network connectivity tests
will be performed under Task 2.5.

Successful outbound connectivity and
SSM access do not replace the required
inbound connectivity and blocking tests.

## 11. Integration References

- docs/integration/contracts.md
- docs/deployment/ec2-configuration.md
- docs/deployment/security-groups.md
- docs/deployment/network-tests.md
- docs/deployment/public-ip-procedure.md
- scripts/bootstrap_ec2.sh
- scripts/deploy.sh
- compose.yaml

## 12. Deployment Status

The custom VPC, public and private
subnets, route tables, and Internet
Gateway have been successfully created.

The networking configuration and subnet
associations have been verified through
the AWS Management Console.

The VPC Resource Map confirms the
implemented network architecture.

Name and Project tags were verified
for all eight listed project resources.

The biolab-ec2 instance was successfully
launched in the public subnet and
associated with biolab-web-sg.

The instance passed all three AWS
status checks.

Administrative access through AWS
Systems Manager Session Manager
was successfully established.

Outbound connectivity was demonstrated
through successful package installation
and Docker plugin downloads.

The EC2 bootstrap script was executed
successfully.

Task 2.2 infrastructure configuration
and configuration evidence are complete.

Application deployment is awaiting
the final team repository and the
EBS data volume configuration.

Formal network connectivity tests
and application-level network
validation remain pending.