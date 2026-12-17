#!/usr/bin/env bash
# Reusable AWS CLI operational script for BioLab Portal (Requirement R7 / T7).
# Uses ambient AWS credentials (LabInstanceProfile IMDSv2 on EC2 or AWS Academy
# Learner Lab CLI session). Never embeds or prints credentials.
set -euo pipefail

REGION="${AWS_REGION:-us-east-1}"
PROJECT_TAG="${BIOLAB_PROJECT_TAG:-biolab-portal}"
S3_BUCKET="${S3_BUCKET:-biolab-sop-documents-23102371}"
INSTANCE_NAME="${BIOLAB_INSTANCE_NAME:-biolab-ec2}"
VOLUME_NAME="${BIOLAB_VOLUME_NAME:-biolab-data}"
SG_NAME="${BIOLAB_SG_NAME:-biolab-web-sg}"

usage() {
  cat <<'EOF'
Usage: scripts/aws_ops.sh <command> [options]

Reusable AWS CLI operational tool for BioLab Portal (Project=biolab-portal).

Commands:
  status                 Inspect EC2 instance, IMDSv2 hop limit, SG rules, EBS volume, and S3 bucket
  snapshot [--dry-run]   Create (or dry-run) a tagged EBS snapshot of biolab-data
  s3-check               Verify S3 Block Public Access, encryption, versioning, and list SOP versions
  cleanup-check          List all Project=biolab-portal resources and print safe teardown order (read-only)
  -h, --help             Show this help message

Environment overrides:
  AWS_REGION             AWS region (default: us-east-1)
  S3_BUCKET              SOP bucket name (default: biolab-sop-documents-23102371)
  BIOLAB_PROJECT_TAG     Project tag value (default: biolab-portal)
EOF
}

require_aws() {
  if ! command -v aws >/dev/null 2>&1; then
    echo "ERROR: aws CLI not found on PATH. Install AWS CLI v2 before running this script." >&2
    exit 127
  fi
  if ! aws sts get-caller-identity --region "$REGION" --output text --query 'Arn' >/dev/null 2>&1; then
    echo "ERROR: AWS credentials are missing or expired. On EC2 ensure LabInstanceProfile + IMDSv2 hop limit 2; locally refresh AWS Academy session credentials." >&2
    exit 2
  fi
}

cmd_status() {
  require_aws
  echo "=== BioLab Portal AWS Status (region: $REGION, project: $PROJECT_TAG) ==="
  echo "-- Caller Identity --"
  aws sts get-caller-identity --region "$REGION" --query '{Account:Account,Arn:Arn}' --output table

  echo "-- EC2 Instance ($INSTANCE_NAME) --"
  aws ec2 describe-instances --region "$REGION" \
    --filters "Name=tag:Name,Values=$INSTANCE_NAME" "Name=instance-state-name,Values=pending,running,stopping,stopped" \
    --query 'Reservations[].Instances[].{ID:InstanceId,State:State.Name,Type:InstanceType,PublicIP:PublicIpAddress,PrivateIP:PrivateIpAddress,IMDS:MetadataOptions.HttpTokens,HopLimit:MetadataOptions.HttpPutResponseHopLimit}' \
    --output table

  echo "-- Security Group ($SG_NAME) Inbound Ports --"
  aws ec2 describe-security-groups --region "$REGION" \
    --filters "Name=group-name,Values=$SG_NAME" \
    --query 'SecurityGroups[].IpPermissions[].{Proto:IpProtocol,From:FromPort,To:ToPort,CIDRs:IpRanges[].CidrIp}' \
    --output table

  echo "-- EBS Volume ($VOLUME_NAME) --"
  aws ec2 describe-volumes --region "$REGION" \
    --filters "Name=tag:Name,Values=$VOLUME_NAME" \
    --query 'Volumes[].{ID:VolumeId,State:State,SizeGiB:Size,Type:VolumeType,Encrypted:Encrypted,AZ:AvailabilityZone}' \
    --output table

  echo "-- S3 Bucket ($S3_BUCKET) --"
  aws s3api get-public-access-block --region "$REGION" --bucket "$S3_BUCKET" --output table
  aws s3api get-bucket-versioning --region "$REGION" --bucket "$S3_BUCKET" --output table
}

cmd_snapshot() {
  local dry_run=0
  local snap_label=""
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --dry-run)
        dry_run=1
        shift
        ;;
      --name)
        if [[ $# -lt 2 ]]; then
          echo "ERROR: --name requires a value" >&2
          exit 1
        fi
        snap_label="$2"
        shift 2
        ;;
      *)
        echo "ERROR: Unknown option for snapshot: $1" >&2
        exit 1
        ;;
    esac
  done

  require_aws
  local vol_id
  vol_id="$(aws ec2 describe-volumes --region "$REGION" \
    --filters "Name=tag:Name,Values=$VOLUME_NAME" \
    --query 'Volumes[0].VolumeId' --output text)"

  if [[ -z "$vol_id" || "$vol_id" == "None" ]]; then
    echo "ERROR: EBS volume with Name=$VOLUME_NAME not found in $REGION." >&2
    exit 3
  fi

  local date_stamp
  date_stamp="$(date -u +%Y%m%d)"
  local snap_name="${snap_label:-${VOLUME_NAME}-${date_stamp}}"
  echo "Target volume: $vol_id | Snapshot Name: $snap_name | DryRun: $dry_run"

  if [[ "$dry_run" -eq 1 ]]; then
    echo "[DRY-RUN] Would run: aws ec2 create-snapshot --region $REGION --volume-id $vol_id --description \"BioLab automated backup $snap_name\""
    return 0
  fi

  aws ec2 create-snapshot --region "$REGION" \
    --volume-id "$vol_id" \
    --description "BioLab automated backup $snap_name" \
    --tag-specifications "ResourceType=snapshot,Tags=[{Key=Name,Value=$snap_name},{Key=Project,Value=$PROJECT_TAG}]" \
    --query '{SnapshotId:SnapshotId,State:State,VolumeId:VolumeId,StartTime:StartTime}' \
    --output table
}

cmd_s3_check() {
  require_aws
  echo "=== S3 Privacy, Encryption & Versioning Audit ($S3_BUCKET) ==="
  echo "-- Public Access Block --"
  aws s3api get-public-access-block --region "$REGION" --bucket "$S3_BUCKET" --output table
  echo "-- Default Encryption --"
  aws s3api get-bucket-encryption --region "$REGION" --bucket "$S3_BUCKET" \
    --query 'ServerSideEncryptionConfiguration.Rules[].ApplyServerSideEncryptionByDefault' --output table
  echo "-- Versioning --"
  aws s3api get-bucket-versioning --region "$REGION" --bucket "$S3_BUCKET" --output table
  echo "-- SOP Object Versions (prefix: sops/) --"
  aws s3api list-object-versions --region "$REGION" --bucket "$S3_BUCKET" --prefix "sops/" \
    --query 'Versions[].{Key:Key,VersionId:VersionId,IsLatest:IsLatest,Size:Size,LastModified:LastModified}' \
    --output table
}

cmd_cleanup_check() {
  require_aws
  echo "=== Cleanup Inventory for Project=$PROJECT_TAG (region: $REGION) ==="
  echo "-- 1. EC2 Instances --"
  aws ec2 describe-instances --region "$REGION" \
    --filters "Name=tag:Project,Values=$PROJECT_TAG" \
    --query 'Reservations[].Instances[].{ID:InstanceId,Name:Tags[?Key==`Name`]|[0].Value,State:State.Name,Type:InstanceType}' \
    --output table
  echo "-- 2. EBS Volumes --"
  aws ec2 describe-volumes --region "$REGION" \
    --filters "Name=tag:Project,Values=$PROJECT_TAG" \
    --query 'Volumes[].{ID:VolumeId,Name:Tags[?Key==`Name`]|[0].Value,State:State,SizeGiB:Size}' \
    --output table
  echo "-- 3. EBS Snapshots --"
  aws ec2 describe-snapshots --region "$REGION" --owner-ids self \
    --filters "Name=tag:Project,Values=$PROJECT_TAG" \
    --query 'Snapshots[].{ID:SnapshotId,Name:Tags[?Key==`Name`]|[0].Value,State:State,VolumeSize:VolumeSize}' \
    --output table
  echo "-- 4. S3 Bucket --"
  echo "Bucket: $S3_BUCKET (must empty all object versions + delete markers before deleting bucket)"
  echo ""
  echo "Safe teardown order (manual confirmation required — this command is read-only):"
  echo "  1. Stop/terminate EC2 instances"
  echo "  2. Detach and delete unattached EBS volumes and obsolete snapshots"
  echo "  3. Empty all S3 object versions and delete bucket"
  echo "  4. Delete Security Groups, Subnets, Route Tables, Internet Gateway, and VPC"
}

main() {
  if [[ $# -lt 1 ]]; then
    usage >&2
    exit 1
  fi

  local cmd="$1"
  shift
  case "$cmd" in
    -h|--help|help)
      usage
      ;;
    status)
      cmd_status "$@"
      ;;
    snapshot)
      cmd_snapshot "$@"
      ;;
    s3-check)
      cmd_s3_check "$@"
      ;;
    cleanup-check)
      cmd_cleanup_check "$@"
      ;;
    *)
      echo "ERROR: Unknown command '$cmd'. Run 'scripts/aws_ops.sh --help' for usage." >&2
      exit 1
      ;;
  esac
}

main "$@"
