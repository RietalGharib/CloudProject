# AWS Storage Configuration - Bundle 3

Owner: Eyad Ahmed (23102371)
Date: 2026-12-16
Region: us-east-1

## 1. EBS Configuration

- Volume name: biolab-data
- Volume ID: vol-0c26563ee499be224
- Volume type: gp3
- Capacity: 10 GiB
- Availability Zone: us-east-1a
- Encryption: Enabled
- IOPS: 3000
- Throughput: 125 MiB/s
- File system: ext4
- Mount point: /mnt/biolab-data
- PostgreSQL directory: /mnt/biolab-data/pgdata
- Persistent mount: UUID-based fstab with nofail
- Project tag: biolab-portal

### Verification

- Volume creation and attachment: PASS
- File system creation: PASS
- Mount verification: PASS
- fstab validation: PASS
- Unmount and remount: PASS
- Storage read/write test: PASS
- PostgreSQL container persistence: Pending deployment
- EC2 stop/start persistence: Pending coordinated test

## 2. Backup and Recovery

- Snapshot ID: snap-02a9546e7c340b9a4
- Snapshot name: biolab-data-20261216
- Snapshot status: Completed
- Encryption: Enabled

Recovery procedure:

1. Create a new volume from the snapshot.
2. Attach the restored volume to EC2.
3. Identify the restored disk using its serial number.
4. Mount the restored disk in read-only mode.
5. Retrieve the synthetic storage test file.
6. Compare SHA-256 hashes.
7. Unmount, detach and delete the temporary volume.

Result: PASS

The original and restored files had identical SHA-256 hashes.
The temporary recovery volume was deleted successfully.

This test validates file-level recovery, not recovery of a
running PostgreSQL database.

## 3. S3 Configuration

- Bucket: biolab-sop-documents-23102371
- Region: us-east-1
- Block Public Access: Enabled
- Object Ownership: Bucket owner enforced
- ACLs: Disabled
- Versioning: Enabled
- Encryption: SSE-S3 (AES256)
- Project tag: biolab-portal

Application object key:

sops/equipment-<equipment_id>/sop.pdf

Production presigned URL TTL: 300 seconds.

### Verification

- Object upload: PASS
- Multiple object versions: PASS
- Previous version retrieval: PASS
- Valid presigned URL: HTTP 200
- Expired presigned URL: HTTP 403
- Test URL lifetime: 60 seconds

## 4. IAM Configuration

- Instance profile: LabInstanceProfile
- IAM role: LabRole
- IMDSv2: Required
- Metadata hop limit: 2
- Temporary role credentials
- No hardcoded AWS credentials in Bundle 3 code

See iam-permission-matrix.md for observed permissions.

## 5. Application Integration

Implemented files:

- app/sop_gate/storage.py
- app/sops/routes.py
- app/sops/__init__.py
- app/templates/sops/index.html
- tests/test_s3_storage.py

Updated app/__init__.py to register the SOP blueprint.

### Local verification

- Python syntax and import tests: PASS
- Storage unit tests: 16/16 PASS in 0.42 seconds
- Local Docker application startup: PASS
- Technician SOP interface: PASS
- Student SOP interface: PASS
- Invalid file rejection: PASS
- Student upload authorization: HTTP 403

## 6. Final Deployment Requirements

- Set S3_BUCKET to biolab-sop-documents-23102371.
- Set AWS_REGION to us-east-1.
- Set PRESIGNED_URL_TTL_SECONDS to 300.
- Use /mnt/biolab-data/pgdata for PostgreSQL storage.
- Confirm the EBS volume is mounted before deployment.
- Keep ENABLE_DEV_LOGIN disabled on EC2.
- Do not embed AWS credentials in the application.

## 7. Pending Integration Tests

- Application container access to AWS using LabRole.
- Actual PDF upload from the deployed application.
- PostgreSQL storage of the returned S3 VersionId.
- Opening an exact PDF version through a presigned URL.
- SOP acknowledgement invalidation after publishing a revision.
- PostgreSQL persistence after container recreation.
- EC2 stop/start persistence.
## 8. Final Local Quality Verification

Date: 2026-12-16

- Full automated test suite: 91/91 passed.
- Failed tests: 0.
- Execution time: 16.70 seconds.
- Overall application coverage: 92.20%.
- Required CI coverage: 85%.
- S3 storage module coverage: 96%.
- SOP routes automated coverage: 28%.
- Ruff static analysis: PASS.
- Docker Compose configuration checks: PASS.
- Decision records validation: PASS.
- Git secret-file exclusion checks: PASS.

Tests were executed against an isolated PostgreSQL 16
test container, without modifying the running application database.

Final AWS application integration remains pending.
