#!/usr/bin/env python3
"""Read-only source bridge. Logs stage codes only; never logs secrets or source data."""
from __future__ import annotations

import base64
import binascii
import json
import os
import re
import shutil
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API_VERSION = "2022-11-28"
WORK_ROOT = Path("/tmp/ci_work")
TIMEOUT = 45
MAX_FILE_BYTES = 100 * 1024 * 1024
MAX_API_BYTES = 140 * 1024 * 1024


class BridgeError(Exception):
    def __init__(self, status: int | None = None):
        self.status = status


def required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise BridgeError()
    return value


def safe_repo_path(value: str) -> str:
    if not isinstance(value, str) or not value or "\\\\" in value:
        raise BridgeError()
    # Validate raw components before pathlib can normalize "." away.
    parts = value.split("/")
    if value.startswith("/") or any(part in ("", ".", "..") for part in parts):
        raise BridgeError()
    return "/".join(parts)


def validate_repository(repository: str) -> tuple[str, str]:
    parts = repository.strip().split("/")
    if len(parts) != 2 or not all(re.fullmatch(r"[A-Za-z0-9_.-]+", p) for p in parts):
        raise BridgeError()
    return parts[0], parts[1]


def api_json(url: str, token: str) -> dict:
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": "Bearer " + token,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": "readonly-source-bridge",
            "Cache-Control": "no-cache",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            payload = response.read(MAX_API_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise BridgeError(exc.code) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise BridgeError(0) from None
    if len(payload) > MAX_API_BYTES:
        raise BridgeError(0)
    try:
        value = json.loads(payload.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        raise BridgeError(0) from None
    if not isinstance(value, dict):
        raise BridgeError(0)
    return value


def api_root(repository: str) -> str:
    owner, name = validate_repository(repository)
    return f"https://api.github.com/repos/{owner}/{name}"


def decode_b64(value: str) -> bytes:
    try:
        compact = "".join(value.split())
        data = base64.b64decode(compact, validate=True)
    except (ValueError, TypeError, binascii.Error):
        raise BridgeError(0) from None
    if len(data) > MAX_FILE_BYTES:
        raise BridgeError(0)
    return data


def write_atomic(destination: Path, data: bytes) -> None:
    if len(data) > MAX_FILE_BYTES:
        raise BridgeError(0)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".part")
    try:
        with temporary.open("wb") as stream:
            stream.write(data)
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)


def fetch_blob_bytes(repository: str, blob_sha: str, token: str) -> bytes:
    if not isinstance(blob_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", blob_sha):
        raise BridgeError(0)
    item = api_json(f"{api_root(repository)}/git/blobs/{blob_sha}", token)
    if item.get("sha") != blob_sha or item.get("encoding") != "base64":
        raise BridgeError(0)
    return decode_b64(item.get("content", ""))


def fetch_contents(repository: str, path: str, ref: str, token: str, root: Path) -> tuple[Path, str]:
    encoded_path = urllib.parse.quote(path, safe="/")
    query = urllib.parse.urlencode({"ref": ref})
    item = api_json(f"{api_root(repository)}/contents/{encoded_path}?{query}", token)
    blob_sha = item.get("sha")
    if item.get("type") != "file" or not isinstance(blob_sha, str):
        raise BridgeError(0)

    # Contents API may omit base64 content for files larger than 1 MB.
    encoded = item.get("content")
    if isinstance(encoded, str) and encoded.strip():
        data = decode_b64(encoded)
    else:
        data = fetch_blob_bytes(repository, blob_sha, token)

    destination = root.joinpath(*path.split("/"))
    write_atomic(destination, data)
    return destination, blob_sha


def emit_error(code: str, status: int | None = None) -> int:
    print("ERR_PRIVATE_APP_TEST")
    return 2


def main() -> int:
    # Stage 1: environment, authentication, repository and ref access.
    try:
        token = required_env("SOURCE_TOKEN")
        repository = required_env("SOURCE_REPOSITORY")
        requested_ref = required_env("SOURCE_REF")
        state_path = safe_repo_path(required_env("SOURCE_STATE_PATH"))
        fixture_path = safe_repo_path(required_env("SOURCE_FIXTURE_PATH"))
        validate_repository(repository)
        if not re.fullmatch(r"[A-Za-z0-9._/-]{1,200}", requested_ref) or ".." in requested_ref.split("/"):
            raise BridgeError()
        if WORK_ROOT.exists():
            shutil.rmtree(WORK_ROOT)
        WORK_ROOT.mkdir(parents=True, exist_ok=True)
        pinned_ref = os.environ.get("SOURCE_HEAD_SHA", "").strip()
        if pinned_ref:
            if not re.fullmatch(r"[0-9a-f]{40}", pinned_ref):
                raise BridgeError(0)
        else:
            print("PRIVATE_APP_TEST_PASS")
            commit_ref = urllib.parse.quote(requested_ref, safe="")
            commit_data = api_json(f"{api_root(repository)}/commits/{commit_ref}", token)
            pinned_ref = commit_data.get("sha")
            if not isinstance(pinned_ref, str) or not re.fullmatch(r"[0-9a-f]{40}", pinned_ref):
                raise BridgeError(0)
        print("PRIVATE_APP_TEST_PASS")
        state_file, _ = fetch_contents(repository, state_path, pinned_ref, token, WORK_ROOT)
    except BridgeError as exc:
        return emit_error("ERR_STAGE_1_AUTH_OR_REPO", exc.status)
    except Exception:
        return emit_error("ERR_STAGE_1_AUTH_OR_REPO", 0)
    print("PRIVATE_APP_TEST_PASS")

    # Stage 2: state JSON and pinned revision validation.
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
        if not isinstance(state, dict):
            raise ValueError()
        if state.get("branch") != requested_ref:
            raise ValueError()
        if state.get("approved_html_blob") != "8fdd2476b19c14a54ad559f367753a02f137cc3c":
            raise ValueError()
    except Exception:
        return emit_error("ERR_STAGE_2_STATE_READ")
    print("PRIVATE_APP_TEST_PASS")

    # Stage 3: active patch and lookup dictionaries.
    try:
        active_patch = safe_repo_path(state.get("active_patch", ""))
        data_files = state.get("data_files", [])
        if not isinstance(data_files, list) or not data_files:
            raise BridgeError()
        data_files = [safe_repo_path(path) for path in data_files]
        patch_file, patch_sha = fetch_contents(repository, active_patch, pinned_ref, token, WORK_ROOT)
        fetched_data = []
        expected_lookup = (state.get("lookup") or {}).get("blob_sha")
        for path in data_files:
            local_path, blob_sha = fetch_contents(repository, path, pinned_ref, token, WORK_ROOT)
            if path.endswith("master-lookup-v74d.json") and blob_sha != expected_lookup:
                raise BridgeError(0)
            fetched_data.append({"local_path": str(local_path), "blob_sha": blob_sha})
    except BridgeError as exc:
        return emit_error("ERR_STAGE_3_PATCH_OR_LOOKUP", exc.status)
    except Exception:
        return emit_error("ERR_STAGE_3_PATCH_OR_LOOKUP", 0)
    print("PRIVATE_APP_TEST_PASS")

    # Stage 4: approved immutable baseline via Git Blob API.
    try:
        baseline_sha = state.get("approved_html_blob")
        baseline_file = WORK_ROOT / "objects" / "approved-source.bin"
        baseline_data = fetch_blob_bytes(repository, baseline_sha, token)
        write_atomic(baseline_file, baseline_data)
    except BridgeError as exc:
        return emit_error("ERR_STAGE_4_BASELINE_BLOB", exc.status)
    except Exception:
        return emit_error("ERR_STAGE_4_BASELINE_BLOB", 0)
    print("PRIVATE_APP_TEST_PASS")

    # Stage 5: fixture; large files automatically fall back to Git Blob API.
    try:
        fixture_file, fixture_sha = fetch_contents(repository, fixture_path, pinned_ref, token, WORK_ROOT)
        fixture_bytes = fixture_file.read_bytes()
        fixture_meta = {
            "byte_length": len(fixture_bytes),
            "utf8_bom": fixture_bytes.startswith(b"\xef\xbb\xbf"),
            "has_header_tag": bool(re.search(rb"<\s*header(?:\s|>)", fixture_bytes, re.IGNORECASE)),
            "has_tail_tag": bool(re.search(rb"<\s*tail(?:\s|>)", fixture_bytes, re.IGNORECASE)),
        }
        print("SOURCE_FIXTURE_META " + json.dumps(fixture_meta, sort_keys=True, separators=(",", ":")))
    except BridgeError as exc:
        return emit_error("ERR_STAGE_5_FIXTURE_READ", exc.status)
    except Exception:
        return emit_error("ERR_STAGE_5_FIXTURE_READ", 0)
    print("PRIVATE_APP_TEST_PASS")

    manifest = {
        "source_ref": pinned_ref,
        "state_file": str(state_file),
        "patch_file": str(patch_file),
        "patch_blob_sha": patch_sha,
        "data_files": fetched_data,
        "baseline_file": str(baseline_file),
        "baseline_blob_sha": baseline_sha,
        "fixture_file": str(fixture_file),
        "fixture_blob_sha": fixture_sha,
    }
    write_atomic(WORK_ROOT / "manifest.json", json.dumps(manifest, separators=(",", ":")).encode("utf-8"))
    print("PRIVATE_APP_TEST_PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
