"""Unit tests for scripts/aws_ops.sh (Requirement R7 / T7)."""

from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "aws_ops.sh"


def _make_fake_aws(tmp_path: Path, exit_code: int = 0) -> Path:
    """Create a stub `aws` binary on a temporary PATH that logs its arguments."""
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir(exist_ok=True)
    log_file = tmp_path / "aws_calls.log"
    aws_stub = fake_bin / "aws"
    aws_stub.write_text(
        f"""#!/usr/bin/env bash
echo "$*" >> "{log_file}"
if [[ "$*" == *"describe-volumes"* && "$*" == *"Volumes[0].VolumeId"* ]]; then
  echo "vol-0c26563ee499be224"
  exit {exit_code}
fi
if [[ "$*" == *"get-caller-identity"* ]]; then
  echo "arn:aws:sts::123456789012:assumed-role/LabRole/i-08b83b1807e7954af"
  exit {exit_code}
fi
echo "OK: $*"
exit {exit_code}
""",
        encoding="utf-8",
    )
    aws_stub.chmod(aws_stub.stat().st_mode | stat.S_IEXEC)
    return fake_bin


def _run_script(args: list[str], extra_path: Path | None = None) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    if extra_path is not None:
        env["PATH"] = f"{extra_path}:{env.get('PATH', '')}"
    return subprocess.run(
        ["bash", str(SCRIPT), *args],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(REPO_ROOT),
        check=False,
    )


def test_script_is_executable_and_lf():
    raw = SCRIPT.read_bytes()
    assert b"\r\n" not in raw, "scripts/aws_ops.sh must use LF line endings"
    assert os.access(SCRIPT, os.X_OK), "scripts/aws_ops.sh must be executable"


def test_help_flag_prints_usage():
    res = _run_script(["--help"])
    assert res.returncode == 0
    assert "status" in res.stdout
    assert "snapshot" in res.stdout
    assert "s3-check" in res.stdout
    assert "cleanup-check" in res.stdout


def test_missing_or_unknown_command_fails_cleanly():
    res_empty = _run_script([])
    assert res_empty.returncode == 1
    assert "Usage:" in res_empty.stderr

    res_bad = _run_script(["nonexistent"])
    assert res_bad.returncode == 1
    assert "Unknown command" in res_bad.stderr


def test_status_subcommand_invokes_ec2_sg_ebs_and_s3(tmp_path: Path):
    fake_bin = _make_fake_aws(tmp_path)
    res = _run_script(["status"], extra_path=fake_bin)
    assert res.returncode == 0, res.stderr
    calls = (tmp_path / "aws_calls.log").read_text(encoding="utf-8")
    assert "sts get-caller-identity" in calls
    assert "ec2 describe-instances" in calls
    assert "ec2 describe-security-groups" in calls
    assert "ec2 describe-volumes" in calls
    assert "s3api get-public-access-block" in calls
    assert "s3api get-bucket-versioning" in calls


def test_snapshot_dry_run_does_not_create_snapshot(tmp_path: Path):
    fake_bin = _make_fake_aws(tmp_path)
    res = _run_script(["snapshot", "--dry-run", "--name", "biolab-data-test"], extra_path=fake_bin)
    assert res.returncode == 0, res.stderr
    assert "[DRY-RUN]" in res.stdout
    assert "vol-0c26563ee499be224" in res.stdout
    calls = (tmp_path / "aws_calls.log").read_text(encoding="utf-8")
    assert "create-snapshot" not in calls


def test_s3_check_and_cleanup_check_subcommands(tmp_path: Path):
    fake_bin = _make_fake_aws(tmp_path)
    res_s3 = _run_script(["s3-check"], extra_path=fake_bin)
    assert res_s3.returncode == 0, res_s3.stderr
    assert "S3 Privacy, Encryption & Versioning Audit" in res_s3.stdout

    res_clean = _run_script(["cleanup-check"], extra_path=fake_bin)
    assert res_clean.returncode == 0, res_clean.stderr
    assert "Safe teardown order" in res_clean.stdout


def test_expired_credentials_exit_with_clear_error(tmp_path: Path):
    fake_bin = _make_fake_aws(tmp_path, exit_code=254)
    res = _run_script(["status"], extra_path=fake_bin)
    assert res.returncode == 2
    assert "AWS credentials are missing or expired" in res.stderr
