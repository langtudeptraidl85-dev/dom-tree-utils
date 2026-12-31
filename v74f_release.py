#!/usr/bin/env python3
"""Private-source V7.4f build, browser smoke QA and immutable public release."""
from __future__ import annotations

import base64
import hashlib
import http.server
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.github.com"
OWNER = ""
PRIVATE_REPO = ""
PRIVATE_BRANCH = ""
PUBLIC_REPO = "langtudeptraidl85-dev/dom-tree-utils"
STATE_PATH = ""
BASELINE_PATH = ""
FROZEN_BUILDER_PATH = ""
LOOKUP_PATH = ""
PATCH_PATH = ""
FROZEN_BUILDER_BLOB = "311054286e1bef7b14dc4680afdeefb2f49e48f4"
EXPECTED_BASELINE_BLOB = "8fdd2476b19c14a54ad559f367753a02f137cc3c"
EXPECTED_LOOKUP_BLOB = "3e6a376461158ed6973f21e0abdbe1ea77f6cab1"
MAX_HTML_BYTES = 4200000
EXPECTED_V74E_HEAD = "fc7e424a91cd24796719f0aa6951a0bf916c1f5b"
HTML_NAME = "Save_Editor_v7.4f.html"
TIMEOUT = 45
CURRENT_STAGE = "BOOT"


class SafeFailure(Exception):
    def __init__(self, code: str):
        self.code = code


def token(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise SafeFailure("SECRET_CONFIGURATION_MISSING")
    return value


def api_request(method: str, url: str, bearer: str, payload: bytes | None = None,
                content_type: str = "application/vnd.github+json", limit: int = 8_000_000) -> bytes:
    request = urllib.request.Request(
        url, data=payload, method=method,
        headers={
            "Authorization": "Bearer " + bearer,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "v74f-zero-leak-release-pipeline",
            "Content-Type": content_type,
            "Cache-Control": "no-cache",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            data = response.read(limit + 1)
    except urllib.error.HTTPError as exc:
        raise SafeFailure("GITHUB_API_HTTP_" + str(exc.code)) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise SafeFailure("GITHUB_API_UNAVAILABLE") from None
    if len(data) > limit:
        raise SafeFailure("GITHUB_API_RESPONSE_TOO_LARGE")
    return data


def api_json(method: str, path: str, bearer: str, payload: dict | None = None) -> dict:
    body = None if payload is None else json.dumps(payload, separators=(",", ":")).encode("utf-8")
    raw = api_request(method, API + path, bearer, body)
    if not raw:
        return {}
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        raise SafeFailure("GITHUB_API_INVALID_JSON") from None
    if not isinstance(value, dict):
        raise SafeFailure("GITHUB_API_INVALID_OBJECT")
    return value


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def verify_zero_leak(data: bytes, secrets: tuple[str, ...], private_markers: tuple[str, ...]) -> None:
    markers = tuple(value.encode("utf-8") for value in private_markers if value) + (
        b"/home/runner/", b"v74f-release-", b"SOURCE_TOKEN", b"GITHUB_TOKEN", b".gh_token")
    patterns = (rb"gh[pousr]_[A-Za-z0-9_]{20,}", rb"github_pat_[A-Za-z0-9_]{20,}",
                rb"Bearer\s+[A-Za-z0-9._~+/-]{20,}")
    if any(marker in data for marker in markers):
        raise SafeFailure("ZERO_LEAK_PRIVATE_MARKER")
    if any(re.search(pattern, data, re.IGNORECASE) for pattern in patterns):
        raise SafeFailure("ZERO_LEAK_TOKEN_PATTERN")
    for secret in secrets:
        if secret and secret.encode("utf-8") in data:
            raise SafeFailure("ZERO_LEAK_SECRET_MATCH")


def verify_public_download(url: str, digest: str, size: int) -> None:
    if not url.startswith("https://"):
        raise SafeFailure("PUBLIC_ASSET_URL_INVALID")
    request = urllib.request.Request(url, headers={"Cache-Control": "no-cache",
                                                   "User-Agent": "v74f-public-asset-verifier"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            payload = response.read(size + 1)
    except Exception:
        raise SafeFailure("PUBLIC_ASSET_DOWNLOAD_FAILED") from None
    if len(payload) != size or hashlib.sha256(payload).hexdigest() != digest:
        raise SafeFailure("PUBLIC_ASSET_SHA256_OR_SIZE_MISMATCH")


def fetch_private_file(path: str, ref: str, source_token: str) -> tuple[bytes, str]:
    encoded_path = urllib.parse.quote(path, safe="/")
    query = urllib.parse.urlencode({"ref": ref})
    item = api_json("GET", f"/repos/{OWNER}/{PRIVATE_REPO}/contents/{encoded_path}?{query}", source_token)
    if item.get("type") != "file" or not isinstance(item.get("sha"), str):
        raise SafeFailure("PRIVATE_INPUT_NOT_FILE")
    blob_sha = item["sha"]
    encoded = item.get("content")
    if isinstance(encoded, str) and encoded.strip():
        try:
            data = base64.b64decode("".join(encoded.split()), validate=True)
        except (ValueError, base64.binascii.Error):
            raise SafeFailure("PRIVATE_INPUT_BASE64_INVALID") from None
    else:
        blob = api_json("GET", f"/repos/{OWNER}/{PRIVATE_REPO}/git/blobs/{blob_sha}", source_token)
        if blob.get("sha") != blob_sha or blob.get("encoding") != "base64":
            raise SafeFailure("PRIVATE_INPUT_BLOB_MISMATCH")
        try:
            data = base64.b64decode("".join(blob.get("content", "").split()), validate=True)
        except (ValueError, base64.binascii.Error):
            raise SafeFailure("PRIVATE_INPUT_BLOB_BASE64_INVALID") from None
    if git_blob_sha(data) != blob_sha:
        raise SafeFailure("PRIVATE_INPUT_GIT_BLOB_SHA_MISMATCH")
    return data, blob_sha


def write_input(root: Path, relative: str, data: bytes) -> Path:
    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise SafeFailure("TEMP_INPUT_COLLISION")
    target.write_bytes(data)
    return target


def serve_and_smoke(html_path: Path, browser_name: str) -> None:
    from playwright.sync_api import sync_playwright

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path.split("?", 1)[0] == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return
            super().do_GET()

        def log_message(self, format, *args):
            return

    handler = lambda *args, **kwargs: QuietHandler(*args, directory=str(html_path.parent), **kwargs)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    errors: list[str] = []
    try:
        url = f"http://127.0.0.1:{server.server_port}/{urllib.parse.quote(html_path.name)}"
        with sync_playwright() as playwright:
            browser_type = getattr(playwright, browser_name)
            browser = browser_type.launch()
            try:
                page = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
                def capture_pageerror(error):
                    stack = str(getattr(error, "stack", ""))
                    message_text = str(getattr(error, "message", ""))
                    symbol = re.match(r"^([A-Za-z_$][A-Za-z0-9_$]{0,60}) is not defined$", message_text)
                    if symbol:
                        errors.append("PAGEERROR_UNDEFINED_SYMBOL_" + symbol.group(1))
                        return
                    if str(getattr(error, "name", "")) == "SyntaxError":
                        safe_message = re.sub(r"[^A-Za-z0-9_$ .'-]", "", message_text)[:100].strip().replace(" ", "_")
                        errors.append("PAGEERROR_SYNTAX_" + (safe_message or "UNKNOWN"))
                        return
                    match = re.search(r":([0-9]{1,7}):([0-9]{1,7})", stack)
                    if match:
                        errors.append("PAGEERROR_" + str(getattr(error, "name", "ERROR"))[:16]
                                      + "_LINE_" + match.group(1) + "_COL_" + match.group(2))
                    else:
                        errors.append("PAGEERROR_" + str(getattr(error, "name", "ERROR"))[:24])
                page.on("pageerror", capture_pageerror)
                def capture_console(message):
                    if message.type == "error":
                        lowered = message.text.lower()
                        if "favicon" in lowered:
                            errors.append("FAVICON_ERROR")
                        elif "failed to load resource" in lowered:
                            errors.append("RESOURCE_LOAD_ERROR")
                        else:
                            errors.append("CONSOLE_ERROR")
                page.on("console", capture_console)
                response = page.goto(url, wait_until="load", timeout=15000)
                if response is None or response.status != 200:
                    raise SafeFailure("BROWSER_HTTP_LOAD_FAILED")
                page.wait_for_timeout(500)
                required = ("header", "#globalSearchButton", "#sessionSaveButton", "#exportButton")
                if any(page.locator(selector).count() < 1 for selector in required):
                    raise SafeFailure("BROWSER_REQUIRED_UI_MISSING")
                if errors:
                    print("V74F_BROWSER_DIAGNOSTICS " + ",".join(sorted(set(errors))))
                    raise SafeFailure("BROWSER_CONSOLE_OR_PAGEERROR")
            finally:
                browser.close()
    except SafeFailure:
        raise
    except Exception:
        raise SafeFailure("BROWSER_SMOKE_EXCEPTION") from None
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def publish_release(html_path: Path, digest: str, size: int, release_token: str,
                    run_id: str, patch_sha: str) -> str:
    tag = "v7.4f-" + patch_sha[:12] + "-" + digest[:12]
    tag_encoded = urllib.parse.quote(tag, safe="")
    existing_url = f"/repos/{PUBLIC_REPO}/releases/tags/{tag_encoded}"
    try:
        existing = api_json("GET", existing_url, release_token)
    except SafeFailure as exc:
        if exc.code != "GITHUB_API_HTTP_404":
            raise
        existing = {}

    if existing:
        assets = existing.get("assets", [])
        matches = [a for a in assets if a.get("name") == HTML_NAME and a.get("size") == size]
        if len(matches) != 1:
            raise SafeFailure("IMMUTABLE_RELEASE_EXISTS_WITHOUT_EXPECTED_ASSET")
        existing_url = str(matches[0].get("browser_download_url", ""))
        verify_public_download(existing_url, digest, size)
        return existing_url

    release = api_json("POST", f"/repos/{PUBLIC_REPO}/releases", release_token, {
        "tag_name": tag,
        "name": "HMBY Save Editor V7.4f",
        "body": (
            "Automated V7.4f build. Python compile, builder --check, deterministic --build, "
            "Chromium and WebKit smoke QA passed.\n"
            f"SHA-256: {digest}\nBytes: {size}\nRun: {run_id}\n"
            "No personal save files or private test fixtures are included."
        ),
        "draft": False,
        "prerelease": False,
    })
    upload_url = release.get("upload_url", "")
    if not isinstance(upload_url, str) or "{?name,label}" not in upload_url:
        raise SafeFailure("RELEASE_UPLOAD_URL_INVALID")
    asset_url = upload_url.split("{", 1)[0] + "?" + urllib.parse.urlencode({"name": HTML_NAME})
    asset = api_json("POST", asset_url, release_token) if False else None
    raw = api_request("POST", asset_url, release_token, html_path.read_bytes(),
                      "application/octet-stream", limit=MAX_HTML_BYTES)
    try:
        asset = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        raise SafeFailure("RELEASE_ASSET_RESPONSE_INVALID") from None
    if not isinstance(asset, dict) or asset.get("name") != HTML_NAME or asset.get("size") != size:
        raise SafeFailure("RELEASE_ASSET_VERIFY_FAILED")
    download_url = str(asset.get("browser_download_url", ""))
    verify_public_download(download_url, digest, size)
    return download_url


def main() -> int:
    global OWNER, PRIVATE_REPO, PRIVATE_BRANCH, STATE_PATH, BASELINE_PATH
    global FROZEN_BUILDER_PATH, LOOKUP_PATH, PATCH_PATH, CURRENT_STAGE
    source_token = token("SOURCE_TOKEN")
    release_token = token("GITHUB_TOKEN")
    OWNER = os.environ.get("SOURCE_OWNER", "").strip()
    PRIVATE_REPO = os.environ.get("SOURCE_REPO", "").strip()
    PRIVATE_BRANCH = os.environ.get("SOURCE_BRANCH", "").strip()
    STATE_PATH = os.environ.get("SOURCE_STATE_PATH", "").strip()
    PATCH_PATH = os.environ.get("SOURCE_PATCH_PATH", "").strip()
    BASELINE_PATH = os.environ.get("SOURCE_BASELINE_PATH", "").strip()
    FROZEN_BUILDER_PATH = os.environ.get("SOURCE_FROZEN_BUILDER_PATH", "").strip()
    LOOKUP_PATH = os.environ.get("SOURCE_LOOKUP_PATH", "").strip()
    if not all((OWNER, PRIVATE_REPO, PRIVATE_BRANCH, STATE_PATH, PATCH_PATH,
                BASELINE_PATH, FROZEN_BUILDER_PATH, LOOKUP_PATH)):
        raise SafeFailure("SOURCE_CONFIGURATION_MISSING")
    if (not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", OWNER)
            or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", PRIVATE_REPO)
            or not re.fullmatch(r"[A-Za-z0-9_./-]{1,160}", PRIVATE_BRANCH)
            or any(path.startswith("/") or "\\" in path or ".." in path.split("/")
                   for path in (STATE_PATH, PATCH_PATH, BASELINE_PATH, FROZEN_BUILDER_PATH, LOOKUP_PATH))):
        raise SafeFailure("SOURCE_CONFIGURATION_INVALID")
    run_id = os.environ.get("GITHUB_RUN_ID", "manual")
    temp = Path(tempfile.mkdtemp(prefix="v74f-release-"))
    try:
        CURRENT_STAGE = "PRIVATE_STATE"
        print("V74F_STAGE_PRIVATE_STATE")
        target_sha = os.environ.get("TARGET_SHA", "").strip()
        if not re.fullmatch(r"[0-9a-f]{40}", target_sha):
            raise SafeFailure("TARGET_SHA_INVALID")
        target_commit = api_json("GET", f"/repos/{OWNER}/{PRIVATE_REPO}/commits/{target_sha}", source_token)
        if target_commit.get("sha") != target_sha:
            raise SafeFailure("TARGET_SHA_COMMIT_MISMATCH")
        branch_head = target_sha
        state_bytes, _ = fetch_private_file(STATE_PATH, branch_head, source_token)
        try:
            state = json.loads(state_bytes.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError):
            raise SafeFailure("PRIVATE_STATE_INVALID") from None
        expected_patch_sha = state.get("patch_blob_sha") if isinstance(state, dict) else None
        if (not isinstance(state, dict) or state.get("branch") != PRIVATE_BRANCH
                or state.get("active_patch") != PATCH_PATH
                or not isinstance(expected_patch_sha, str)
                or not re.fullmatch(r"[0-9a-f]{40}", expected_patch_sha)
                or state.get("head_sha") != EXPECTED_V74E_HEAD
                or state.get("verified_impl_sha") != "pending"
                or state.get("v74f", {}).get("patch_blob_sha") != expected_patch_sha):
            raise SafeFailure("PRIVATE_STATE_SCOPE_OR_PATCH_PIN_INVALID")
        v74e_head = state.get("head_sha")
        if not isinstance(v74e_head, str) or not re.fullmatch(r"[0-9a-f]{40}", v74e_head):
            raise SafeFailure("V74E_HEAD_PIN_INVALID")

        CURRENT_STAGE = "FETCH_FOUR_PINNED_INPUTS"
        print("V74F_STAGE_FETCH_FOUR_PINNED_INPUTS")
        baseline, baseline_sha = fetch_private_file(BASELINE_PATH, v74e_head, source_token)
        frozen_builder, frozen_sha = fetch_private_file(FROZEN_BUILDER_PATH, v74e_head, source_token)
        lookup, lookup_sha = fetch_private_file(LOOKUP_PATH, v74e_head, source_token)
        patch, patch_sha = fetch_private_file(PATCH_PATH, branch_head, source_token)
        if (baseline_sha != EXPECTED_BASELINE_BLOB or state.get("approved_html_blob") != baseline_sha
                or frozen_sha != FROZEN_BUILDER_BLOB or lookup_sha != EXPECTED_LOOKUP_BLOB
                or state.get("master_dict_blob") != lookup_sha or patch_sha != expected_patch_sha):
            raise SafeFailure("FOUR_INPUT_PIN_VALIDATION_FAILED")

        baseline_path = write_input(temp, BASELINE_PATH, baseline)
        frozen_path = write_input(temp, FROZEN_BUILDER_PATH, frozen_builder)
        lookup_path = write_input(temp, LOOKUP_PATH, lookup)
        patch_path = write_input(temp, PATCH_PATH, patch)
        root = patch_path.parents[3]
        if root != temp:
            raise SafeFailure("TEMP_TREE_DEPTH_INVALID")
        output = temp / "tools/save-editor" / HTML_NAME
        check_report = output.with_name("Save_Editor_v7.4f.self-audit.json")
        build_report = output.with_name("Save_Editor_v7.4f.build-audit.json")

        CURRENT_STAGE = "PY_COMPILE"
        print("V74F_STAGE_PY_COMPILE_AND_CHECK")
        import py_compile
        py_compile.compile(str(patch_path), cfile=str(temp / "patch_v74f.pyc"), doraise=True)
        CURRENT_STAGE = "PATCH_CHECK"
        common = [sys.executable, str(patch_path), "--input", str(baseline_path),
                  "--lookup", str(lookup_path), "--output", str(output)]
        checked = subprocess.run(common[:2] + ["--check"] + common[2:] + ["--report", str(check_report)],
                                 cwd=str(root), capture_output=True, text=True, check=False)
        if checked.returncode != 0 or output.exists() or not check_report.is_file():
            diagnostic = (checked.stderr or "") + "\\n" + (checked.stdout or "")
            safe_tokens = re.findall(r"\\bERR_[A-Z0-9_]{3,64}\\b", diagnostic)
            print("V74F_CHECK_DIAGNOSTIC " + (safe_tokens[0] if safe_tokens else "NO_SAFE_CODE"))
            raise SafeFailure("PATCH_CHECK_FAILED")

        CURRENT_STAGE = "BUILD"
        print("V74F_STAGE_BUILD")
        built = subprocess.run(common[:2] + ["--build"] + common[2:] + ["--report", str(build_report)],
                               cwd=str(root), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        if built.returncode != 0 or not output.is_file() or not build_report.is_file():
            raise SafeFailure("PATCH_BUILD_FAILED")
        data = output.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        report = json.loads(build_report.read_text(encoding="utf-8"))
        print("BUILT_OUTPUT_SHA256 " + digest)
        print("BUILT_OUTPUT_BYTES " + str(len(data)))
        print("BUILT_REPORT_DETERMINISTIC " + str(report.get("deterministic_sha256_match") is True))
        if (not data or len(data) >= MAX_HTML_BYTES or report.get("sha256") != digest
                or report.get("transformed_bytes") != len(data)
                or report.get("deterministic_runs") != 2
                or report.get("deterministic_sha256_match") is not True
                or report.get("output_emitted") is not True):
            raise SafeFailure("BUILT_HTML_SIZE_OR_DETERMINISM_MISMATCH")
        CURRENT_STAGE = "ZERO_LEAK"
        verify_zero_leak(data, (source_token, release_token),
                         (OWNER, PRIVATE_REPO, PRIVATE_BRANCH, STATE_PATH, PATCH_PATH,
                          BASELINE_PATH, FROZEN_BUILDER_PATH, LOOKUP_PATH))
        print("ZERO_LEAK_SCAN PASS")
        print("EXPECTED_ARTIFACT_SHA256_AND_BYTES PASS")

        CURRENT_STAGE = "PLAYWRIGHT_CHROMIUM"
        print("V74F_STAGE_PLAYWRIGHT_CHROMIUM")
        serve_and_smoke(output, "chromium")
        CURRENT_STAGE = "PLAYWRIGHT_WEBKIT"
        print("V74F_STAGE_PLAYWRIGHT_WEBKIT")
        serve_and_smoke(output, "webkit")

        CURRENT_STAGE = "PUBLISH_RELEASE"
        print("V74F_STAGE_PUBLISH_IMMUTABLE_RELEASE")
        url = publish_release(output, digest, len(data), release_token, run_id, patch_sha)
        if not url.startswith("https://"):
            raise SafeFailure("RELEASE_DOWNLOAD_URL_MISSING")
        print("V74F_AUTOMATION_PASS")
        print("OUTPUT_SHA256 " + digest)
        print("OUTPUT_BYTES " + str(len(data)))
        print("RELEASE_DOWNLOAD " + url)
        return 0
    finally:
        import shutil
        shutil.rmtree(temp, ignore_errors=True)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SafeFailure as exc:
        print("V74F_AUTOMATION_FAIL stage=" + CURRENT_STAGE + " code=" + exc.code, file=sys.stderr)
        raise SystemExit(1)
    except Exception as exc:
        wrapped = getattr(exc, "exc_value", None)
        syntax = exc if isinstance(exc, SyntaxError) else wrapped if isinstance(wrapped, SyntaxError) else None
        if syntax is not None:
            line = getattr(syntax, "lineno", 0) or 0
            offset = getattr(syntax, "offset", 0) or 0
            safe_line = str(line) if isinstance(line, int) and line > 0 else "NA"
            safe_offset = str(offset) if isinstance(offset, int) and offset > 0 else "NA"
            print("V74F_AUTOMATION_FAIL stage=" + CURRENT_STAGE +
                  " type=SyntaxError lineno=" + safe_line + " offset=" + safe_offset, file=sys.stderr)
        else:
            kind = type(exc).__name__
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,48}", kind):
                kind = "UnknownException"
            print("V74F_AUTOMATION_FAIL stage=" + CURRENT_STAGE + " type=" + kind, file=sys.stderr)
        raise SystemExit(1)
