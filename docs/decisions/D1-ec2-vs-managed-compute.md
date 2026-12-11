# D1: EC2 or managed compute?

Owner: Bundle 2 (task 2.8) · Status: draft

## Decision question

Should BioLab Portal run on a self-managed EC2
instance or a managed compute service?

## Alternatives

- **A. Amazon EC2:** Run Flask and PostgreSQL
  using Docker Compose on Amazon Linux 2023.
  The team manages the server and deployment.

- **B. Amazon ECS on AWS Fargate:** Run containers
  without managing servers, using ECS task
  definitions and a suitable persistent database
  solution.

## Criteria

1. Architecture compatibility.
2. Deployment and maintenance effort.
3. Resource requirements and operating cost.
4. Security, scalability, and availability.
5. Alignment with course learning objectives.

## Sources

- AWS: General purpose instance specifications.
  https://docs.aws.amazon.com/ec2/latest/instancetypes/gp.html

- AWS: Fargate task definition requirements.
  https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-tasks-services.html

- Internal: docs/integration/contracts.md

## Evidence

- [estimated] EC2 t3.small provides 2 vCPUs
  and 2 GiB RAM, according to AWS specifications.

- [estimated] A Fargate task with 2 vCPUs
  requires at least 4 GB of memory,
  according to AWS documentation.

- [measured] On 2026-12-11, the EC2 instance
  passed 3/3 AWS status checks. Docker Compose
  v2.40.3 and Buildx v0.29.1 remained available
  after a controlled stop/start, verified
  through SSM terminal commands.

- [measured] The public IPv4 address changed
  from 100.31.152.158 to 3.91.76.67 after
  stop/start. Authorized TCP port 22 access
  succeeded using Windows PowerShell.

- [opinion] EC2 better fits the existing
  Docker Compose architecture and practical
  networking and storage requirements.

- [opinion] Fargate reduces server maintenance
  but requires deployment architecture changes.

Supporting records: `docs/deployment/ec2-configuration.md`
and `docs/deployment/public-ip-procedure.md`.

## Choice and justification

Choose Alternative A: Amazon EC2.

EC2 fits the existing BioLab Portal architecture
and supports the course objectives involving
VPCs, security groups, EBS, and Docker Compose.

The successful infrastructure tests support
this choice. The team accepts responsibility
for server maintenance and security.

## Limitations

- Single instance and Availability Zone.
- Application performance and costs are unverified.
- No direct Fargate benchmark was performed.
- Fargate availability in Learner Lab is unverified.
- Reconsider Fargate if scalability or reduced
  maintenance becomes a higher priority.