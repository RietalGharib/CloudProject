"""AWS S3 storage integration - Bundle 3: Identity & Storage."""

import hashlib

import boto3
from botocore.config import Config
from flask import current_app


def get_bucket():
    """Return the configured private S3 bucket."""
    bucket = current_app.config["S3_BUCKET"]

    if not bucket:
        raise RuntimeError("S3_BUCKET is not configured.")

    return bucket


def get_s3_client():
    """Create an S3 client using the default AWS credential chain."""
    return boto3.client(
        "s3",
        region_name=current_app.config["AWS_REGION"],
        config=Config(signature_version="s3v4"),
    )


def upload_sop(equipment_id, file_content):
    """Upload a PDF and return its S3 version metadata."""

    if not file_content or not file_content.startswith(b"%PDF-"):
        raise ValueError("Only valid PDF files are accepted.")

    if len(file_content) > 10 * 1024 * 1024:
        raise ValueError("PDF file must not exceed 10 MB.")

    key = f"sops/equipment-{equipment_id}/sop.pdf"

    file_hash = hashlib.sha256(file_content).hexdigest()

    response = get_s3_client().put_object(
        Bucket=get_bucket(),
        Key=key,
        Body=file_content,
        ContentType="application/pdf",
        ServerSideEncryption="AES256",
    )

    version_id = response.get("VersionId")

    if not version_id or version_id == "null":
        raise RuntimeError("S3 bucket versioning must be enabled.")

    return {
        "s3_key": key,
        "s3_version_id": version_id,
        "file_sha256": file_hash,
    }


def generate_presigned_url(s3_key, s3_version_id):
    """Generate temporary access to an exact SOP version."""

    if not s3_version_id or s3_version_id == "null":
        raise ValueError("A valid S3 version ID is required.")

    return get_s3_client().generate_presigned_url(
        "get_object",
        Params={
            "Bucket": get_bucket(),
            "Key": s3_key,
            "VersionId": s3_version_id,
        },
        ExpiresIn=current_app.config[
            "PRESIGNED_URL_TTL_SECONDS"
        ],
    )
