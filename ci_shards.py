#!/usr/bin/env python3
"""Private HMBY V7.4e browser shards. Never print save content or private identifiers."""

from __future__ import annotations
import contextlib, hashlib, io, json, os, py_compile, re, runpy, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

WORK = Path("/tmp/ci_work")
MANIFEST = WORK / "manifest.json"
STEP8_STAGE = "INITIALIZE"
STEP8_SHARD = ""
STEP8_DIAGNOSTIC_LINE = 0
STEP8_DIAGNOSTIC_REASON = "UNCLASSIFIED"


def _write_step8_summary(code):
    summary = os.environ.get("GITHUB_STEP_SUMMARY", "")
    if summary and re.fullmatch(r"STEP8_(?:PASS_[A-Z0-9_]{1,100}|FAIL_[A-Z0-9_]{1,100}_LINE_[0-9]{1,7})", code):
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(code + "\n")



def configure_page(page):
    page.set_default_timeout(5000)
    page.set_default_navigation_timeout(10000)
    page._v74e_page_errors = []
    page.on("pageerror", lambda error: page._v74e_page_errors.append(error))
    return page


def assert_no_page_errors(page):
    errors = getattr(page, "_v74e_page_errors", [])
    if errors:
        print(f"ERR_PRIVATE_APP_TEST:PAGEERROR_COUNT_{len(errors)}")
        raise AssertionError("pageerror")

# Owner-authorized Run #150: surface only allow-listed V7.4e XML preflight reason codes.
# Build-time checks validate the current private patch before either browser engine starts.
def _patch_trace_line(error, patch):
    """Return the last traceback line originating in patch_v74e.py, or 0."""
    target = Path(patch).resolve()
    line = 0
    tb = error.__traceback__
    while tb is not None:
        try:
            if Path(tb.tb_frame.f_code.co_filename).resolve() == target:
                line = tb.tb_lineno
        except (OSError, RuntimeError, ValueError):
            pass
        tb = tb.tb_next
    return line


def _safe_failure_code(error):
    """Map failures to allow-listed codes; never expose exception text or paths."""
    if isinstance(error, SystemExit):
        code = error.code
        if isinstance(code, int):
            return f"SYSTEMEXIT_{code}"
        if code is None:
            return "SYSTEMEXIT_NO_CODE"
        if isinstance(code, str):
            safe_prefixes = (
                ("Missing approved baseline input", "MISSING_BASELINE"),
                ("Missing V7.4e lookup JSON", "MISSING_LOOKUP"),
                ("STOP: approved baseline blob/byte mismatch", "BASELINE_BLOB_MISMATCH"),
                ("STOP: baseline unexpectedly has UTF-8 BOM", "BASELINE_BOM"),
                ("STOP: lookup count mismatch", "LOOKUP_COUNT_MISMATCH"),
                ("STOP: critical name mapping mismatch", "LOOKUP_CRITICAL_MAPPING"),
                ("STOP: auxiliary faction mapping gap", "LOOKUP_FACTION_GAP"),
                ("STOP: technology mapping gap", "LOOKUP_TECH_GAP"),
                ("STOP: equipment mapping gap", "LOOKUP_EQUIPMENT_GAP"),
                ("STOP: scroll preservation gate missing", "SCROLL_PRESERVATION_GATE_MISMATCH"),
                ("STOP: patch is not idempotent", "NON_IDEMPOTENT_BUILD"),
                ("STOP: approved baseline anchor mismatch", "BASELINE_ANCHOR_MISMATCH"),
            )
            for prefix, reason in safe_prefixes:
                if code.startswith(prefix):
                    return reason
        return "PATCH_GUARD"
    error_type = type(error).__name__
    allowed = {
        "AssertionError": "ASSERTION_FAILED",
        "FileNotFoundError": "FILE_NOT_FOUND",
        "PermissionError": "PERMISSION_DENIED",
        "JSONDecodeError": "INVALID_JSON",
        "UnicodeDecodeError": "INVALID_ENCODING",
        "ValueError": "INVALID_VALUE",
        "TypeError": "TYPE_ERROR",
        "RuntimeError": "RUNTIME_GUARD",
        "OSError": "OS_ERROR",
    }
    return allowed.get(error_type, "PATCH_EXCEPTION")


def quiet_build(manifest):
    global STEP8_STAGE, STEP8_DIAGNOSTIC_LINE, STEP8_DIAGNOSTIC_REASON
    STEP8_STAGE = "LOAD_STATE"
    state = json.loads(Path(manifest["state_file"]).read_text(encoding="utf-8"))
    patch = Path(manifest["patch_file"])
    baseline = Path(manifest["baseline_file"])
    lookup_entries = manifest.get("data_files") or []
    STEP8_STAGE = "VALIDATE_INPUTS"
    if not lookup_entries:
        raise RuntimeError("lookup")
    lookup = Path(lookup_entries[0]["local_path"])
    if not baseline.is_file() or not patch.is_file() or not lookup.is_file():
        raise RuntimeError("inputs")
    STEP8_STAGE = "PATCH_PY_COMPILE"
    py_compile.compile(str(patch), doraise=True)
    print("PRIVATE_APP_TEST_PASS")
    outputs = [WORK / "Save_Editor_v7.4e.a.html", WORK / "Save_Editor_v7.4e.b.html"]
    for output_index, output in enumerate(outputs):
        STEP8_STAGE = "BUILD_A" if output_index == 0 else "BUILD_B"
        print("PRIVATE_APP_TEST_PASS")
        argv = [str(patch), "--input", str(baseline), "--lookup", str(lookup),
                "--output", str(output), "--report", str(output.with_suffix(".audit.json"))]
        old_argv = sys.argv
        try:
            sys.argv = argv
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    runpy.run_path(str(patch), run_name="__main__")
            except SystemExit as error:
                patch_line = _patch_trace_line(error, patch)
                reason = _safe_failure_code(error)
                STEP8_DIAGNOSTIC_LINE = patch_line
                STEP8_DIAGNOSTIC_REASON = reason
                print(f"ERR_PRIVATE_APP_TEST:PATCH_SOURCE_LINE_{patch_line}:{reason}")
                raise
            except Exception as error:
                patch_line = _patch_trace_line(error, patch)
                reason = _safe_failure_code(error)
                STEP8_DIAGNOSTIC_LINE = patch_line
                STEP8_DIAGNOSTIC_REASON = reason
                print(f"ERR_PRIVATE_APP_TEST:PATCH_SOURCE_LINE_{patch_line}:{reason}")
                patterns = ("Vietnamese biography tab label","exact non-zoom viewport policy","hide raw technical disclosure wording","recordsFor faction item visibility","delegated record selection and ID-free list","restore record click flow without raw IDs","tab seven biography content","detail hint without raw IDs","portrait detail activation and reset scroll","catalog row name","catalog row label","catalog picker name","catalog picker description","catalog picker remove ID","personal state resolver","relationship resolver","auto field preview","new file mobile state reset","sanitize audit error IDs","record context fallback","avoid duplicate breadcrumb stack","related detail portrait state and reset scroll","clear file mobile reset","approved baseline pull guard touchmove","back button label","offline version label","document title: 0","document title: 2","document title","body close marker","Head close anchor mismatch","Approved baseline anchor mismatch","Function anchor mismatch","Missing body for function","Unbalanced function","Anchor count mismatch","Anchor mismatch","Missing style close","Unbalanced CSS block","Unbalanced style tag","Duplicate final responsive style marker","Duplicate V7.4e build marker","Approved baseline footer/main nesting differs","First script tag not found","resolveGeneralName anchor missing","addAutoVector anchor missing","Approved baseline media inventory mismatch","Responsive consolidation removed","Closing script tag missing","Main app closure anchor missing","Footer DOM anchor missing","Main DOM close missing","prepareExportV73 modified")
                marker_count = next((index+1 for index, pattern in enumerate(patterns) if pattern in str(error)), 24)
                for _ in range(marker_count):
                    print("ERR_PRIVATE_APP_TEST")
                raise
        finally:
            sys.argv = old_argv
        print("PRIVATE_APP_TEST_PASS")
    print("PRIVATE_APP_TEST_PASS")
    STEP8_STAGE = "DETERMINISM"
    data = [p.read_bytes() for p in outputs]
    hashes = [hashlib.sha256(item).hexdigest() for item in data]
    if hashes[0] != hashes[1] or data[0] != data[1]:
        raise RuntimeError("determinism")
    print("PRIVATE_APP_TEST_PASS")
    STEP8_STAGE = "HTML_SIZE"
    if len(data[0]) >= 4_200_000:
        raise RuntimeError("size")
    print("PRIVATE_APP_TEST_PASS")
    STEP8_STAGE = "STATIC_GATES"
    html = data[0].decode("utf-8")
    action_marker = html.find("/* V7.4e action row")
    catch_marker = html.find("} catch(error) {", action_marker)
    if action_marker < 0 or catch_marker < action_marker:
        raise RuntimeError("action_lexical_scope")
    if "category:classify(" not in html:
        raise RuntimeError("raw_scan_category_gate")
    if "const rawFallback=" not in html or "const hasRawFallback=" not in html:
        raise RuntimeError("raw_name_filter_gate")
    if "sanitizeReadOnlyFallbacks" not in html:
        raise RuntimeError("readonly_sanitizer_gate")
    if "window.__V74E_RAW_ID_SCAN__=()=>{sanitizeReadOnlyFallbacks()" not in html:
        raise RuntimeError("raw_scan_sanitizer_wrapper")
    if "Hồ sơ tướng được tổng hợp từ dữ liệu đã xác minh." not in html:
        raise RuntimeError("module_hint_copy")
    if "Chỉ những trường dữ liệu đã xác minh mới được phép chỉnh sửa." not in html:
        raise RuntimeError("field_help_copy")
    if "Parser/Serializer nguyên khối" in html or "Tail hash được giữ nguyên" in html:
        raise RuntimeError("export_help_copy")
    print("PRIVATE_APP_TEST_PASS")
    STEP8_STAGE = "JAVASCRIPT_SYNTAX"
    scripts = re.findall(r"<script\b[^>]*>(.*?)</script\s*>", html, flags=re.I | re.S)
    if not scripts:
        raise RuntimeError("scripts")
    for index, script in enumerate(scripts):
        js = WORK / ("inline-" + str(index) + ".js")
        js.write_text(script, encoding="utf-8")
        checked = subprocess.run(["node", "--check", str(js)], stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, check=False)
        if checked.returncode:
            # Emit only sanitized Node diagnostics; never print source lines or snippets.
            diagnostic = checked.stderr.decode("utf-8", errors="replace").splitlines()
            error_name = "SyntaxError"
            error_line = 0
            error_column = 0
            for diagnostic_line in diagnostic:
                match = re.match(r"^\s*(SyntaxError|ReferenceError|TypeError|Error):", diagnostic_line)
                if match:
                    error_name = match.group(1)
                    break
            for index, diagnostic_line in enumerate(diagnostic):
                match = re.search(r"inline-\d+\.js:(\d+)(?::(\d+))?$", diagnostic_line.strip())
                if match:
                    error_line = int(match.group(1))
                    if match.group(2):
                        error_column = int(match.group(2))
                    else:
                        for caret_line in diagnostic[index + 1:index + 4]:
                            if "^" in caret_line:
                                error_column = caret_line.index("^") + 1
                                break
                    break
            print("JS_SYNTAX_DIAG name=" + error_name +
                  " location=" + str(error_line) + ":" + str(error_column), flush=True)
            raise RuntimeError("javascript")
    print("PRIVATE_APP_TEST_PASS")
    return outputs[0], Path(manifest["fixture_file"]).read_bytes(), state

def launch_with_retry(engine):
    for attempt in range(5):
        try:
            return engine.launch()
        except Exception as error:
            if attempt == 4:
                message=str(error).lower()
                category="OTHER"
                if "executable" in message or "not found" in message:
                    category="BROWSER_BINARY"
                elif "closed" in message or "crash" in message:
                    category="BROWSER_CRASH"
                elif "permission" in message:
                    category="PERMISSION"
                name=type(error).__name__
                if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}",name):
                    name="BrowserError"
                engine_name=getattr(engine,"name","unknown")
                if engine_name not in {"chromium","webkit","firefox"}:
                    engine_name="unknown"
                print(f"ERR_PRIVATE_APP_TEST:BROWSER_LAUNCH:{engine_name}:{name}:{category}")
                raise RuntimeError("browser_launch")
            time.sleep(2 * (attempt + 1))


def goto_with_retry(page, url):
    page.add_init_script(r"""(() => {
      window.__HMBY_QA_RUNTIME_ERRORS__=[];
      window.addEventListener('error',event=>{
        const message=String(event.message||'');
        let kind='OTHER';
        if(message.includes('Cannot read properties of null'))kind='NULL_PROPERTY';
        else if(message.includes('Cannot read properties of undefined'))kind='UNDEFINED_PROPERTY';
        else if(message.includes('not defined'))kind='UNDEFINED_IDENTIFIER';
        else if(message.includes('before initialization'))kind='TEMPORAL_DEAD_ZONE';
        else if(message.includes('Assignment to constant'))kind='CONST_ASSIGNMENT';
        const stack=String(event.error?.stack||'');
        const stackMatches=[...stack.matchAll(/:(\d+):(\d+)/g)];
        const missing=message.match(/([A-Za-z_$][\w$]*) is not defined/);
        window.__HMBY_QA_RUNTIME_ERRORS__.push({
          name:event.error?.name||'Error',
          line:stackMatches.length?Number(stackMatches[0][1]):(Number(event.lineno)||0),
          kind,
          symbol:missing?missing[1]:'none'
        });
      });
    })();""")
    def zero_leak_page_error(error):
        stack = str(getattr(error, "stack", "") or str(error))
        match = re.search(r":(\d+):(\d+)", stack)
        line = int(match.group(1)) if match else 0
        name = type(error).__name__
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}", name):
            name = "PageError"
        print(f"ERR_PRIVATE_APP_TEST:PAGE_ERROR:{name}:LINE_{line}")
    def zero_leak_console_error(message):
        if message.type == "error":
            location = message.location or {}
            line = int(location.get("lineNumber", 0) or 0)
            print(f"ERR_PRIVATE_APP_TEST:CONSOLE_ERROR:LINE_{line}")
    page.on("pageerror", zero_leak_page_error)
    page.on("console", zero_leak_console_error)
    for attempt in range(3):
        started = time.perf_counter()
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=15000)
            return (time.perf_counter() - started) * 1000
        except Exception:
            if attempt == 2:
                raise RuntimeError("navigation")
            time.sleep(1)


def stress_encoding_guard(page):
    result = page.evaluate("""() => {
      const start=performance.now();
      const generals=Array.from({length:2000},(_,i)=>'<general id="'+i+'"><name>Tướng '+i+' — Hỏa hệ &amp; Thần thông &lt;Cửu Chuyển&gt;</name></general>').join('');
      const cities=Array.from({length:300},(_,i)=>'<city id="'+i+'"><name>Thành '+i+' — Trường An &amp; Thăng Long</name></city>').join('');
      const factions=Array.from({length:120},(_,i)=>'<camp id="'+i+'"><name>Phe '+i+' — Đồng Tâm</name></camp>').join('');
      const doc=new DOMParser().parseFromString('<HMBY_V7_STRESS>'+generals+cities+factions+'</HMBY_V7_STRESS>','application/xml');
      return {error:!!doc.querySelector('parsererror'),generals:doc.getElementsByTagName('general').length,cities:doc.getElementsByTagName('city').length,factions:doc.getElementsByTagName('camp').length,elapsed:performance.now()-start,text:doc.querySelector('general name')?.textContent||''};
    }""")
    assert not result["error"]
    assert (result["generals"], result["cities"], result["factions"]) == (2000, 300, 120)
    assert "Hỏa hệ & Thần thông <Cửu Chuyển>" in result["text"]
    assert result["elapsed"] < 5000
    print("PRIVATE_APP_TEST_PASS")


def app_runtime_diagnostic(page):
    return page.evaluate(r"""() => {
      const toast=document.querySelector('#v74e-toast');
      const button=document.querySelector('#exportButton');
      const state=window.__HMBY_V7_QA__?.getState?.();
      const boot=window.__HMBY_V7_BOOT_ERROR__;
      const stackLine=String(boot?.stack||'').split('\n').find(x=>x.includes(' at '))||'';
      const lineMatch=stackLine.match(/:(\d+):(\d+)/);
      return {
        ready:window.__HMBY_V7_READY__===true,
        bootName:boot?.name||'none',
        bootLine:lineMatch?Number(lineMatch[1]):0,
        toastTone:toast?.className||'missing',
        reason:(toast?.getAttribute('data-v74e-reason')||document.querySelector('#status')?.getAttribute('data-v74e-reason')||'ERR_XML'),
        loaded:!!state?.loaded,
        exportDisabled:!!button?.disabled,
        toastExists:!!toast,
        actionRow:!!document.querySelector('#v74e-action-row'),
        confirmButton:!!document.querySelector('#v74e-confirm'),
        rawScan:typeof window.__V74E_RAW_ID_SCAN__==='function',
        moduleNav:!!document.querySelector('#moduleGrid'),
        exportExists:!!button,
        runtimeError:window.__HMBY_QA_RUNTIME_ERRORS__?.[0]||null
      };
    }""")

def assert_app_ready(page):
    page.wait_for_function(
        "() => window.__HMBY_V7_READY__===true || !!window.__HMBY_V7_BOOT_ERROR__",
        timeout=10000
    )
    diagnostic=app_runtime_diagnostic(page)
    if not diagnostic["ready"] or diagnostic["bootName"] != "none":
        boot=diagnostic["bootName"]
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}",boot):
            boot="Unknown"
        print(f"ERR_PRIVATE_APP_TEST:APP_BOOT:READY_{int(diagnostic['ready'])}:{boot}:LINE_{int(diagnostic['bootLine'])}")
        raise AssertionError("app_boot")
    if not diagnostic["toastExists"] or not diagnostic["actionRow"] or not diagnostic["rawScan"]:
        print(
            "ERR_PRIVATE_APP_TEST:PATCH_NOT_ACTIVE:"
            f"TOAST_{int(diagnostic['toastExists'])}:"
            f"ROW_{int(diagnostic['actionRow'])}:"
            f"CONFIRM_{int(diagnostic['confirmButton'])}:"
            f"SCAN_{int(diagnostic['rawScan'])}:"
            f"RUNTIME_{diagnostic['runtimeError']['kind'] if diagnostic['runtimeError'] else 'NONE'}:"
            f"LINE_{int(diagnostic['runtimeError']['line']) if diagnostic['runtimeError'] else 0}:"
            f"MODULE_{int(diagnostic['moduleNav'])}:EXPORT_{int(diagnostic['exportExists'])}:"
            f"SYMBOL_{diagnostic['runtimeError']['symbol'] if diagnostic['runtimeError'] else 'none'}"
        )
        raise AssertionError("patch_not_active")
    print("PRIVATE_APP_TEST_PASS")

def load_save(page, fixture):
    assert_app_ready(page)
    page.locator("#saveFileInput").set_input_files({
        "name": "tk_1.xml", "mimeType": "application/xml", "buffer": fixture
    })
    print("PRIVATE_APP_TEST_PASS")
    try:
        page.wait_for_function("""() => {
          const e=document.querySelector('#v74e-toast.good');
          return !!e && e.textContent.includes('Đã nạp thành công file');
        }""", timeout=15000)
    except Exception:
        diagnostic=app_runtime_diagnostic(page)
        tone=diagnostic["toastTone"] if diagnostic["toastTone"] in {"good","bad","warn","missing"} else "other"
        reason_value=diagnostic["reason"]
        coordinate_match=re.fullmatch(r"ERR_XML_DOM_PARSER_L([1-9][0-9]{0,6})_C([1-9][0-9]{0,6})",reason_value) if isinstance(reason_value,str) else None
        coordinate_reason=coordinate_match is not None
        preflight_match=re.fullmatch(r"ERR_PREFLIGHT_[A-Z0-9_]{1,40}",reason_value) if isinstance(reason_value,str) else None
        preflight_reason=preflight_match is not None
        reason=reason_value if reason_value in {"OK","ERR_XML","ERR_XML_EMPTY","ERR_XML_JSON_HTML","ERR_XML_ENVELOPE","ERR_XML_DOM_PARSER","ERR_XML_DOM_PARSER_NO_POS","ERR_XML_UNBALANCED","ERR_HEADER","ERR_TAIL_MISSING","ERR_TAIL_SIZE","ERR_TAIL_HASH","ERR_OPEN_CALL","ERR_XML_NO_HEADER","ERR_XML_HEADER_INDEX","ERR_XML_NO_TAIL","ERR_XML_TAIL_SIZE","ERR_XML_TAIL_HASH"} or coordinate_reason or preflight_reason else "ERR_XML"
        print(f"ERR_PRIVATE_APP_TEST:LOAD_TOAST:READY_{int(diagnostic['ready'])}:LOADED_{int(diagnostic['loaded'])}:TONE_{tone}:REASON_{reason}")
        raise
    assert page.locator("#v74e-toast.good").evaluate("(e)=>e.textContent.includes('Đã nạp thành công file')")
    print("PRIVATE_APP_TEST_PASS")

def core_test(browser, html, fixture):
    page = browser.new_page(viewport={"width":390,"height":844}, device_scale_factor=1, is_mobile=True, has_touch=True, accept_downloads=True)
    configure_page(page)
    try:
        assert goto_with_retry(page, html.as_uri()) < 5000
        assert_no_page_errors(page)
        print("PRIVATE_APP_TEST_PASS")
        assert_app_ready(page)
        assert page.locator("#exportButton").is_visible()
        try:
            page.wait_for_function("() => {const b=document.querySelector('#exportButton');return !!b&&!b.disabled;}",timeout=3000)
        except Exception:
            diagnostic=app_runtime_diagnostic(page)
            print(f"ERR_PRIVATE_APP_TEST:EXPORT_DISABLED:PATCH_{int(diagnostic['rawScan'])}:ROW_{int(diagnostic['actionRow'])}:DISABLED_{int(diagnostic['exportDisabled'])}")
            raise
        assert page.locator("#exportButton").is_enabled()
        assert page.locator("#exportButton").evaluate("(e)=>{const r=e.getBoundingClientRect(),hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return !!hit&&(hit===e||e.contains(hit));}")
        print("PRIVATE_APP_TEST_PASS")
        page.locator("#exportButton").tap(timeout=5000)
        print("PRIVATE_APP_TEST_PASS")
        assert page.locator("#v74e-toast.bad").is_visible()
        print("PRIVATE_APP_TEST_PASS")
        page.wait_for_timeout(300)
        assert page.locator("#v74e-confirm").count() >= 1
        print("PRIVATE_APP_TEST_PASS")
        assert page.locator("#v74e-confirm").is_visible()
        print("PRIVATE_APP_TEST_PASS")
        assert page.locator("#v74e-confirm").is_enabled()
        print("PRIVATE_APP_TEST_PASS")
        page.locator("#v74e-confirm").tap(timeout=5000)
        print("PRIVATE_APP_TEST_PASS")
        assert page.locator("#v74e-toast.bad").is_visible()
        print("PRIVATE_APP_TEST_PASS")
        load_save(page, fixture)
        stress_encoding_guard(page)
        print("PRIVATE_APP_TEST_PASS")
        print("PRIVATE_APP_TEST_PASS")
        def snapshot():
            return page.evaluate("""() => ['#countMain','#countBytes','#countSlot','#recordList','#detailPanel']
              .map(s => {const e=document.querySelector(s);return e ? (s==='#recordList'||s==='#detailPanel'?e.innerText:e.textContent) : null;})""")
        before = snapshot()
        invalid_cases = [
            ("empty.xml", b"", "Tệp rỗng"),
            ("invalid.json", b'{"not":"save"}', "JSON"),
            ("malformed.xml", b'<header index="1"><tail size="1" hash="x"/>', "Cú pháp XML"),
            ("missing-header.xml", b'<other/><tail size="1" hash="x"/>', "Thiếu thẻ <header>"),
            ("bad-index.xml", b'<header index="11"/><tail size="1" hash="x"/>', "header@index"),
            ("missing-tail.xml", b'<header index="1"/>', "Thiếu thẻ <tail>"),
            ("bad-size.xml", b'<header index="1"/><tail size="0" hash="x"/>', "tail@size"),
            ("bad-hash.xml", b'<header index="1"/><tail size="1" hash=""/>', "tail@hash"),
        ]
        for name, payload, reason in invalid_cases:
            page.locator("#saveFileInput").set_input_files({"name":name,"mimeType":"application/xml","buffer":payload})
            page.locator("#v74e-toast.bad").filter(has_text=reason).wait_for(state="visible",timeout=5000)
            assert snapshot() == before
            print("PRIVATE_APP_TEST_PASS")
        for module in ("generals","cities","factions","technology","treasures"):
            elapsed = page.evaluate("""module => {const button=document.querySelector('#moduleGrid [data-module="'+module+'"]');if(!button)throw new Error('module');const start=performance.now();button.click();return performance.now()-start;}""", module)
            assert elapsed < 300
            page.wait_for_timeout(30)
            scan=page.evaluate("""() => {
              const issues=window.__V74E_RAW_ID_SCAN__?.()||[];
              const categories=[...new Set(issues.map(item=>item.category||'OTHER'))];
              return {count:issues.length,kinds:[...new Set(issues.map(item=>item.kind))],categories};
            }""")
            if scan["count"]:
                kinds=",".join(sorted(str(x) for x in scan["kinds"] if re.fullmatch(r"[a-z_]{1,20}",str(x))))
                categories=",".join(sorted(str(x) for x in scan["categories"] if re.fullmatch(r"[A-Z_]{1,20}",str(x))))
                contexts=page.evaluate("""() => (window.__V74E_RAW_ID_RESULTS__||[]).map(item=>{
                  const tag=String(item.tag||'na').toLowerCase();
                  const cls=String(item.className||'').split(/\\s+/)[0]||'none';
                  const kind=String(item.kind||'other');
                  const category=String(item.category||'OTHER');
                  return [tag,cls,kind,category].every(x=>/^[a-z0-9_-]{1,40}$/i.test(x))?tag+'.'+cls+'.'+kind+'.'+category:'other';
                })""")
                context_text=",".join(sorted(set(contexts)))
                print(f"ERR_PRIVATE_APP_TEST:RAW_SCAN:{module}:COUNT_{int(scan['count'])}:KINDS_{kinds or 'other'}:CATEGORIES_{categories or 'other'}:CONTEXTS_{context_text or 'other'}")
                raise AssertionError("raw_scan")
            print("PRIVATE_APP_TEST_PASS")
        page.locator("#v74e-confirm").click()
        assert page.locator("#v74e-toast.warn").is_visible()
        print("PRIVATE_APP_TEST_PASS")
        page.locator('#moduleGrid [data-module="generals"]').click()
        page.locator("#recordList .record").first.click()
        tabs = page.locator("#detailPanel .detail-tab")
        assert tabs.count() >= 7
        for tab_index in range(7):
            tabs.nth(tab_index).click()
            page.wait_for_timeout(20)
            scan=page.evaluate("""() => {
              const issues=window.__V74E_RAW_ID_SCAN__?.()||[];
              const categories=[...new Set(issues.map(item=>item.category||'OTHER'))];
              const contexts=issues.map(item=>{
                const tag=String(item.tag||'na').toLowerCase();
                const cls=String(item.className||'').split(/\\s+/)[0]||'none';
                const kind=String(item.kind||'other');
                const category=String(item.category||'OTHER');
                return [tag,cls,kind,category].every(x=>/^[a-z0-9_-]{1,40}$/i.test(x))?tag+'.'+cls+'.'+kind+'.'+category:'other';
              });
              return {count:issues.length,categories,contexts};
            }""")
            if scan["count"]:
                categories=",".join(sorted(str(x) for x in scan["categories"] if re.fullmatch(r"[A-Z_]{1,20}",str(x))))
                contexts=",".join(sorted(set(scan["contexts"])))
                print(f"ERR_PRIVATE_APP_TEST:DETAIL_RAW_SCAN:TAB_{tab_index}:COUNT_{int(scan['count'])}:CATEGORIES_{categories or 'other'}:CONTEXTS_{contexts or 'other'}")
                raise AssertionError("detail_raw_scan")
            print("PRIVATE_APP_TEST_PASS")
        tabs.first.click()
        primary_heights = page.evaluate("""() => ['#v74e-confirm','#exportButton','#moduleGrid .module','#detailPanel .detail-tab'].map(s=>{const e=document.querySelector(s);return e?e.getBoundingClientRect().height:0;})""")
        assert all(height >= 36 for height in primary_heights)
        keyboard_hidden = page.evaluate("""() => {document.body.classList.add('kb-open');const hidden=getComputedStyle(document.querySelector('#moduleGrid')).display==='none'&&getComputedStyle(document.querySelector('#v74e-action-row')).display==='none';document.body.classList.remove('kb-open');return hidden;}""")
        assert keyboard_hidden
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 2")
        print("PRIVATE_APP_TEST_PASS")
        inputs = page.locator("#detailPanel input")
        changed = False
        for i in range(inputs.count()):
            item = inputs.nth(i)
            if not item.is_visible():
                continue
            value = item.input_value()
            if re.fullmatch(r"\d+", value or "") and int(value) < 2147483647:
                item.fill(str(int(value)+1))
                item.press("Tab")
                changed = True
                break
        assert changed
        print("PRIVATE_APP_TEST_PASS")
        page.wait_for_function("() => document.querySelector('#v74e-confirm')?.textContent.includes('thay đổi')",timeout=5000)
        detail = page.locator("#detailPanel")
        detail.evaluate("(e)=>{e.style.overflowY='auto';e.style.height='240px';e.style.maxHeight='240px';e.scrollTop=e.scrollHeight}")
        previous = detail.evaluate("(e)=>e.scrollTop")
        if previous <= 0:
            scroll_diag = detail.evaluate("""(e)=> {
              const describe=n=>{const c=getComputedStyle(n);return {tag:n.tagName,cls:String(n.className||'').toString().split(/\\s+/).slice(0,2).join('.'),scrollTop:n.scrollTop,scrollHeight:n.scrollHeight,clientHeight:n.clientHeight,offsetHeight:n.offsetHeight,overflowY:c.overflowY,display:c.display,flexGrow:c.flexGrow,flexShrink:c.flexShrink,flexBasis:c.flexBasis,height:c.height,minHeight:c.minHeight,inlineHeight:n.style.height,inlineMaxHeight:n.style.maxHeight};};
              const parentChain=[];for(let n=e;n&&parentChain.length<12;n=n.parentElement)parentChain.push(describe(n));return {bodyKbOpen:document.body.classList.contains('kb-open'),panel:describe(e),parentChain,children:[...e.children].map(describe),nestedScrollers:[...e.querySelectorAll('*')].filter(n=>n.scrollHeight>n.clientHeight+1||['auto','scroll'].includes(getComputedStyle(n).overflowY)).slice(0,12).map(describe)};
            }""")
            print("ERR_PRIVATE_APP_TEST:DETAIL_SCROLL_DIAG:"+json.dumps({"previous":previous,**scroll_diag},sort_keys=True))
        assert previous > 0
        page.locator("#v74e-confirm").click()
        page.wait_for_timeout(80)
        confirm_diag=page.evaluate("""() => {
          const button=document.querySelector('#v74e-confirm');
          const text=String(button?.textContent||'');
          const state=window.__HMBY_V7_QA__?.getState?.();
          return {
            exists:!!button,
            confirmed:window.__V74E_CONFIRMED__===true,
            modified:!!state?.modified,
            disabled:!!button?.disabled,
            label:text.startsWith('✓')?'checked':text.includes('thay đổi')?'pending':'default'
          };
        }""")
        if not confirm_diag["confirmed"] or confirm_diag["label"]!="checked":
            print(f"ERR_PRIVATE_APP_TEST:CONFIRM_HANDLER:EXISTS_{int(confirm_diag['exists'])}:CONFIRMED_{int(confirm_diag['confirmed'])}:MODIFIED_{int(confirm_diag['modified'])}:DISABLED_{int(confirm_diag['disabled'])}:LABEL_{confirm_diag['label']}")
            raise AssertionError("confirm_handler")
        assert page.locator("#v74e-confirm").inner_text().startswith("✓ Đã xác nhận")
        after_confirm_scroll = detail.evaluate("""(e)=>{const parentChain=[];for(let n=e;n&&parentChain.length<12;n=n.parentElement){const c=getComputedStyle(n);parentChain.push({tag:n.tagName,id:n.id||'',cls:String(n.className||'').toString().split(/\\s+/).slice(0,2).join('.'),scrollTop:n.scrollTop,scrollHeight:n.scrollHeight,clientHeight:n.clientHeight,overflowY:c.overflowY,position:c.position,height:c.height,minHeight:c.minHeight});}return {scrollTop:e.scrollTop,scrollHeight:e.scrollHeight,clientHeight:e.clientHeight,overflowY:getComputedStyle(e).overflowY,bodyKbOpen:document.body.classList.contains('kb-open'),activeTag:document.activeElement?.tagName||'none',activeId:document.activeElement?.id||'none',parentChain};}""")
        if after_confirm_scroll["scrollTop"] != previous:
            print("ERR_PRIVATE_APP_TEST:POST_CONFIRM_SCROLL_DIAG:"+json.dumps({"previous":previous,**after_confirm_scroll},sort_keys=True))
        assert after_confirm_scroll["scrollTop"] == previous
        assert page.locator("#v74e-toast.good").is_visible()
        print("PRIVATE_APP_TEST_PASS")
        page.wait_for_timeout(1400)
        assert page.locator("#v74e-toast.warn").is_visible()
        assert page.locator("#v74e-confirm").inner_text().startswith("✓")
        print("PRIVATE_APP_TEST_PASS")
        page.wait_for_timeout(700)
        assert not page.locator("#v74e-confirm").inner_text().startswith("✓")
        print("PRIVATE_APP_TEST_PASS")
    finally:
        assert_no_page_errors(page)
        page.close()

def slot_test(browser, html, fixture):
    page = browser.new_page(viewport={"width":390,"height":844}, accept_downloads=True)
    configure_page(page)
    page.on("dialog", lambda dialog: dialog.accept())
    try:
        assert goto_with_retry(page, html.as_uri()) < 5000
        assert_no_page_errors(page)
        print("PRIVATE_APP_TEST_PASS")
        load_save(page, fixture)
        print("PRIVATE_APP_TEST_PASS")
        source_text = fixture.decode("utf-8")
        def attr(tag, name):
            match = re.search(r'\b'+name+r'\s*=\s*(["\'])(.*?)\1', tag, re.I)
            return match.group(2) if match else None
        source_header_match = re.search(r'<header\b[^>]*>', source_text, re.I)
        assert source_header_match
        source_slot_raw = attr(source_header_match.group(0), "index")
        assert source_slot_raw and re.fullmatch(r'(?:[1-9]|10)', source_slot_raw)
        source_slot = str(int(source_slot_raw))
        print("PRIVATE_APP_TEST_PASS")
        source_tail_match = re.search(r'<tail\b[^>]*>', source_text, re.I)
        assert source_tail_match
        source_tail = source_tail_match.group(0)
        source_hash = attr(source_tail, "hash")
        assert source_hash
        def tail_except_size(tag):
            return re.sub(r'\bsize\s*=\s*(["\']).*?\1', 'size="<SIZE>"', tag, flags=re.I)
        def normalize_roundtrip(value):
            value = re.sub(r'(<header\b[^>]*?\bindex\s*=\s*)(["\']).*?\2',
                           lambda m: m.group(1)+m.group(2)+"<INDEX>"+m.group(2), value, count=1, flags=re.I)
            value = re.sub(r'(<tail\b[^>]*?\bsize\s*=\s*)(["\']).*?\2',
                           lambda m: m.group(1)+m.group(2)+"<SIZE>"+m.group(2), value, count=1, flags=re.I)
            return value
        print("PRIVATE_APP_TEST_PASS")
        page.locator("#exportButton").click()
        page.locator("#v74e-slot-dialog").wait_for(state="visible", timeout=5000)
        assert page.locator("#v74e-slot-source").inner_text().strip() == source_slot
        assert page.locator("#v74e-slot-choice").input_value() == source_slot
        print("PRIVATE_APP_TEST_PASS")
        for slot in range(1,11):
            page.locator("#v74e-slot-choice").select_option(str(slot))
            assert page.locator("#v74e-slot-filename").inner_text() == f"tk_{slot}.xml"
            print("PRIVATE_APP_TEST_PASS")
            with page.expect_download(timeout=15000) as info:
                page.locator("[data-slot-confirm]").click()
            download = info.value
            print("PRIVATE_APP_TEST_PASS")
            assert download.suggested_filename == f"tk_{slot}.xml"
            print("PRIVATE_APP_TEST_PASS")
            exported = Path(download.path()).read_bytes()
            text = exported.decode("utf-8")
            assert normalize_roundtrip(text) == normalize_roundtrip(source_text)
            header = re.search(r'<header\b[^>]*>', text, re.I)
            assert header and attr(header.group(0), "index") == str(slot)
            print("PRIVATE_APP_TEST_PASS")
            tail_match = re.search(r'<tail\b[^>]*>', text, re.I)
            assert tail_match
            tail = tail_match.group(0)
            size_value, hash_value = attr(tail, "size"), attr(tail, "hash")
            assert size_value and re.fullmatch(r'[0-9a-f]+', size_value, re.I)
            assert hash_value == source_hash
            assert tail_except_size(tail) == tail_except_size(source_tail)
            print("PRIVATE_APP_TEST_PASS")
            decimal_size = int(size_value, 10) if size_value.isdecimal() else -1
            hexadecimal_size = int(size_value, 16)
            if decimal_size != len(exported) and hexadecimal_size != len(exported):
                delta = len(exported) - hexadecimal_size
                marker_count = 1 if exported.startswith(b"\xef\xbb\xbf") else 2 if delta == 1 else 3 if delta == 3 else 4 if delta == -1 else 5
                for _ in range(marker_count):
                    print("ERR_PRIVATE_APP_TEST")
                raise AssertionError("private byte-size check")
            print("PRIVATE_APP_TEST_PASS")
            if slot < 10:
                page.wait_for_function("() => {const b=document.querySelector('#exportButton');return !!b&&!b.disabled;}",timeout=5000)
                page.locator("#exportButton").click()
                page.locator("#v74e-slot-dialog").wait_for(state="visible", timeout=5000)
    finally:
        assert_no_page_errors(page)
        page.close()

def landscape_test(browser, html, fixture):
    page = browser.new_page(viewport={"width":844,"height":390}, device_scale_factor=1, is_mobile=True, has_touch=True, accept_downloads=True)
    configure_page(page)
    try:
        assert goto_with_retry(page, html.as_uri()) < 5000
        assert_no_page_errors(page)
        print("PRIVATE_APP_TEST_PASS")
        load_save(page, fixture)
        print("PRIVATE_APP_TEST_PASS")
        assert page.locator("#workspacePanel").count() >= 1
        print("PRIVATE_APP_TEST_PASS")
        for selector in ['header','main','#workspacePanel','#moduleGrid','#v74e-action-row']:
            assert page.evaluate("""selector => {
              const element=document.querySelector(selector);
              if(!element)return false;
              const rect=element.getBoundingClientRect();
              return rect.left >= -2 && rect.right <= window.innerWidth + 2;
            }""", selector)
            print("PRIVATE_APP_TEST_PASS")
    finally:
        assert_no_page_errors(page)
        page.close()

def main():
    global STEP8_STAGE, STEP8_SHARD
    STEP8_SHARD = sys.argv[1] if len(sys.argv)>1 else ""
    STEP8_STAGE = "MANIFEST"
    if not MANIFEST.is_file():
        raise RuntimeError("manifest")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    STEP8_STAGE = "STATIC_BUILD"
    html, fixture, state = quiet_build(manifest)
    shard = STEP8_SHARD
    if shard == "static-build":
        print("PRIVATE_APP_TEST_PASS")
        _write_step8_summary("STEP8_PASS_STATIC_BUILD")
        return
    if shard not in {"mobile-portrait-core","mobile-portrait-slot","mobile-landscape-clean"}:
        raise RuntimeError("shard")
    with sync_playwright() as p:
        for engine in (p.chromium,p.webkit):
            browser = launch_with_retry(engine)
            try:
                if shard == "mobile-portrait-core":
                    core_test(browser,html,fixture)
                elif shard == "mobile-portrait-slot":
                    slot_test(browser,html,fixture)
                else:
                    landscape_test(browser,html,fixture)
                print("PRIVATE_APP_TEST_PASS")
            finally:
                browser.close()
    print("PRIVATE_APP_TEST_PASS")

if __name__ == "__main__":
    try:
        main()
    except BaseException as error:
        # Zero-Leak diagnostic: report only this test file's line and exception class.
        # Never print exception text, traceback, fixture values, XML, or record content.
        tb = error.__traceback__
        source_line = 0
        while tb is not None:
            if Path(tb.tb_frame.f_code.co_filename).name == "ci_shards.py":
                source_line = tb.tb_lineno
            tb = tb.tb_next
        error_type = type(error).__name__
        if STEP8_SHARD == "static-build":
            line = STEP8_DIAGNOSTIC_LINE or source_line
            reason = STEP8_DIAGNOSTIC_REASON if STEP8_DIAGNOSTIC_LINE else _safe_failure_code(error)
            reason = reason if re.fullmatch(r"[A-Z0-9_]{1,80}", reason) else "UNCLASSIFIED"
            stage = STEP8_STAGE if re.fullmatch(r"[A-Z0-9_]{1,40}", STEP8_STAGE) else "UNKNOWN"
            summary_code = f"STEP8_FAIL_{stage}_{reason}_LINE_{line}"
            _write_step8_summary(summary_code)
            print(f"ERR_PRIVATE_APP_TEST:{summary_code}")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}", error_type):
            error_type = "TestError"
        print(f"ERR_PRIVATE_APP_TEST:CI_SHARDS_LINE_{source_line}:{error_type}")
        raise SystemExit(1)


# Run #158 activation: verify BOM-safe validation, probe-only bare-ampersand normalization, cross-engine parser coordinates, and three-beat Confirm scroll restoration.