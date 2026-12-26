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
def build(source):
    if "DOM_TREE_UTILITIES_BEHAVIOR" in source: return source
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
    for token in ("touch-action: manipulation", "padding-bottom: 140px", "body.kb-open [data-confirm]", "100dvh"):
        assert token in css, token
    for token in ("normalizeSearchText", "hasDraft", "data-exit-choice", "visualViewport", "data-tab-panel", "mobile-detail-open"):
        assert token in js, token
    for token in ('data-exit-choice="save"', 'data-exit-choice="discard"', 'data-exit-choice="continue"', "data-confirm", "data-tab-panel"):
        assert token in page, token
    assert "__FIELD_GROUPS__" not in page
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
