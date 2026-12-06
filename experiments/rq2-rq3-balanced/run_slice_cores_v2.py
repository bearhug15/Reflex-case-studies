"""Run the paired slice-cores-v2 extension of the balanced ReflexVCG experiment."""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path

from run_experiment import CORE, EXACT, GEN, MODES, ROOT, check_metrics, flush, invoke, load_rows, writer


MODE = "slice-cores-v2"
CSV_NAME = "runs_slice_cores_v2.csv"
PROGRAMS = ("Barrier", "Thermopot", "WaterHeater", "Microgrid")
SETTINGS = {"query_ms": 500, "vc_ms": None, "threads": 4, "temporal": "explicit",
            "extra_invariants": "high", "repeats": 2}
MUTATIONS = [f"M{i}" for i in range(1, 12)]


def schedule(smoke):
    programs = ("Barrier", "Microgrid") if smoke else PROGRAMS
    versions = ("cold", "M2", "M6") if smoke else ("cold", *MUTATIONS)
    return [
        (f"{program}/{MODE}/r{repeat}/{version}", program, version, repeat)
        for repeat in range(1, (1 if smoke else SETTINGS["repeats"]) + 1)
        for program in programs
        for version in versions
    ]


def snapshot_path(work, program, repeat):
    return work / "snapshots_v2" / program / f"r{repeat}.mv.db"


def run_one(run, plan, work, args):
    run_id, program, version, repeat = run
    program_dir = ROOT / program
    cold = version == "cold"
    source = program_dir / ("original" if cold else "mutations")
    source /= plan["programs"][program] if cold else f"{version}.rcs"
    snapshot = snapshot_path(work, program, repeat)
    with tempfile.TemporaryDirectory(dir=work, prefix="run-v2-") as directory:
        dest = Path(directory)
        store = dest / "store"
        database = store.with_suffix(".mv.db")
        if not cold:
            shutil.copyfile(snapshot, database)
        command = [
            args.java, "-jar", str(args.jar), "-s", str(source), "-o", str(dest),
            "-p", args.cvc5, "-x", plan["extra_invariants"], "-t", plan["temporal"],
            "--smt-timeout", str(plan["query_ms"]), "--smt-vc-timeout", "0",
            "--smt-threads", str(plan["threads"]), "--no-smt-queries", "--store", str(store),
            *MODES["slice-cores"],
        ]
        metrics = invoke(command, time.monotonic() + args.run_timeout)
        check_metrics(metrics, "slice-cores", cold)
        if cold:
            snapshot.parent.mkdir(parents=True, exist_ok=True)
            database.replace(snapshot)
    return dict(run_id=run_id, program=program, mutation=version, mode=MODE, repeat=repeat,
                query_ms=plan["query_ms"], threads=plan["threads"], **metrics)


def append_csv(stack, path):
    stream = stack.enter_context(path.open("a", encoding="utf-8", newline=""))
    out = writer(stream)
    if stream.tell() == 0:
        out.writeheader()
        flush(stream)
    return out, stream


def program_outputs(stack, work, previous):
    outputs = {}
    # Rebuild the per-program copies from the aggregate after any interrupted append.
    with tempfile.TemporaryDirectory(dir=work, prefix="csv-v2-") as temp:
        for program in PROGRAMS:
            path = ROOT / program / "stats" / CSV_NAME
            pending = Path(temp) / program
            with pending.open("w", encoding="utf-8", newline="") as stream:
                out = writer(stream)
                out.writeheader()
                out.writerows(row for row in previous.values() if row["program"] == program)
                flush(stream)
            pending.replace(path)
            outputs[program] = append_csv(stack, path)
    return outputs


def save_row(output, row):
    out, stream = output
    out.writerow(row)
    flush(stream)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jar", type=Path, default=ROOT / "generator-slice-cores-v2.jar")
    parser.add_argument("--java", default="java")
    parser.add_argument("--cvc5", default=os.environ.get("CVC5") or "-")
    parser.add_argument("--run-timeout", type=float, default=900, metavar="SECONDS",
                        help="stop an individual generator process after this limit (default: 900)")
    parser.add_argument("--smoke", action="store_true", help="run cold, M2 and M6 for Barrier and Microgrid")
    args = parser.parse_args()
    if not math.isfinite(args.run_timeout) or args.run_timeout <= 0:
        parser.error("--run-timeout must be positive and finite")
    args.jar = args.jar.resolve(strict=True)
    plan = json.loads((ROOT / "plan.json").read_text(encoding="utf-8"))
    if (any(plan.get(key) != value for key, value in SETTINGS.items())
            or set(plan["programs"]) != set(PROGRAMS) or plan["mutations"] != MUTATIONS):
        raise ValueError("The baseline plan does not match the balanced 480-run experiment")
    runs = schedule(args.smoke)
    work = ROOT / "work" / "smoke_v2" if args.smoke else ROOT / "work"
    work.mkdir(parents=True, exist_ok=True)
    aggregate = ROOT / "work" / "smoke_v2_runs.csv" if args.smoke else ROOT / CSV_NAME
    previous = load_rows(aggregate)
    expected = {
        run_id: (program, version, str(repeat), MODE, str(plan["query_ms"]), str(plan["threads"]))
        for run_id, program, version, repeat in runs
    }
    keys = ("program", "mutation", "repeat", "mode", "query_ms", "threads")
    if any(expected.get(run_id) != tuple(row[key] for key in keys) for run_id, row in previous.items()):
        raise ValueError(f"Existing rows do not match this schedule: {aggregate}")
    for run_id, program, version, repeat in runs:
        if (version != "cold" and run_id not in previous and f"{program}/{MODE}/r{repeat}/cold" in previous
                and not snapshot_path(work, program, repeat).is_file()):
            raise ValueError(f"Missing cold snapshot for {program} r{repeat}; restore it before resuming")

    completed = len(previous)
    timed_out = set()
    with ExitStack() as stack:
        total = append_csv(stack, aggregate)
        local = {} if args.smoke else program_outputs(stack, work, previous)
        for run in runs:
            run_id, program, version, repeat = run
            if run_id in previous or (program, repeat) in timed_out:
                continue
            try:
                row = run_one(run, plan, work, args)
            except subprocess.TimeoutExpired:
                print(f"{run_id}: timed out after {args.run_timeout:g}s; left pending for resume",
                      file=sys.stderr, flush=True)
                if version == "cold":
                    timed_out.add((program, repeat))
                continue
            save_row(total, row)
            if not args.smoke:
                save_row(local[program], row)
            completed += 1
            print(f"[{completed}/{len(runs)}] {program} {version} r{repeat} wall={row['wall_s']:.2f}s "
                  f"proved={row['proved']} exact={row[EXACT]} gen={row[GEN]} core={row[CORE]}", flush=True)
    return int(completed != len(runs))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except (KeyError, OSError, RuntimeError, ValueError) as error:
        sys.exit(str(error))
