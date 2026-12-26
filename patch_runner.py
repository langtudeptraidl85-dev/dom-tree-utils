#!/usr/bin/env python3
"""Build and validate a small, dependency-free DOM utility sample."""
from __future__ import annotations

import argparse
import html.parser
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
CONFIG = {
    "labels": {"a": "Item A", "b": "Item B", "c": "Item C"},
    "field_groups": [
        {"title": "General", "fields": [{"name": "name", "label": "Name", "value": "Sample"}]},
        {"title": "Attributes", "fields": [{"name": "category", "label": "Category", "value": "Category 1"}]},
    ],
    "bonus_pattern": r"Bonus:\s*(\d+)\s*points",
}
PATCH_MARKER = "/* DOM_TREE_UTILITIES_PATCH */"
JS_MARKER = "/* DOM_TREE_UTILITIES_BEHAVIOR */"


class Extractor(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.styles, self.scripts = [], []
        self._style = self._script = None

    def handle_starttag(self, tag, attrs):
        if tag == "style":
            self._style = []
        elif tag == "script":
            self._script = []

    def handle_data(self, data):
        if self._style is not None:
            self._style.append(data)
        if self._script is not None:
            self._script.append(data)

    def handle_endtag(self, tag):
        if tag == "style" and self._style is not None:
            self.styles.append("".join(self._style))
            self._style = None
        elif tag == "script" and self._script is not None:
            self.scripts.append("".join(self._script))
            self._script = None


JS = r"""/* DOM_TREE_UTILITIES_BEHAVIOR */
(function () {
  "use strict";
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
  if (typeof window !== "undefined" && typeof document !== "undefined") {
    var groups = __FIELD_GROUPS__;
    var list = document.querySelector("[data-list]");
    var detail = document.querySelector("[data-detail]");
    var title = document.querySelector("[data-detail-title]");
    var fields = document.querySelector("[data-fields]");
    var source = document.querySelector("[data-bonus-source]");
    var bonus = document.querySelector("[data-bonus]");
    function renderFields() {
      fields.replaceChildren();
      groupFields(groups).forEach(function (group) {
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
          label.appendChild(input);
          section.appendChild(label);
        });
        fields.appendChild(section);
      });
      bonus.textContent = String(extractBonus(source.textContent));
    }
    document.addEventListener("click", function (event) {
      var item = event.target.closest("[data-item]");
      if (item) {
        title.textContent = item.textContent.trim();
        renderFields();
        detail.hidden = false;
        document.body.classList.add("mobile-detail-open");
      }
      if (event.target.closest("[data-close]")) {
        document.body.classList.remove("mobile-detail-open");
      }
    });
    var search = document.querySelector("#search");
    search.addEventListener("input", function () {
      var query = search.value.toLowerCase();
      list.querySelectorAll("[data-item]").forEach(function (item) {
        item.hidden = !item.textContent.toLowerCase().includes(query);
      });
    });
  }
  if (typeof window !== "undefined") {
    window.DOMTreeUtils = { groupFields: groupFields, extractBonus: extractBonus };
  }
}());
"""

LOGIC_TEST = r"""const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(process.argv[2], 'utf8');
const sandbox = { window: {}, console };
vm.runInNewContext(source, sandbox);
const api = sandbox.window.DOMTreeUtils;
assert.equal(api.extractBonus('Bonus: 12 points'), 12);
assert.equal(api.extractBonus('No reward'), 0);
const grouped = api.groupFields([{title:'General', fields:[{name:'name',label:'Name',value:'Sample'}]}]);
assert.equal(grouped[0].fields[0].name, 'name');
assert.equal(grouped[0].title, 'General');
console.log('L2 logic assertions: PASS');
"""


def build(source: str) -> str:
    if JS_MARKER in source:
        return source
    script = JS.replace("__FIELD_GROUPS__", repr(CONFIG["field_groups"]))
    return source.replace("</body>", "<script>\n" + script + "\n</script>\n</body>")


def validate(output: str) -> None:
    parser = Extractor()
    parser.feed(output)
    assert len(parser.styles) >= 1, "No CSS style block found"
    assert len(parser.scripts) >= 1, "No JavaScript script found"
    css = "\n".join(parser.styles)
    assert css.count("@media (max-width: 950px)") == 1, "Expected exactly one mobile breakpoint"
    assert css.count("{") == css.count("}"), "Unbalanced CSS braces"
    assert "100dvh" in css, "Missing 100dvh viewport sizing"
    assert "padding-bottom: 120px" in css, "Missing bottom safe space"
    assert "data-list" in output and "data-detail" in output, "Missing generic DOM zones"
    assert "data-fields" in output and "data-bonus" in output, "Missing field grouping or bonus output"
    assert "mobile-detail-open" in output, "Missing mobile detail state"
    assert "data-item" in output and "data-close" in output, "Missing delegated controls"
    assert "__FIELD_GROUPS__" not in output, "Unexpanded configuration placeholder"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=str(ROOT / "mock_sample.html"))
    ap.add_argument("--output", default=str(ROOT / "build" / "mock_sample.html"))
    args = ap.parse_args()
    source_path, output_path = pathlib.Path(args.input), pathlib.Path(args.output)
    source = source_path.read_text(encoding="utf-8")
    output = build(source)
    validate(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(output, encoding="utf-8")
    (output_path.parent / "logic.test.cjs").write_text(LOGIC_TEST, encoding="utf-8")
    parser = Extractor()
    parser.feed(output)
    for index, script in enumerate(parser.scripts):
        (output_path.parent / f"script-{index}.js").write_text(script, encoding="utf-8")
    print("L1-L4 static assertions: PASS")
    print(f"Built {output_path} with {len(parser.scripts)} script block(s)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, UnicodeError) as error:
        print(f"VALIDATION FAILED: {error}", file=sys.stderr)
        raise SystemExit(1)
