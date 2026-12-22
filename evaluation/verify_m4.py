"""Milestone 4 regression runner. Does not edit a dataset or regenerate embeddings.

Use --require-full-index on the original workstation. --live explicitly
enables Gemini calls with a synthetic test resume. --frontend runs the existing
npm build/lint scripts. JSON results are written under evaluation/ (gitignored).
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
PROTECTED = ("internships.json", "internships_draft.json", "job_chunks.json",
             "job_embeddings.npy", "job_index_metadata.json", "embedding_checkpoint.npz")


def hashes():
    return {name: hashlib.sha256((ROOT/"data"/name).read_bytes()).hexdigest()
            for name in PROTECTED if (ROOT/"data"/name).is_file()}


def run(command, cwd=ROOT):
    start = perf_counter()
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    combined = result.stdout + "\n" + result.stderr
    # Retain real assertions and exit codes; the old script suites report their own totals.
    count = re.search(r"Ran (\d+) tests? in", combined)
    summaries = [line for line in combined.splitlines() if re.search(r"^(?:Passed:|Failed:|Checks passed:|Total tests:|Total checks:|^OK$|^FAILED|^Ran \d+ test)", line)]
    return {"command":command, "exit_code":result.returncode,
            "seconds":round(perf_counter()-start,3), "unittest_count":int(count.group(1)) if count else None,
            "summary":summaries, "output":combined}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-full-index", action="store_true")
    parser.add_argument("--frontend", action="store_true")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    before = hashes()
    if args.require_full_index and set(before) != set(PROTECTED):
        print("Missing protected files:", sorted(set(PROTECTED)-set(before)))
        return 1
    if "internships.json" not in before:
        print("Restore your local data/internships.json before the full regression.")
        return 1
    results = []
    for path in sorted((ROOT/"evaluation").glob("test_*.py")):
        module = "evaluation." + path.stem
        # Several original scripts execute at import and call sys.exit(0),
        # so unittest discover incorrectly reports them as import errors.
        unit = "unittest.TestCase" in path.read_text(encoding="utf-8-sig")
        cmd = [sys.executable,"-m","unittest",module,"-v"] if unit else [sys.executable,"-m",module]
        result = run(cmd)
        results.append(result)
        print(f"{'PASS' if result['exit_code']==0 else 'FAIL'} {module} ({result['seconds']:.2f}s)", flush=True)
        if result["exit_code"]:
            print(result["output"][-6000:])
    benchmark = run([sys.executable,"-m","evaluation.test_m4_optimization","--benchmark"])
    results.append(benchmark)
    print("CPU benchmark:", benchmark["output"].strip())
    # Exercise validation of the actual matrix when supplied, without an API key.
    index_present = all(name in before for name in ("job_chunks.json","job_embeddings.npy","job_index_metadata.json"))
    if index_present:
        index_check = run([sys.executable,"-m","evaluation.m4_live_smoke","--index-only"])
        results.append(index_check)
        print(index_check["output"])
    else:
        print("Actual embedding matrix validation: NOT RUN (missing index artifacts).")
    if args.live:
        live = run([sys.executable,"-m","evaluation.m4_live_smoke"])
        results.append(live)
        print(live["output"])
    if args.frontend:
        for action in ("build","lint"):
            command = ["cmd","/c","npm", "run",action] if os.name=="nt" else ["npm","run",action]
            result = run(command, ROOT/"frontend")
            results.append(result)
            print(result["output"])
    after = hashes()
    unchanged = before == after
    passed = sum(r["exit_code"] == 0 for r in results)
    report = {"passed":passed, "total":len(results), "protected_files_unchanged":unchanged,
              "protected_hashes":before, "missing_protected_files":sorted(set(PROTECTED)-set(before)),
              "live_requested":args.live, "index_check_run":index_present,
              "results":results}
    path = ROOT/"evaluation/m4_verification_results.json"
    path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(f"\nVerification: {passed}/{len(results)} checks/suites; protected files unchanged: {unchanged} ({len(before)}/{len(PROTECTED)} present).")
    print(f"Report: {path}")
    final_ok = passed == len(results) and unchanged
    print("ALL REQUESTED CHECKS PASSED" if final_ok else "VERIFICATION REQUIRES REVIEW")
    return 0 if final_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
