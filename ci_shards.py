#!/usr/bin/env python3
from pathlib import Path
import re, sys
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
HTML=(ROOT/"build"/"mock_sample.html").resolve().as_uri()
def shot(page,name):
    try:
        Path("artifacts").mkdir(exist_ok=True)
        page.screenshot(path=f"artifacts/{name}-failure.png",full_page=True)
    except Exception: pass
def portrait_core(browser):
    page=browser.new_page(viewport={"width":390,"height":844})
    try:
        page.goto(HTML);page.locator('[data-item="a"] span').click()
        assert page.locator("body").evaluate("(e)=>e.classList.contains('mobile-detail-open')")
        detail=page.locator("[data-detail]")
        detail.evaluate("""e=>{e.style.height='420px';for(let i=0;i<24;i++){let p=document.createElement('p');p.textContent='Sample row '+i;e.appendChild(p)}e.scrollTop=120}""")
        before=detail.evaluate("(e)=>e.scrollTop")
        score=page.locator('[name="score"]');score.fill("11")
        page.locator("[data-confirm]").click()
        assert detail.evaluate("(e)=>e.scrollTop")==before
        assert page.evaluate("window.DOMTreeUtils.lastSavedDraft.score")=="11"
        saved=dict(page.evaluate("window.DOMTreeUtils.lastSavedDraft"))
        for bad in ("-1","","2147483648"):
            score.fill(bad);page.locator("[data-confirm]").click()
            assert score.get_attribute("aria-invalid")=="true",bad
            assert dict(page.evaluate("window.DOMTreeUtils.lastSavedDraft"))==saved,bad
        assert page.evaluate("window.DOMTreeUtils.validInteger('2147483647',2147483647)") is True
        print("[SHARD-2] PASS")
    except Exception:shot(page,"portrait-core");raise
    finally:page.close()
def portrait_slot(browser):
    page=browser.new_page(viewport={"width":390,"height":844},accept_downloads=True)
    try:
        page.goto(HTML);page.locator('[data-item="a"] span').click()
        assert page.locator("body").evaluate("(e)=>e.classList.contains('mobile-detail-open')")
        page.locator("[data-export]").click();page.locator("[data-slot-select]").select_option("5")
        assert page.locator("[data-slot-filename]").inner_text()=="copy-5.xml"
        with page.expect_download(timeout=15000) as info:page.locator("[data-slot-confirm]").click()
        download=info.value;assert download.suggested_filename=="copy-5.xml"
        path=download.path();assert path
        exported=Path(path).read_text(encoding="utf-8")
        assert re.search(r'<header\b[^>]*\bindex="5"',exported)
        size=re.search(r'<tail\b[^>]*\bsize="(\d+)"',exported)
        assert size and int(size.group(1))==len(exported.encode("utf-8"))
        digest=re.search(r'<tail\b[^>]*\bhash="([^"]+)"',exported)
        assert digest and digest.group(1)=="fixture"
        print("[SHARD-3] PASS")
    except Exception:shot(page,"portrait-slot");raise
    finally:page.close()
def landscape_clean(browser):
    page=browser.new_page(viewport={"width":844,"height":390})
    try:
        page.goto(HTML)
        left=page.locator("[data-list]").bounding_box()["width"]
        page.locator("[data-detail]").evaluate("(e)=>{e.hidden=false}")
        right=page.locator("[data-detail]").bounding_box()["width"]
        assert .33<left/844<.39 and .60<right/844<.68
        for tab in ("overview","records","characters","inventory","map","settings"):
            page.locator(f'[data-tab="{tab}"]').click()
            assert page.locator(f'[data-tab-panel="{tab}"]').is_visible()
            assert page.locator("body").evaluate("(e)=>getComputedStyle(e).backgroundColor")!="rgb(0, 0, 0)"
        page.evaluate("""()=>{let v=visualViewport;Object.defineProperty(v,'height',{configurable:true,value:innerHeight-180});window.DOMTreeUtils.syncKeyboard()}""")
        assert page.locator("body").evaluate("(e)=>e.classList.contains('kb-open')")
        assert page.locator(".action-row").is_hidden() and page.locator(".tabs").is_hidden()
        html=Path("build/mock_sample.html").read_text(encoding="utf-8")
        for marker in ("{{RAW","}}RAW","__UNEXPANDED__","PATCH_INSERT_HERE"):assert marker not in html
        print("[SHARD-4] PASS")
    except Exception:shot(page,"landscape-clean");raise
    finally:page.close()
def main():
    with sync_playwright() as p:
        browser=p.chromium.launch()
        try:
            shard=sys.argv[1]
            if shard=="mobile-portrait-core":portrait_core(browser)
            elif shard=="mobile-portrait-slot":portrait_slot(browser)
            elif shard=="mobile-landscape-clean":landscape_clean(browser)
            else:raise SystemExit("Unknown browser shard")
        finally:browser.close()
if __name__=="__main__":main()
