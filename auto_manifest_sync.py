#!/usr/bin/env python3
"""Gate 11: atomically write sanitized CI status to the private state and work log."""
from __future__ import annotations
import base64
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

API = "https://api.github.com"
TIMEOUT = 25


class SyncError(Exception):
    def __init__(self, code: str):
        self.code = code


def env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise SyncError("CONFIG")
    return value


def api(method: str, path: str, payload: dict | None = None):
    token = env("SOURCE_TOKEN")
    body = None if payload is None else json.dumps(payload, separators=(",", ":")).encode()
    request = urllib.request.Request(
        API + path, data=body, method=method,
        headers={
            "Authorization": "Bearer " + token,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "sanitized-auto-manifest-sync",
            "Content-Type": "application/json",
            "Cache-Control": "no-cache",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            raw = response.read(2_000_000)
    except urllib.error.HTTPError as exc:
        raise SyncError("API_" + str(exc.code)) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise SyncError("API_UNAVAILABLE") from None
    if not raw:
        return {}
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        raise SyncError("API_RESPONSE") from None
    if not isinstance(value, dict):
        raise SyncError("API_RESPONSE")
    return value


def safe_path(value: str) -> str:
    parts = value.split("/")
    if value.startswith("/") or not parts or any(p in ("", ".", "..") for p in parts):
        raise SyncError("PATH")
    return "/".join(urllib.parse.quote(p, safe="") for p in parts)


def get_contents(repo: str, path: str, ref: str) -> tuple[str, str]:
    item = api("GET", f"/repos/{repo}/contents/{safe_path(path)}?ref={urllib.parse.quote(ref, safe='')}")
    if item.get("type") != "file" or not isinstance(item.get("sha"), str):
        raise SyncError("CONTENT_NOT_FILE")
    try:
        raw = base64.b64decode("".join(item.get("content", "").split()), validate=True)
        content = raw.decode("utf-8")
    except (ValueError, UnicodeError):
        raise SyncError("CONTENT_DECODE")
    return content, item["sha"]


def validate_state(state: dict, state_bytes: int) -> None:
    required = (
        "impl_sha", "head_sha", "verified_impl_sha", "ci_enabled",
        "last_failed_gate", "approved_html_blob", "master_dict_blob",
        "active_patch", "output_html", "last_qa_run", "locked_rules", "next_tasks",
    )
    if state_bytes >= 5120 or any(key not in state for key in required):
        raise SyncError("STATE_SCHEMA")
    if state.get("branch") != env("SOURCE_REF") or not isinstance(state.get("ci_enabled"), bool):
        raise SyncError("STATE_SCOPE")
    for key in ("impl_sha", "head_sha", "approved_html_blob", "master_dict_blob"):
        if not re.fullmatch(r"[0-9a-f]{40}", str(state.get(key, ""))):
            raise SyncError("STATE_SHA")
    verified = state.get("verified_impl_sha")
    if verified is not None and not re.fullmatch(r"[0-9a-f]{40}", str(verified)):
        raise SyncError("STATE_VERIFIED_SHA")
    if not isinstance(state.get("last_failed_gate"), str) or not isinstance(state.get("last_qa_run"), str):
        raise SyncError("STATE_STATUS")
    if not isinstance(state.get("locked_rules"), list) or not isinstance(state.get("next_tasks"), list):
        raise SyncError("STATE_LISTS")
    if not isinstance(state.get("active_patch"), str) or not isinstance(state.get("output_html"), str):
        raise SyncError("STATE_PATHS")
    lookup = state.get("lookup")
    if not isinstance(lookup, dict) or lookup.get("blob_sha") != state.get("master_dict_blob"):
        raise SyncError("STATE_LOOKUP")


def git_commit(repo: str, branch: str, parent_sha: str, state_path: str,
               state_text: str, log_path: str, log_text: str, message: str) -> str:
    ref_path = urllib.parse.quote("heads/" + branch, safe="/")
    ref = api("GET", f"/repos/{repo}/git/ref/{ref_path}")
    if ref.get("object", {}).get("sha") != parent_sha:
        raise SyncError("STALE_REF")
    parent = api("GET", f"/repos/{repo}/git/commits/{parent_sha}")
    base_tree = parent.get("tree", {}).get("sha")
    if not isinstance(base_tree, str):
        raise SyncError("PARENT_TREE")
    blobs = []
    for content in (state_text, log_text):
        blob = api("POST", f"/repos/{repo}/git/blobs", {"content": content, "encoding": "utf-8"})
        sha = blob.get("sha")
        if not isinstance(sha, str):
            raise SyncError("BLOB_CREATE")
        blobs.append(sha)
    tree = api("POST", f"/repos/{repo}/git/trees", {
        "base_tree": base_tree,
        "tree": [
            {"path": state_path, "mode": "100644", "type": "blob", "sha": blobs[0]},
            {"path": log_path, "mode": "100644", "type": "blob", "sha": blobs[1]},
        ],
    })
    tree_sha = tree.get("sha")
    if not isinstance(tree_sha, str):
        raise SyncError("TREE_CREATE")
    commit = api("POST", f"/repos/{repo}/git/commits", {
        "message": message, "tree": tree_sha, "parents": [parent_sha]
    })
    commit_sha = commit.get("sha")
    if not isinstance(commit_sha, str):
        raise SyncError("COMMIT_CREATE")
    api("PATCH", f"/repos/{repo}/git/refs/{ref_path}", {"sha": commit_sha, "force": False})
    return commit_sha


def main() -> int:
    try:
        repo = env("SOURCE_REPOSITORY")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
            raise SyncError("REPOSITORY")
        branch = env("SOURCE_REF")
        if not re.fullmatch(r"[A-Za-z0-9._/-]{1,200}", branch) or ".." in branch.split("/"):
            raise SyncError("BRANCH")
        state_path = env("SOURCE_STATE_PATH")
        log_path = env("SOURCE_LOG_PATH")
        if not re.fullmatch(r"[A-Za-z0-9_./-]{1,240}", state_path + log_path):
            raise SyncError("PATH")
        static_result = env("STATIC_BUILD_RESULT")
        browser_result = env("BROWSER_QA_RESULT")
        if os.environ.get("CI_ENABLED", "").lower() == "false":
            print("AUTO_MANIFEST_SYNC_OWNER_DISABLED_SKIP")
            return 0
        if os.environ.get("DEDUPE_SKIP", "").lower() == "true":
            print("AUTO_MANIFEST_SYNC_DEDUPE_SKIP")
            return 0

        branch_encoded = urllib.parse.quote(branch, safe="")
        branch_data = api("GET", f"/repos/{repo}/branches/{branch_encoded}")
        parent_sha = branch_data.get("commit", {}).get("sha")
        if not isinstance(parent_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", parent_sha):
            raise SyncError("BRANCH_HEAD")
        pinned_sha = os.environ.get("SOURCE_HEAD_SHA", "").strip()
        if pinned_sha and parent_sha != pinned_sha:
            print("AUTO_MANIFEST_SYNC_STALE_SOURCE_SKIP")
            return 0

        state_text, _ = get_contents(repo, state_path, parent_sha)
        state_raw = state_text.encode("utf-8")
        try:
            state = json.loads(state_text)
        except json.JSONDecodeError:
            raise SyncError("STATE_JSON")
        if not isinstance(state, dict):
            raise SyncError("STATE_JSON")
        validate_state(state, len(state_raw))
        if state.get("ci_enabled") is not True:
            print("AUTO_MANIFEST_SYNC_OWNER_DISABLED_SKIP")
            return 0

        source_patch = os.environ.get("SOURCE_PATCH_BLOB_SHA", "").strip()
        source_lookup = os.environ.get("SOURCE_LOOKUP_BLOB_SHA", "").strip()
        if source_patch:
            if not re.fullmatch(r"[0-9a-f]{40}", source_patch):
                raise SyncError("PATCH_BLOB_FORMAT")
            _, patch_sha_at_impl = get_contents(repo, state["active_patch"], state["impl_sha"])
            if patch_sha_at_impl != source_patch or patch_sha_at_impl != state.get("patch_blob_sha"):
                raise SyncError("IMPL_PATCH_MISMATCH")
        if source_lookup and source_lookup != state.get("master_dict_blob"):
            raise SyncError("LOOKUP_BLOB_MISMATCH")

        run_number = env("GITHUB_RUN_NUMBER")
        run_id = env("GITHUB_RUN_ID")
        all_pass = static_result == "success" and browser_result == "success"
        if all_pass:
            state["verified_impl_sha"] = state["impl_sha"]
            state["last_failed_gate"] = ""
            result_label = "PASS 4/4 (static-build + 3 browser shards)"
            status = "PASS"
        else:
            failures = []
            if static_result != "success":
                failures.append("static-build=" + static_result)
            if browser_result != "success":
                failures.append("browser-matrix=" + browser_result)
            state["last_failed_gate"] = "Run #" + run_number + ": " + "; ".join(failures)
            result_label = "FAIL " + "; ".join(failures)
            status = "FAIL"
        state["head_sha"] = pinned_sha or parent_sha
        state["last_qa_run"] = "Run #" + run_number + " (ID " + run_id + "): " + result_label
        state_text_new = json.dumps(state, ensure_ascii=False, indent=2) + "\n"
        if len(state_text_new.encode("utf-8")) >= 5120:
            raise SyncError("STATE_SIZE")

        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        log_text, _ = get_contents(repo, log_path, parent_sha)
        log_line = (
            "\n- " + stamp + " — Run #" + run_number + " / " + run_id
            + ": " + status + "; static-build=" + static_result
            + "; browser-matrix=" + browser_result
            + "; impl_sha=" + state["impl_sha"] + "; source_head_sha=" + state["head_sha"]
            + " [skip ci]\n"
        )
        commit_message = "chore: Auto-Manifest Sync Run #" + run_number + " " + status + " [skip ci]"
        new_sha = git_commit(repo, branch, parent_sha, state_path, state_text_new,
                             log_path, log_text + log_line, commit_message)
        print("AUTO_MANIFEST_SYNC_" + status + " " + new_sha)
        return 0
    except SyncError as exc:
        print("ERR_AUTO_MANIFEST_SYNC_" + exc.code)
        return 1
    except Exception:
        print("ERR_AUTO_MANIFEST_SYNC_UNCLASSIFIED")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
