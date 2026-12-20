"""Compare both implementations against every published chest fixture."""
import importlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent

NODE = """
import {pathToFileURL} from 'node:url';
import {readFileSync} from 'node:fs';
const module = await import(pathToFileURL(process.argv[1]));
const api = module.default ?? module.Veil ?? globalThis.Veil ?? module;
const results = [];
for (const {fn, args} of JSON.parse(readFileSync(0, 'utf8'))) {
  const result = await api[fn](...args);
  if (result === undefined) throw Error('No result from ' + fn);
  results.push(result);
}
console.log(JSON.stringify(results));
"""


def main():
    js = next((p for p in [ROOT / "public/veil.js", ROOT / "veil.js"] if p.is_file()), None)
    vectors = next((p for p in [ROOT / "vectors.json", ROOT / "public/vectors.json"] if p.is_file()), None)
    py = ROOT / "veil.py"
    if not py.exists() and not js and not vectors:
        print("::notice::No chest implementation yet (#4). Vector comparison skipped.")
        return
    if not (py.is_file() and js and vectors):
        raise SystemExit("Incomplete chest implementation: need veil.py, veil.js and vectors.json together.")
    data = json.loads(vectors.read_text(encoding="utf-8"))
    cases = data["vectors"] if isinstance(data, dict) else data
    if not isinstance(cases, list) or not cases:
        raise SystemExit("Expected at least one vector.")
    calls = []
    for case in cases:
        fn = case.get("fn", "roll")
        if not fn.isidentifier() or fn.startswith("_"):
            raise ValueError("Invalid vector function")
        args = case["args"] if "args" in case else [case[k] for k in ("hash", "hero", "win", "zone")]
        calls.append(dict(fn=fn, args=args))
    veil = importlib.import_module("veil")
    proc = subprocess.run(["node", "--input-type=module", "-e", NODE, str(js)],
                          input=json.dumps(calls), text=True, capture_output=True, timeout=30)
    if proc.returncode:
        raise SystemExit(proc.stderr)
    results = json.loads(proc.stdout)
    for i, (case, call, actual) in enumerate(zip(cases, calls, results, strict=True), 1):
        expected = case["expected"]
        computed = getattr(veil, call["fn"])(*call["args"])
        # JSON normalizes Python tuples and rejects missing keys or type changes.
        keys = [json.dumps(x, sort_keys=True, allow_nan=False) for x in (expected, computed, actual)]
        if len(set(keys)) != 1:
            raise SystemExit(f"Vector {i} mismatch: expected {expected!r}, Python {computed!r}, JS {actual!r}")
    print(f"{len(cases)} shared vectors passed in Python and JavaScript.")


if __name__ == "__main__":
    main()
