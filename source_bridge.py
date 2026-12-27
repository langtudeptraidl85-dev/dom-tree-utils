#!/usr/bin/env python3
"""Fetch a read-only GitHub source snapshot into an ephemeral workspace.

Required environment:
  SOURCE_TOKEN
  SOURCE_REPOSITORY
  SOURCE_REF
  SOURCE_STATE_PATH
  SOURCE_FIXTURE_PATH

The token is used only in HTTPS Authorization headers. Never print request
URLs, headers, response bodies, repository paths, or exception details.
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path, PurePosixPath

API_VERSION = "2022-11-28"
WORK_ROOT = Path("/tmp/ci_work")
TIMEOUT = 30
MAX_FILE_BYTES = 100 * 1024 * 1024


class BridgeError(RuntimeError):
    pass


def required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise BridgeError("required configuration missing")
    return value


def safe_repo_path(value: str) -> str:
    if not isinstance(value, str) or not value or "\\" in value:
        raise BridgeError("invalid repository path")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise BridgeError("invalid repository path")
    return str(path)


def api_json(url: str, token: str) -> dict:
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": "token " + token,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": "read-only-ci-source-bridge",
            "Cache-Control": "no-cache",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            payload = response.read(MAX_FILE_BYTES + 1)
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError):
        raise BridgeError("source API request failed") from None
    if len(payload) > MAX_FILE_BYTES:
        raise BridgeError("source response exceeds size limit")
    try:
        value = json.loads(payload.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        raise BridgeError("source API returned invalid JSON") from None
    if not isinstance(value, dict):
        raise BridgeError("source API returned unexpected data")
    return value


def contents_url(repository: str, path: str, ref: str) -> str:
    owner_repo = repository.split("/")
    if len(owner_repo) != 2 or not all(re.fullmatch(r"[A-Za-z0-9_.-]+", p) for p in owner_repo):
        raise BridgeError("invalid repository identifier")
    encoded_path = urllib.parse.quote(path, safe="/")
    query = urllib.parse.urlencode({"ref": ref})
    return f"https://api.github.com/repos/{owner_repo[0]}/{owner_repo[1]}/contents/{encoded_path}?{query}"


def decode_content(item: dict) -> bytes:
    if item.get("encoding") != "base64" or not isinstance(item.get("content"), str):
        raise BridgeError("unsupported source content encoding")
    try:
        return base64.b64decode(item["content"], validate=False)
    except (ValueError, TypeError):
        raise BridgeError("source content could not be decoded") from None


def write_atomic(destination: Path, data: bytes) -> None:
    if len(data) > MAX_FILE_BYTES:
        raise BridgeError("source file exceeds size limit")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".part")
    try:
        with temporary.open("wb") as stream:
            stream.write(data)
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)


def fetch_contents(repository: str, path: str, ref: str, token: str, root: Path) -> tuple[Path, str]:
    item = api_json(contents_url(repository, path, ref), token)
    if item.get("type") != "file" or not isinstance(item.get("sha"), str):
        raise BridgeError("expected source file was not returned")
    data = decode_content(item)
    destination = root.joinpath(*PurePosixPath(path).parts)
    write_atomic(destination, data)
    return destination, item["sha"]


def fetch_blob(repository: str, blob_sha: str, token: str, destination: Path) -> None:
    if not re.fullmatch(r"[0-9a-f]{40}", str(blob_sha)):
        raise BridgeError("invalid pinned object identifier")
    owner, name = repository.split("/")
    url = f"https://api.github.com/repos/{owner}/{name}/git/blobs/{blob_sha}"
    item = api_json(url, token)
    if item.get("sha") != blob_sha or item.get("encoding") != "base64":
        raise BridgeError("pinned object verification failed")
    write_atomic(destination, decode_content(item))


def main() -> int:
    token = required_env("SOURCE_TOKEN")
    repository = required_env("SOURCE_REPOSITORY")
    requested_ref = required_env("SOURCE_REF")
    state_path = safe_repo_path(required_env("SOURCE_STATE_PATH"))
    fixture_path = safe_repo_path(required_env("SOURCE_FIXTURE_PATH"))

    # Recreate a clean ephemeral workspace; never write into the checkout.
    if WORK_ROOT.exists():
        shutil.rmtree(WORK_ROOT)
    WORK_ROOT.mkdir(parents=True, exist_ok=True)

    state_file, _ = fetch_contents(repository, state_path, requested_ref, token, WORK_ROOT)
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        raise BridgeError("source state is invalid") from None

    pinned_ref = state.get("head_sha")
    if state.get("branch") != requested_ref or not re.fullmatch(r"[0-9a-f]{40}", str(pinned_ref)):
        raise BridgeError("source state does not match requested ref")

    active_patch = safe_repo_path(state.get("active_patch", ""))
    data_files = state.get("data_files", [])
    if not isinstance(data_files, list) or not data_files:
        raise BridgeError("source state data list is invalid")
    for path in data_files:
        safe_repo_path(path)

    patch_file, patch_sha = fetch_contents(repository, active_patch, pinned_ref, token, WORK_ROOT)
    fetched_data = []
    for path in data_files:
        local_path, blob_sha = fetch_contents(repository, path, pinned_ref, token, WORK_ROOT)
        fetched_data.append({"local_path": str(local_path), "blob_sha": blob_sha})

    baseline_sha = state.get("approved_html_blob")
    baseline_file = WORK_ROOT / "objects" / "approved-source.bin"
    fetch_blob(repository, baseline_sha, token, baseline_file)

    fixture_file, fixture_sha = fetch_contents(repository, fixture_path, pinned_ref, token, WORK_ROOT)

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
    manifest_path = WORK_ROOT / "manifest.json"
    write_atomic(manifest_path, json.dumps(manifest, separators=(",", ":")).encode("utf-8"))
    # Deliberately emit only a generic success marker.
    print("SOURCE_BRIDGE_READY")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BridgeError:
        print("SOURCE_BRIDGE_FAILED: configuration or source validation error")
        raise SystemExit(2)
    except Exception:
        print("SOURCE_BRIDGE_FAILED: unexpected error")
        raise SystemExit(3)
