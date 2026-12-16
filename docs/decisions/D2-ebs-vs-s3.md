# D2: EBS or S3 for each kind of data?

Owner: Eyad Ahmed (Bundle 3, task 3.8) · Status: decided

## Decision question

Where should BioLab Portal store PostgreSQL database files
and laboratory SOP documents?

## Alternatives

- **A. EBS for both database files and SOP PDFs.**
  Provides persistent filesystem storage and snapshot-based
  recovery. However, document versioning and secure temporary
  downloads would require additional application logic.

- **B. EBS for PostgreSQL and S3 for SOP PDFs.**
  Uses persistent block storage for database operations and
  object storage for independently versioned documents.

## Criteria

1. Data persistence and recoverability.
2. Compatibility with PostgreSQL.
3. Security and access control.
4. Document versioning and maintenance effort.
5. Storage efficiency and operational cost.

## Sources

- Amazon EBS volumes:
  https://docs.aws.amazon.com/ebs/latest/userguide/ebs-volumes.html

- S3 Versioning:
  https://docs.aws.amazon.com/AmazonS3/latest/userguide/Versioning.html

- S3 presigned URLs:
  https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html

## Evidence

- [measured] On 16 December 2026, a 10 GiB encrypted gp3
  volume formatted with ext4 provided approximately 9.8 GiB
  of filesystem capacity and 9.3 GiB of available space.

- [measured] An EBS snapshot was restored to a separate
  encrypted volume. The original and recovered test files
  produced identical SHA-256 hashes.

- [measured] S3 retained two versions of the same test
  document, measuring 60 and 64 bytes respectively.
  Both versions were successfully retrieved.

- [measured] A presigned URL with a 60-second lifetime
  returned HTTP 200 before expiration and HTTP 403 afterwards.

- [opinion] Using native S3 versioning and presigned URLs
  reduces application complexity compared with implementing
  equivalent document management on EBS.

## Choice and justification

Alternative B was selected.

PostgreSQL uses a dedicated encrypted 10 GiB gp3 EBS volume
mounted at /mnt/biolab-data, with its data stored under pgdata.

SOP documents use a private S3 bucket with versioning,
AES256 encryption and temporary presigned URLs.

This separates database persistence from document storage
and supports version-specific safety acknowledgements.

## Limitations

- EBS attachment is restricted to its Availability Zone.
- Retaining S3 object versions increases storage consumption.
- The AWS Academy LabRole limits custom IAM policy design.
- Snapshot recovery was verified with a synthetic test file.
  PostgreSQL recovery and container persistence require
  final deployment testing.
