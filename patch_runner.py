#!/usr/bin/env python3
"""Build a generic fixed-viewport responsive DOM interaction fixture."""
from __future__ import annotations
import html.parser, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent
JS = r"""/* DOM_TREE_UTILITIES_BEHAVIOR */
(function () {
  "use strict";
  function normalizeSearchText(value) {
    return String(value == null ? "" : value).normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/[đĐ]/g, function (ch) { return ch === "Đ" ? "D" : "d"; })
      .toLowerCase().replace(/\s+/g, "");
  }
  function hasDraft(draft) { return Object.keys(draft).length > 0; }
  function validInteger(value, maximum) {\n    if (String(value == null ? "" : value).trim() === "") return false;\n    var number = Number(value);\n    return Number.isSafeInteger(number) && number >= 0 && number <= maximum;\n  }\n  function extractBonus(text) {
    var match = String(text).match(/Bonus:\s*(\d+)\s*points/i);
    return match ? Number(match[1]) : 0;
  }
  if (typeof window === "undefined") return;
  var api = window.DOMTreeUtils = {normalizeSearchText:normalizeSearchText,hasDraft:hasDraft,extractBonus:extractBonus,validInteger:validInteger,lastSavedDraft:{}};
  if (typeof document === "undefined") return;
  var list = document.querySelector("[data-list]");
  var detail = document.querySelector("[data-detail]");
  var fields = document.querySelector("[data-fields]");
  var title = document.querySelector("[data-detail-title]");
  var search = document.querySelector("#search");
  var confirmButton = document.querySelector("[data-confirm]");
  var dialog = document.querySelector("[data-exit-dialog]");
  var source = document.querySelector("[data-bonus-source]");
  var bonus = document.querySelector("[data-bonus]");
  var exportButton = document.querySelector("[data-export]");
  var slotDialog = document.querySelector("[data-slot-dialog]");
  var slotChoice = document.querySelector("[data-slot-select]");
  var slotFilename = document.querySelector("[data-slot-filename]");
  var sourceSlot = 1;
  var fixtureXml = '<save><header index="1"></header><payload>Independent sample</payload><tail hash="fixture" size="00000000"/></save>';
  function prepareSlotExport(slot) {
    var index=Number(slot);
    if(!Number.isInteger(index)||index<1||index>10) throw new Error("Destination slot must be 1–10");
    var text=fixtureXml.replace(/(<header\b[^>]*\bindex=")\d+(")/i,function(_m,a,b){return a+index+b;});
    var byteLength=new TextEncoder().encode(text).length;
    text=text.replace(/(<tail\b[^>]*\bsize=")[^"]+(")/i,function(_m,a,b){return a+String(byteLength).padStart(8,"0")+b;});
    return {text:text,filename:"copy-"+index+".xml",bytes:byteLength};
  }
  function syncSlotPreview(){slotFilename.textContent="copy-"+slotChoice.value+".xml";}
  exportButton.addEventListener("click",function(){slotChoice.value=String(sourceSlot);syncSlotPreview();slotDialog.hidden=false;});
  slotChoice.addEventListener("change",syncSlotPreview);
  slotDialog.querySelector("[data-slot-cancel]").addEventListener("click",function(){slotDialog.hidden=true;});
  slotDialog.querySelector("[data-slot-confirm]").addEventListener("click",function(){
    var prepared=prepareSlotExport(slotChoice.value),blob=new Blob([prepared.text],{type:"application/xml;charset=utf-8"});
    var url=URL.createObjectURL(blob),anchor=document.createElement("a");anchor.href=url;anchor.download=prepared.filename;
    document.body.appendChild(anchor);anchor.click();anchor.remove();setTimeout(function(){URL.revokeObjectURL(url);},1000);slotDialog.hidden=true;
  });
  var draft = {};
  var activeTab = "overview";
  function syncConfirm() {
    confirmButton.disabled = !hasDraft(draft);
    confirmButton.setAttribute("aria-disabled", String(confirmButton.disabled));
    confirmButton.classList.toggle("has-changes", !confirmButton.disabled);
    confirmButton.textContent = confirmButton.disabled ? "Confirm changes" : "Confirm changes · Unsaved";
  }
  function renderFields() {
    fields.replaceChildren();
    [["General", [{name:"name",label:"Name",value:"Sample"},{name:"category",label:"Category",value:"Category 1"},{name:"score",label:"Score",value:"10",numeric:true}]],
     ["Attributes", [{name:"description",label:"Description",value:"Independent sample"}]]]
      .forEach(function (group) {
        var section=document.createElement("section"); section.className="field-group";
        var heading=document.createElement("h3"); heading.textContent=group[0]; section.appendChild(heading);
        group[1].forEach(function (field) {
          var label=document.createElement("label"); label.textContent=field.label;
          var input=document.createElement("input"); input.name=field.name; input.value=field.value; if(field.numeric){input.type="number";input.min="0";input.max="2147483647";input.required=true;}
          input.setAttribute("data-draft-field","");
          input.addEventListener("input",function(){
            if(input.value===field.value) delete draft[field.name]; else draft[field.name]=input.value;
            syncConfirm();
          });
          label.appendChild(input); section.appendChild(label);
        });
        fields.appendChild(section);
      });
    bonus.textContent=String(extractBonus(source.textContent));
  }
  function showItem(item) {
    draft={}; title.textContent=item.textContent.trim(); renderFields(); syncConfirm();
    detail.hidden=false;
    document.body.classList.toggle("mobile-detail-open",
      !!window.matchMedia("(max-width:950px) and (orientation:portrait)").matches);
  }
  function closeDetail() {
    if(hasDraft(draft)){dialog.hidden=false;return;}
    detail.hidden=true; document.body.classList.remove("mobile-detail-open");
    list.scrollTop=0;
  }
  function finishExit(choice) {
    if(choice==="save") api.lastSavedDraft=Object.assign({},draft);
    if(choice==="discard") api.lastSavedDraft={};
    dialog.hidden=true; draft={}; syncConfirm(); detail.hidden=true;
    document.body.classList.remove("mobile-detail-open"); list.scrollTop=0;
  }
  document.addEventListener("click",function(event){
    var target=event.target instanceof Element ? event.target : null;
    if(!target) return;
    var item=target.closest("[data-item]");
    if(item && list.contains(item)){showItem(item);return;}
    if(target.closest("[data-close]")){closeDetail();return;}
    var choice=target.closest("[data-exit-choice]");
    if(choice){var value=choice.getAttribute("data-exit-choice");
      if(value==="continue") dialog.hidden=true; else finishExit(value); return;}
    if(target.closest("[data-confirm]") && hasDraft(draft)){
      var score=fields.querySelector("[name=score]");
      if(score && !validInteger(score.value,2147483647)){score.classList.add("invalid");score.setAttribute("aria-invalid","true");score.focus();return;}
      if(score){score.classList.remove("invalid");score.removeAttribute("aria-invalid");}
      api.lastSavedDraft=Object.assign({},draft);draft={};syncConfirm();
    }
    var tab=target.closest("[data-tab]");
    if(tab){activeTab=tab.getAttribute("data-tab");
      document.querySelectorAll("[data-tab-panel]").forEach(function(panel){
        panel.hidden=panel.getAttribute("data-tab-panel")!==activeTab;
      });
      document.querySelectorAll("[data-tab]").forEach(function(button){
        button.setAttribute("aria-selected",String(button===tab));
      });
    }
    if(target.closest("[data-module-reset]") || target.closest("[data-page-reset]")){
      document.body.classList.remove("mobile-detail-open");list.scrollTop=0;detail.hidden=true;
    }
  });
  search.addEventListener("input",function(){
    var query=normalizeSearchText(search.value);
    list.querySelectorAll("[data-item]").forEach(function(item){
      item.hidden=!normalizeSearchText(item.textContent).includes(query);
    });
  });
  function syncViewport(){
    var viewport=window.visualViewport;
    var height=viewport && Number(viewport.height)>0 ? viewport.height : window.innerHeight;
    document.documentElement.style.setProperty("--app-height",Math.max(1,Math.round(height))+"px");
    document.body.classList.toggle("kb-open",!!(viewport && viewport.height < window.innerHeight-120));
  }
  if(window.visualViewport){
    window.visualViewport.addEventListener("resize",syncViewport,{passive:true});
    window.visualViewport.addEventListener("scroll",syncViewport,{passive:true});
  }
  window.addEventListener("resize",syncViewport,{passive:true});
  api.syncKeyboard=syncViewport;
  api.getDraft=function(){return Object.assign({},draft);};
  api.getActiveTab=function(){return activeTab;};
  syncViewport();syncConfirm();
}());
"""
def extract(page):
    class P(html.parser.HTMLParser):
        def __init__(self): super().__init__(); self.kind=None; self.buf=[]; self.styles=[]; self.scripts=[]
        def handle_starttag(self,tag,attrs):
            if tag in ("style","script"): self.kind=tag; self.buf=[]
        def handle_data(self,data):
            if self.kind: self.buf.append(data)
        def handle_endtag(self,tag):
            if tag==self.kind:
                (self.styles if tag=="style" else self.scripts).append("".join(self.buf)); self.kind=None
    p=P();p.feed(page);return p
def build(source):
    if "DOM_TREE_UTILITIES_BEHAVIOR" in source: return source
    if "</head>" not in source or "</body>" not in source: raise ValueError("Missing document boundary")
    css = r"""
:root{font-family:system-ui,sans-serif;color:#172033;background:#f4f6fa;--app-height:100dvh}
*{box-sizing:border-box}
html,body{position:fixed;inset:0;width:100%;height:var(--app-height);margin:0;overflow:hidden;overscroll-behavior:none}
body{display:flex;flex-direction:column;touch-action:pan-y}
.topbar{height:44px;flex:0 0 44px;padding:8px 12px;background:#24324a;color:white;display:flex;align-items:center}
.topbar div{display:none}
main.layout{display:grid;grid-template-columns:minmax(0,36fr) minmax(0,64fr);gap:8px;flex:1 1 auto;min-height:0;overflow:hidden;padding:8px}
[data-list],[data-detail]{min-width:0;min-height:0;background:white;border-radius:10px;padding:12px;overflow-y:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;touch-action:pan-y}
[data-detail][hidden],[data-tab-panel][hidden],[data-exit-dialog][hidden],[data-slot-dialog][hidden]{display:none}
[data-slot-dialog]{position:fixed;z-index:40;inset:22% 8%;padding:18px;border:1px solid #9aa8ba;border-radius:14px;background:white;box-shadow:0 8px 40px #0004}
[data-slot-dialog] label{display:block;margin:12px 0 5px}
[data-slot-dialog] select{width:100%;padding:8px}
[data-slot-dialog] button{margin:8px 5px 0 0}
.item{display:block;width:100%;text-align:left;margin:8px 0}
button,input{font:inherit}
button{padding:8px 10px;border:1px solid #cbd3df;border-radius:8px;background:white;cursor:pointer;touch-action:manipulation}
.field-group{border-top:1px solid #e3e8ef;padding:10px 0}
.field-group label{display:block;margin:8px 0}
input{width:100%;padding:9px;border:1px solid #cbd3df;border-radius:7px}
input.invalid{border:2px solid #b91c1c}\ninput.invalid{border:2px solid #b91c1c}
.action-row{position:fixed;z-index:20;left:0;right:0;bottom:42px;height:38px;display:flex;gap:8px;padding:3px 8px;background:#eef1f6}
.action-row button{position:static;flex:1;min-width:0;min-height:32px;padding:4px 8px}
.action-row [data-confirm].has-changes{background:#9a3412;color:white}
.tabs{position:fixed;z-index:21;left:0;right:0;bottom:0;height:42px;display:flex;flex-wrap:nowrap;gap:4px;padding:4px 6px;background:white;white-space:nowrap}
.tabs button{flex:1 1 0;min-width:0;padding:4px;font-size:12px;white-space:nowrap}
[data-exit-dialog]{position:fixed;z-index:30;inset:25% 8%;padding:20px;border:1px solid #9aa8ba;border-radius:14px;background:white;box-shadow:0 8px 40px #0004}
[data-exit-dialog] button{margin:6px}
body.kb-open .action-row,body.kb-open .tabs{display:none!important}
@media(max-width:950px) and (orientation:portrait){
 main.layout{display:block;padding:6px}
 [data-detail]{display:none}
 body.mobile-detail-open [data-list]{display:none}
 body.mobile-detail-open [data-detail]{display:block;width:100%;height:100%;min-height:0}
}
@media(max-width:950px) and (orientation:landscape){
 .topbar{height:36px;flex-basis:36px;padding:3px 8px}
 main.layout{grid-template-columns:minmax(0,36fr) minmax(0,64fr);gap:6px;padding:5px}
 [data-list],[data-detail]{padding:7px}
}
"""
    source=source.replace("</head>","<style id=\"fixed-viewport-layout\">"+css+"</style></head>",1)
    source=source.replace("</body>","<script>"+JS+"</script></body>",1)
    return source
def validate(page):
    p=extract(page); css="\n".join(p.styles); js="\n".join(p.scripts)
    assert p.styles and p.scripts
    compact="".join(css.split())
    for token in ("position:fixed","inset:0","height:var(--app-height)","overflow:hidden","overscroll-behavior:none","grid-template-columns:minmax(0,36fr)minmax(0,64fr)","body.kb-open.action-row","body.kb-open.tabs","body.mobile-detail-open[data-detail]","-webkit-overflow-scrolling:touch","touch-action:pan-y"):
        assert token in compact,token
    assert "footer" not in page[page.find("<main"):page.find("</main>")].lower()
    assert page.find("<footer")>page.find("</main>")
    for token in ("visualViewport","mobile-detail-open","target.closest","data-close","data-module-reset","data-page-reset"):
        assert token in js,token
    assert page.count('data-confirm disabled')==1
    assert page.count('data-export')>=1
    for token in ('data-slot-dialog','data-slot-select','data-slot-confirm','prepareSlotExport','copy-'):
        assert token in page,token
    assert page.index('class="action-row"')<page.index('class="tabs"')
    assert "DOM_TREE_UTILITIES_BEHAVIOR" in js
def main():
    source=(ROOT/"mock_sample.html").read_text(encoding="utf-8")
    page=build(source);validate(page)
    out=ROOT/"build"/"mock_sample.html";out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(page,encoding="utf-8")
    p=extract(page)
    for i,script in enumerate(p.scripts): (out.parent/("script-%d.js"%i)).write_text(script,encoding="utf-8")
    print("L1 generic responsive fixture build and invariants: PASS")
if __name__=="__main__":
    try: main()
    except (AssertionError,OSError,UnicodeError,ValueError) as exc:
        print("VALIDATION FAILED: "+str(exc),file=sys.stderr);raise SystemExit(1)
