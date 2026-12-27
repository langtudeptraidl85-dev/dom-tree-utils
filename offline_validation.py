#!/usr/bin/env python3
"""Generic offline HTML fixture validation runner."""
from __future__ import annotations
import hashlib
import pathlib
import runpy
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
PATCH = ROOT / "patch_runner.py"
FIXTURE = ROOT / "mock_sample.html"
OUTPUT = ROOT / "build"
MAX_BYTES = 4_200_000

def main() -> None:
    namespace = runpy.run_path(str(PATCH), run_name="generic_patch_module")
    build = namespace["build"]
    validate = namespace["validate"]
    source = FIXTURE.read_text(encoding="utf-8")
    hashes = []
    outputs = []
    for _ in range(2):
        with tempfile.TemporaryDirectory(prefix="html-fixture-") as directory:
            target = pathlib.Path(directory) / "fixture.html"
            target.write_bytes(build(source).encode("utf-8"))
            data = target.read_bytes()
            if not data or len(data) >= MAX_BYTES:
                raise SystemExit("HTML size gate failed")
            validate(data.decode("utf-8"))
            hashes.append(hashlib.sha256(data).hexdigest())
            outputs.append(data)
    if hashes[0] != hashes[1] or outputs[0] != outputs[1]:
        raise SystemExit("Independent on-disk builds are not byte-identical")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "mock_sample.html").write_bytes(outputs[0])
    parsed = namespace["extract"](outputs[0].decode("utf-8"))
    for index, script in enumerate(parsed.scripts):
        (OUTPUT / f"script-{index}.js").write_text(script, encoding="utf-8")
    print("Python compile/build: PASS")
    print("Independent disk builds: PASS")
    print("SHA-256:", hashes[0])
    print("HTML bytes:", len(outputs[0]))

if __name__ == "__main__":
    main()
