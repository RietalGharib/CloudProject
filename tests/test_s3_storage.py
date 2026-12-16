"""Bundle 3: S3 storage unit tests."""

import hashlib
from unittest.mock import MagicMock

import pytest
from flask import Flask

from app.sop_gate import storage


@pytest.fixture
def flask_app():
    app = Flask(__name__)
    app.config.update(
        AWS_REGION="us-east-1",
        S3_BUCKET="biolab-test-bucket",
        PRESIGNED_URL_TTL_SECONDS=300,
    )

    with app.app_context():
        yield app


@pytest.fixture
def mock_s3(monkeypatch):
    client = MagicMock()

    client.put_object.return_value = {
        "VersionId": "test-version-123"
    }

    client.generate_presigned_url.return_value = (
        "https://example.com/signed-document"
    )

    monkeypatch.setattr(
        storage, "get_s3_client", lambda: client
    )

    return client


def test_valid_pdf_upload(flask_app, mock_s3):
    content = b"%PDF-1.4\nSynthetic SOP document"

    result = storage.upload_sop(1, content)

    assert result["s3_version_id"] == "test-version-123"
    mock_s3.put_object.assert_called_once()


def test_correct_object_key(flask_app, mock_s3):
    result = storage.upload_sop(5, b"%PDF-1.4\nTest")

    assert result["s3_key"] == "sops/equipment-5/sop.pdf"


def test_invalid_pdf_rejected(flask_app, mock_s3):
    with pytest.raises(ValueError):
        storage.upload_sop(1, b"Not a PDF")

    mock_s3.put_object.assert_not_called()


def test_empty_file_rejected(flask_app, mock_s3):
    with pytest.raises(ValueError):
        storage.upload_sop(1, b"")

    mock_s3.put_object.assert_not_called()


def test_large_file_rejected(flask_app, mock_s3):
    content = b"%PDF-" + b"x" * (10 * 1024 * 1024)

    with pytest.raises(ValueError):
        storage.upload_sop(1, content)

    mock_s3.put_object.assert_not_called()


def test_sha256_hash(flask_app, mock_s3):
    content = b"%PDF-1.4\nIntegrity test"

    result = storage.upload_sop(1, content)

    assert result["file_sha256"] == (
        hashlib.sha256(content).hexdigest()
    )


def test_upload_encryption(flask_app, mock_s3):
    storage.upload_sop(1, b"%PDF-1.4\nTest")

    arguments = mock_s3.put_object.call_args.kwargs

    assert arguments["ServerSideEncryption"] == "AES256"
    assert arguments["ContentType"] == "application/pdf"
    assert arguments["Bucket"] == "biolab-test-bucket"


@pytest.mark.parametrize("version_id", [None, "", "null"])
def test_missing_version_id(flask_app, mock_s3, version_id):
    mock_s3.put_object.return_value = {
        "VersionId": version_id
    }

    with pytest.raises(RuntimeError):
        storage.upload_sop(1, b"%PDF-1.4\nTest")


def test_presigned_url(flask_app, mock_s3):
    result = storage.generate_presigned_url(
        "sops/equipment-1/sop.pdf",
        "test-version-123",
    )

    assert result == "https://example.com/signed-document"


def test_presigned_url_exact_version_and_ttl(flask_app, mock_s3):
    storage.generate_presigned_url(
        "sops/equipment-1/sop.pdf",
        "test-version-123",
    )

    mock_s3.generate_presigned_url.assert_called_once_with(
        "get_object",
        Params={
            "Bucket": "biolab-test-bucket",
            "Key": "sops/equipment-1/sop.pdf",
            "VersionId": "test-version-123",
        },
        ExpiresIn=300,
    )


def test_missing_bucket_configuration(flask_app):
    flask_app.config["S3_BUCKET"] = ""

    with pytest.raises(RuntimeError):
        storage.get_bucket()


@pytest.mark.parametrize("version_id", [None, "", "null"])
def test_invalid_presigned_version(flask_app, mock_s3, version_id):
    with pytest.raises(ValueError):
        storage.generate_presigned_url(
            "sops/equipment-1/sop.pdf",
            version_id,
        )

    mock_s3.generate_presigned_url.assert_not_called()
