#!/usr/bin/env python3
"""Private HMBY V7.4e browser shards. Never print save content or private identifiers."""
from __future__ import annotations
import contextlib, hashlib, io, json, os, re, runpy, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

WORK = Path("/tmp/ci_work")
MANIFEST = WORK / "manifest.json"

def quiet_build(manifest):
    state = json.loads(Path(manifest["state_file"]).read_text(encoding="utf-8"))
    patch = Path(manifest["patch_file"])
    baseline = Path(manifest["baseline_file"])
    lookup_entries = manifest.get("data_files") or []
    if not lookup_entries:
        raise RuntimeError("lookup")
    lookup = Path(lookup_entries[0]["local_path"])
    if not baseline.is_file() or not patch.is_file() or not lookup.is_file():
        raise RuntimeError("inputs")
    outputs = [WORK / "Save_Editor_v7.4e.a.html", WORK / "Save_Editor_v7.4e.b.html"]
    for output in outputs:
        argv = [str(patch), "--input", str(baseline), "--lookup", str(lookup),
                "--output", str(output), "--report", str(output.with_suffix(".audit.json"))]
        old_argv = sys.argv
        try:
            sys.argv = argv
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                runpy.run_path(str(patch), run_name="__main__")
        finally:
            sys.argv = old_argv
    data = [p.read_bytes() for p in outputs]
    hashes = [hashlib.sha256(item).hexdigest() for item in data]
    if hashes[0] != hashes[1] or data[0] != data[1]:
        raise RuntimeError("determinism")
    if len(data[0]) >= 4_200_000:
        raise RuntimeError("size")
    html = data[0].decode("utf-8")
    scripts = re.findall(r"<script\\b[^>]*>(.*?)</script\\s*>", html, flags=re.I | re.S)
    if not scripts:
        raise RuntimeError("scripts")
    for index, script in enumerate(scripts):
        js = WORK / ("inline-" + str(index) + ".js")
        js.write_text(script, encoding="utf-8")
        checked = subprocess.run(["node", "--check", str(js)], stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, check=False)
        if checked.returncode:
            raise RuntimeError("javascript")
    return outputs[0], Path(manifest["fixture_file"]).read_bytes(), state

def load_save(page, fixture):
    page.locator("#saveFileInput").set_input_files({
        "name": "tk_1.xml", "mimeType": "application/xml", "buffer": fixture
    })
    page.wait_for_function("""() => {
      const e=document.querySelector('#status');
      return !!e && e.textContent.includes('Đã nạp thành công file');
    }""", timeout=15000)

def core_test(browser, html, fixture):
    page = browser.new_page(viewport={"width":390,"height":844}, accept_downloads=True)
    try:
        page.goto(html.as_uri(), wait_until="domcontentloaded")
        load_save(page, fixture)
        assert page.locator("#v74e-toast.good").is_visible()
        before = page.evaluate("""() => ['#countMain','#countBytes','#countSlot','#recordList','#detailPanel']
          .map(s => {const e=document.querySelector(s);return e ? (s==='#recordList'||s==='#detailPanel'?e.innerText:e.textContent) : null;})""")
        page.locator("#saveFileInput").set_input_files({
            "name":"invalid.json","mimeType":"application/json","buffer":b'{"not":"save"}'
        })
        page.wait_for_function("() => document.querySelector('#v74e-toast.bad')?.textContent.includes('JSON')",timeout=5000)
        after = page.evaluate("""() => ['#countMain','#countBytes','#countSlot','#recordList','#detailPanel']
          .map(s => {const e=document.querySelector(s);return e ? (s==='#recordList'||s==='#detailPanel'?e.innerText:e.textContent) : null;})""")
        assert before == after
        page.locator("#v74e-confirm").click()
        assert page.locator("#v74e-toast.warn").is_visible()
        # Exercise one real editable numeric field when the fixture exposes one.
        page.locator('#moduleGrid [data-module="generals"]').click()
        page.locator("#recordList .record").first.click()
        inputs = page.locator("#detailPanel input")
        changed = False
        for i in range(inputs.count()):
            item = inputs.nth(i)
            if not item.is_visible():
                continue
            value = item.input_value()
            if re.fullmatch(r"\\d+", value or "") and int(value) < 2147483647:
                item.fill(str(int(value)+1))
                item.press("Tab")
                changed = True
                break
        if changed:
            page.wait_for_function("() => document.querySelector('#v74e-confirm')?.textContent.includes('thay đổi')",timeout=5000)
            detail = page.locator("#detailPanel")
            detail.evaluate("(e)=>{e.style.overflowY='auto';e.style.maxHeight='360px';e.scrollTop=120}")
            previous = detail.evaluate("(e)=>e.scrollTop")
            page.locator("#v74e-confirm").click()
            assert page.locator("#v74e-confirm").inner_text().startswith("✓ Đã xác nhận")
            assert detail.evaluate("(e)=>e.scrollTop") == previous
            page.wait_for_timeout(750)
            assert page.locator("#v74e-toast.warn").is_visible()
            page.wait_for_timeout(1400)
            assert not page.locator("#v74e-confirm").inner_text().startswith("✓")
    finally:
        page.close()

def slot_test(browser, html, fixture):
    page = browser.new_page(viewport={"width":390,"height":844}, accept_downloads=True)
    try:
        page.goto(html.as_uri(), wait_until="domcontentloaded")
        load_save(page, fixture)
        source_slot = page.locator("#countSlot").inner_text().strip()
        page.locator("#exportButton").click()
        assert page.locator("#v74e-slot-dialog").is_visible()
        assert page.locator("#v74e-slot-source").inner_text().strip() == source_slot
        for slot in range(1,11):
            page.locator("#v74e-slot-choice").select_option(str(slot))
            assert page.locator("#v74e-slot-filename").inner_text() == f"tk_{slot}.xml"
            with page.expect_download(timeout=15000) as info:
                page.locator("[data-slot-confirm]").click()
            download = info.value
            assert download.suggested_filename == f"tk_{slot}.xml"
            exported_path = download.path()
            exported = Path(exported_path).read_bytes()
            text = exported.decode("utf-8")
            assert re.search(r'<header\\b[^>]*\\bindex=["\\']'+str(slot)+r'["\\']',text,re.I)
            assert re.search(r'<tail\\b[^>]*\\bsize=["\\'][0-9a-f]+["\\'][^>]*\\bhash=["\\'][^"\\']+["\\']',text,re.I)
            assert len(exported) > 0
            page.locator("#exportButton").click()
    finally:
        page.close()

def landscape_test(browser, html, fixture):
    page = browser.new_page(viewport={"width":844,"height":390}, accept_downloads=True)
    try:
        page.goto(html.as_uri(), wait_until="domcontentloaded")
        load_save(page, fixture)
        assert page.locator("#detailPanel").count() == 1
        assert page.locator("#v74e-toast.good").is_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2")
        assert page.evaluate("document.documentElement.scrollHeight <= window.innerHeight + 2")
    finally:
        page.close()

def main():
    if not MANIFEST.is_file():
        raise RuntimeError("manifest")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    html, fixture, state = quiet_build(manifest)
    shard = sys.argv[1] if len(sys.argv)>1 else ""
    if shard == "static-build":
        print("PRIVATE_APP_TEST_PASS")
        return
    if shard not in {"mobile-portrait-core","mobile-portrait-slot","mobile-landscape-clean"}:
        raise RuntimeError("shard")
    with sync_playwright() as p:
        for engine in (p.chromium,p.webkit):
            browser = engine.launch()
            try:
                if shard == "mobile-portrait-core":
                    core_test(browser,html,fixture)
                elif shard == "mobile-portrait-slot":
                    slot_test(browser,html,fixture)
                else:
                    landscape_test(browser,html,fixture)
            finally:
                browser.close()
    print("PRIVATE_APP_TEST_PASS")

if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("ERR_PRIVATE_APP_TEST")
        raise SystemExit(1)
