#!/usr/bin/env python3
"""Build and validate a generic responsive DOM interaction sample."""
from __future__ import annotations
import argparse, html.parser, pathlib, sys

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
  function groupFields(groups) {
    return groups.map(function (group) {
      return { title: group.title, fields: group.fields.map(function (field) {
        return { name: field.name, label: field.label, value: field.value };
      }) };
    });
  }
  function extractBonus(text) {
    var match = String(text).match(/Bonus:\s*(\d+)\s*points/i);
    return match ? Number(match[1]) : 0;
  }
  if (typeof window === "undefined") return;
  var api = { normalizeSearchText: normalizeSearchText, hasDraft: hasDraft,
    groupFields: groupFields, extractBonus: extractBonus };
  window.DOMTreeUtils = api;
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
    groupFields(window.DOM_TREE_CONFIG).forEach(function (group) {
      var section = document.createElement("section");
      section.className = "field-group";
      var heading = document.createElement("h3");
      heading.textContent = group.title;
      section.appendChild(heading);
      group.fields.forEach(function (field) {
        var label = document.createElement("label");
        label.textContent = field.label;
        var input = document.createElement("input");
        input.name = field.name;
        input.value = field.value;
        input.setAttribute("data-draft-field", "");
        input.addEventListener("input", function () {
          if (input.value === field.value) delete draft[field.name];
          else draft[field.name] = input.value;
          syncConfirm();
        });
        label.appendChild(input);
        section.appendChild(label);
      });
      fields.appendChild(section);
    });
    bonus.textContent = String(extractBonus(source.textContent));
  }
  function showItem(item) {
    draft = {};
    title.textContent = item.textContent.trim();
    renderFields();
    syncConfirm();
    detail.hidden = false;
    document.body.classList.add("mobile-detail-open");
  }
  function closeDetail() {
    if (hasDraft(draft)) {
      dialog.hidden = false;
      if (typeof dialog.showModal === "function" && !dialog.open) dialog.showModal();
      return;
    }
    detail.hidden = true;
    document.body.classList.remove("mobile-detail-open");
  }
  function finishExit(choice) {
    if (choice === "save") api.lastSavedDraft = Object.assign({}, draft);
    if (choice === "discard") api.lastSavedDraft = {};
    if (dialog.open && typeof dialog.close === "function") dialog.close();
    dialog.hidden = true;
    draft = {};
    syncConfirm();
    detail.hidden = true;
    document.body.classList.remove("mobile-detail-open");
  }
  document.addEventListener("click", function (event) {
    var item = event.target.closest("[data-item]");
    if (item) { showItem(item); return; }
    if (event.target.closest("[data-close]")) { closeDetail(); return; }
    var choice = event.target.closest("[data-exit-choice]");
    if (choice) {
      var value = choice.getAttribute("data-exit-choice");
      if (value === "continue") {
        if (dialog.open && typeof dialog.close === "function") dialog.close();
        dialog.hidden = true;
      } else finishExit(value);
      return;
    }
    if (event.target.closest("[data-confirm]") && hasDraft(draft)) {
      api.lastSavedDraft = Object.assign({}, draft);
      draft = {};
      syncConfirm();
    }
    var tab = event.target.closest("[data-tab]");
    if (tab) {
      activeTab = tab.getAttribute("data-tab");
      document.querySelectorAll("[data-tab-panel]").forEach(function (panel) {
        panel.hidden = panel.getAttribute("data-tab-panel") !== activeTab;
      });
      document.querySelectorAll("[data-tab]").forEach(function (button) {
        button.setAttribute("aria-selected", String(button === tab));
      });
    }
  });
  search.addEventListener("input", function () {
    var query = normalizeSearchText(search.value);
    list.querySelectorAll("[data-item]").forEach(function (item) {
      item.hidden = !normalizeSearchText(item.textContent).includes(query);
    });
  });
  function syncKeyboard() {
    var viewport = window.visualViewport;
    var open = !!(viewport && viewport.height < window.innerHeight - 80);
    document.body.classList.toggle("kb-open", open);
  }
  if (window.visualViewport) {
    window.visualViewport.addEventListener("resize", syncKeyboard, { passive: true });
    window.visualViewport.addEventListener("scroll", syncKeyboard, { passive: true });
  }
  window.addEventListener("resize", syncKeyboard, { passive: true });
  api.syncKeyboard = syncKeyboard;
  api.getDraft = function () { return Object.assign({}, draft); };
  api.getActiveTab = function () { return activeTab; };
  api.lastSavedDraft = {};
  syncConfirm();
}());
"""
CONFIG = [
    {"title": "General", "fields": [
        {"name": "name", "label": "Name", "value": "Sample"},
        {"name": "category", "label": "Category", "value": "Category 1"}]},
    {"title": "Attributes", "fields": [
        {"name": "description", "label": "Description", "value": "Independent sample"}]}
]
class Extractor(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(); self.styles=[]; self.scripts=[]; self.kind=None; self.buf=[]
    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script"): self.kind=tag; self.buf=[]
    def handle_data(self, data):
        if self.kind: self.buf.append(data)
    def handle_endtag(self, tag):
        if tag == self.kind:
            (self.styles if tag == "style" else self.scripts).append("".join(self.buf))
            self.kind=None
def replace_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise ValueError(f"Anchor mismatch {label}: expected 1, got {count}")
    return source.replace(old, new, 1)

def build(source):
    if "DOM_TREE_UTILITIES_BEHAVIOR" in source: return source
    source = replace_once(source,
        "body{min-height:100dvh;padding-bottom: 140px}",
        "body{min-height:100dvh;overflow-x:hidden}", "remove excess page reserve")
    source = replace_once(source,
        "button{padding:9px 12px;border:1px solid #cbd3df;border-radius:8px;background:white;cursor:pointer}",
        "button{padding:9px 12px;border:1px solid #cbd3df;border-radius:8px;background:white;cursor:pointer;touch-action:manipulation}",
        "button touch behavior")
    source = replace_once(source,
        ".topbar{padding:16px;background:#24324a;color:white}.tabs{display:flex;gap:8px;overflow:auto;padding:12px;background:white}",
        ".topbar{padding:16px;background:#24324a;color:white}.action-row{display:flex;gap:8px;padding:12px;background:white}.action-row button{flex:1;min-width:0}.tabs{display:flex;gap:8px;overflow:auto;padding:12px;background:white}",
        "action row styling")
    source = replace_once(source,
        "[data-confirm]{position:fixed;z-index:10;left:16px;right:16px;bottom:14px;padding:14px;background:#2457c5;color:white}",
        "[data-confirm]{position:static;z-index:auto;min-width:0;padding:10px;background:#2457c5;color:white}.action-row [data-confirm].has-changes{background:#9a3412;color:white}",
        "remove fixed confirm bar")
    source = replace_once(source,
        "@media(max-width:950px){.layout{display:block}[data-detail]{display:none}body.mobile-detail-open [data-list]{display:none}body.mobile-detail-open [data-detail]{display:block;width:100%;min-height:100%}}\n@media(max-width:950px) and (orientation:landscape){[data-confirm]{left:auto;right:12px;bottom:8px;width:auto;max-width:42vw}}",
        "@media(max-width:950px){.layout{display:grid;grid-template-columns:minmax(0,1fr);gap:0;padding:8px}[data-detail]{display:none}body.mobile-detail-open [data-list]{display:none}body.mobile-detail-open [data-detail]{display:block;width:100%;min-height:calc(100dvh - 120px)}}",
        "unify responsive breakpoint")
    source = replace_once(source,
        '<button class="item" type="button" data-item="a">Café Résumé</button>',
        '<button class="item" type="button" data-item="a"><span>Café Résumé</span></button>', "nested delegated target a")
    source = replace_once(source,
        '<button class="item" type="button" data-item="b">Cafe Resume</button>',
        '<button class="item" type="button" data-item="b"><span>Cafe Resume</span></button>', "nested delegated target b")
    source = replace_once(source,
        '<button class="item" type="button" data-item="c">CafeResume</button>',
        '<button class="item" type="button" data-item="c"><span>CafeResume</span></button>', "nested delegated target c")
    source = replace_once(source,
        '<nav class="tabs" aria-label="Sections">',
        '<section class="action-row" aria-label="Actions"><button type="button" data-confirm disabled aria-disabled="true">Confirm changes</button><button type="button" data-export>Export copy</button></section>\n<nav class="tabs" aria-label="Sections">',
        "place action row above category tabs")
    source = replace_once(source,
        '<button type="button" data-confirm disabled aria-disabled="true">Confirm changes</button>\n<div data-exit-dialog',
        '<div data-exit-dialog', "remove old fixed action markup")
    marker = "window.DOM_TREE_CONFIG="
    config = __import__("json").dumps(CONFIG, ensure_ascii=False)
    script = "<script>" + marker + config + ";</script><script>" + JS + "</script>"
    if "</body>" not in source: raise ValueError("Missing body close")
    return source.replace("</body>", script + "</body>", 1)
def validate(page):
    parser=Extractor(); parser.feed(page)
    assert parser.styles and parser.scripts
    css="\n".join(parser.styles); js="\n".join(parser.scripts)
    assert css.count("{")==css.count("}")
    for token in ("touch-action:manipulation", "body.kb-open [data-confirm]", "100dvh", ".action-row", "body.mobile-detail-open [data-list]", "body.mobile-detail-open [data-detail]"):
        assert token.replace(" ", "") in css.replace(" ", ""), token
    assert css.count("@media") == 1, "Expected exactly one responsive breakpoint"
    assert "@media(max-width:950px)" in css.replace(" ", ""), "Missing 950px breakpoint"
    assert "padding-bottom:140px" not in css.replace(" ", ""), "Excess bottom reserve remains"
    assert "[data-confirm]{position:static" in css.replace(" ", ""), "Confirm action is still fixed"
    for token in ("normalizeSearchText", "hasDraft", "data-exit-choice", "visualViewport", "data-tab-panel", "mobile-detail-open"):
        assert token in js, token
    for token in ('data-exit-choice="save"', 'data-exit-choice="discard"', 'data-exit-choice="continue"', "data-confirm", "data-tab-panel"):
        assert token in page, token
    assert "__FIELD_GROUPS__" not in page
    action_at = page.find('class="action-row"')
    tabs_at = page.find('class="tabs"')
    assert action_at >= 0 and tabs_at > action_at, "Action row must precede category tabs"
    assert page.count('data-confirm disabled') == 1 and page.count('data-export') == 1
    assert 'document.addEventListener("click"' in js and 'event.target.closest("[data-item]")' in js, "Selection must use delegated click handling"
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input", default=str(ROOT/"mock_sample.html"))
    ap.add_argument("--output", default=str(ROOT/"build/mock_sample.html"))
    a=ap.parse_args()
    source=pathlib.Path(a.input).read_text(encoding="utf-8")
    output=build(source); validate(output)
    target=pathlib.Path(a.output); target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(output, encoding="utf-8")
    p=Extractor(); p.feed(output)
    for i, script in enumerate(p.scripts):
        (target.parent/("script-%d.js" % i)).write_text(script, encoding="utf-8")
    print("L1 Python build and static assertions: PASS")
if __name__ == "__main__":
    try: main()
    except (AssertionError, OSError, UnicodeError, ValueError) as exc:
        print("VALIDATION FAILED: " + str(exc), file=sys.stderr); raise SystemExit(1)
