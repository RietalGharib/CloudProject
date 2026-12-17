# Final AWS Evidence Capture Commands (T1, T4, T5, T6, T7)

Run these commands inside **AWS Systems Manager Session Manager** on `biolab-ec2` (after `cd /opt/biolab-portal && git pull`), and take the 5 browser/console screenshots below. Save screenshots into your local `Downloads` folder or commit them directly under `evidence/T<N>/`.

> Never commit `.env`, `*.pem`, or any output containing `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` / `AWS_SESSION_TOKEN`.

## 1. T7 — Reusable AWS CLI script (`scripts/aws_ops.sh`)

```bash
cd /opt/biolab-portal
chmod +x scripts/aws_ops.sh
./scripts/aws_ops.sh --help > evidence/T7/help.txt
./scripts/aws_ops.sh status > evidence/T7/status.txt
./scripts/aws_ops.sh s3-check > evidence/T7/s3-check.txt
./scripts/aws_ops.sh snapshot --dry-run > evidence/T7/snapshot-dry-run.txt
./scripts/aws_ops.sh cleanup-check > evidence/T7/cleanup-check.txt
```

## 2. T6 — Network isolation & IAM role verification

Run on `biolab-ec2`:
```bash
# Confirm LabRole inside app container & denied action (AccessDeniedException)
docker compose exec app python -c "import boto3; print(boto3.client('sts').get_caller_identity()['Arn'])" > evidence/T6/iam-role-inside-app.txt
aws organizations list-accounts 2>&1 | tee evidence/T6/iam-denied-action.txt || true
aws ec2 describe-security-groups --region us-east-1 --filters Name=group-name,Values=biolab-web-sg \
  --query 'SecurityGroups[].IpPermissions' --output json > evidence/T6/sg-rules.json
```

Run from **your own laptop** (replace `<PUBLIC_IP>` with `biolab-ec2`'s current public IP):
```bash
curl -i http://<PUBLIC_IP>/health > evidence/T6/http-80-allowed.txt
# Port 5432 must time out / refuse (never connect)
nc -vz -w 5 <PUBLIC_IP> 5432 2>&1 | tee evidence/T6/port-5432-blocked.txt || true
```

## 3. T4 — S3 privacy, versioning, and presigned URL expiry

1. Open `http://<PUBLIC_IP>/login`, sign in as a **technician**, go to `/sops`, and upload a PDF for an equipment item (then upload a v2 PDF for the same item).
2. Screenshot the `/sops` page showing v2 active (`evidence/T4/sops-upload.png`).
3. Click **Open SOP** to verify the presigned URL opens the PDF (HTTP 200), copy that URL, wait >5 minutes (300 s), and confirm re-opening it returns `AccessDenied` / HTTP 403 (`evidence/T4/presigned-expired.png`).
4. On `biolab-ec2`, record the S3 version list and direct-URL block:
```bash
./scripts/aws_ops.sh s3-check > evidence/T4/s3-audit.txt
curl -I https://biolab-sop-documents-23102371.s3.amazonaws.com/sops/equipment-1/sop.pdf > evidence/T4/direct-s3-403.txt
```

## 4. T5 — EBS UUID mount & snapshot restore proof

```bash
findmnt /mnt/biolab-data > evidence/T5/ebs-mount.txt
grep biolab-data /etc/fstab > evidence/T5/fstab-uuid.txt
aws ec2 describe-snapshots --region us-east-1 --owner-ids self \
  --filters Name=tag:Project,Values=biolab-portal \
  --query 'Snapshots[].{ID:SnapshotId,State:State,StartTime:StartTime,Size:VolumeSize}' \
  --output table > evidence/T5/snapshots.txt
```

## 5. T1 — Browser screenshots (save into `evidence/T1/`)

- `evidence/T1/login-student.png` — Student signed in at `http://<PUBLIC_IP>/bookings/new`
- `evidence/T1/student-403-technician.png` — Student visiting `http://<PUBLIC_IP>/technician/schedule` (HTTP 403 Forbidden)
- `evidence/T1/technician-schedule.png` — Technician signed in viewing `/technician/schedule`
