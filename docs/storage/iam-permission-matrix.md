# IAM Permission Matrix

Owner: Bundle 3 - Eyad Ahmed (23102371)
Date: 2026-12-16

## Identity Configuration

- IAM Role: LabRole
- Instance Profile: LabInstanceProfile
- EC2 instance: biolab-ec2
- IMDSv2: Required
- Metadata hop limit: 2
- AWS Region: us-east-1
- Authentication: Temporary instance-role credentials
- Hardcoded AWS credentials: None in the Bundle 3 implementation

## Observed Permissions

| AWS Action | Purpose | Observed Result |
|---|---|---|
| sts:GetCallerIdentity | Verify instance identity | Allowed |
| s3:ListAllMyBuckets | List S3 buckets | Allowed |
| s3:ListBucket | List SOP objects | Allowed |
| s3:PutObject | Upload SOP documents | Allowed |
| s3:GetObject | Retrieve current document | Allowed |
| s3:GetObjectVersion | Retrieve previous document | Allowed |
| s3:ListBucketVersions | Inspect version history | Allowed |
| s3:GetBucketVersioning | Verify versioning | Allowed |
| s3:GetBucketPublicAccessBlock | Verify bucket privacy | Allowed |
| s3:GetEncryptionConfiguration | Verify encryption | Allowed |
| s3:PutBucketTagging | Apply project tag | Allowed |
| ec2:DescribeVolumes | Inspect EBS configuration | Allowed |
| ec2:CreateSnapshot | Back up EBS storage | Allowed |
| ec2:DescribeSnapshots | Verify snapshot completion | Allowed |
| ec2:CreateVolume | Restore snapshot | Allowed |
| ec2:AttachVolume | Attach recovery volume | Allowed |
| ec2:DetachVolume | Detach recovery volume | Allowed |
| ec2:DeleteVolume | Clean up temporary recovery volume | Allowed |
| ec2:CreateTags | Tag project resources | Allowed |
| ec2:DescribeInstances | Verify metadata settings | Allowed |
| iam:ListUsers | Inspect IAM users | Allowed |
| organizations:ListAccounts | Access organization accounts | Denied |

## Security Verification

- EC2 successfully assumed LabRole.
- S3 and EBS operations succeeded using role credentials.
- AWS Organizations ListAccounts returned AccessDeniedException.
- S3 documents use private storage and temporary presigned URLs.
- Student requests to POST /sops/upload returned HTTP 403
  during local application testing.

## Limitations

AWS Academy provides a preconfigured LabRole.
Custom IAM policy creation is restricted by the lab environment.

This matrix records observed permissions rather than a complete
audit of the role's effective permissions.

The denied Organizations operation demonstrates an access
restriction, but does not prove that LabRole follows strict
least privilege.

Production deployment should use a dedicated application role
restricted to the required S3 bucket and object operations.

Final credential verification inside the deployed application
container remains pending.

## Evidence

- evidence/T6/
- evidence/T4/
- evidence/T5/
- Bundle 3 local authorization and storage tests.
