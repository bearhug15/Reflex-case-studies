"""Run the paired ReflexVCG matrix, one Java process at a time."""

import argparse
import csv
import json
import math
import os
import random
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MODES = {
    "none": (),
    "exact": (),
    "slice": ("--smt-slice",),
    "cores": ("--smt-cores",),
    "slice-cores": ("--smt-slice", "--smt-cores"),
}
EXACT, GEN, CORE, NOW = (
    "closed_exact_cache", "closed_gen_cache", "closed_core_cache", "closed_proved_this_run",
)
ROLES = ("full_solve", "gen_solve", "core_extract", "core_recheck")
COUNTS = (
    "vcs", "parts", "proved", "open", "errors", "refuted", "untranslated",
    EXACT, GEN, CORE, NOW, "unknown_reused",
    *(f"{role}_{unit}" for role in ROLES for unit in ("calls", "sum_ms")),
)
FIELDS = (
    "run_id", "program", "mutation", "mode", "repeat", "query_ms", "threads",
    "wall_s", "smt_wall_s", *COUNTS,
)


def scheduled_runs(plan, smoke):
    programs = [smoke] if smoke else list(plan["programs"])
    mutations = ("M2", "M6") if smoke else plan["mutations"]
    rng = random.Random(plan["seed"])
    for repeat in range(1, (1 if smoke else plan["repeats"]) + 1):
        for program in programs:
            modes = list(plan["modes"])
            rng.shuffle(modes)
            for mode in modes:
                for version in ("cold", *mutations):
                    run_id = f"{program}/{mode}/r{repeat}/{version}"
                    yield run_id, program, version, mode, repeat


def load_rows(path):
    if not path.exists():
        return {}
    # The aggregate is authoritative. Discard a torn final line from an interrupted write.
    data = path.read_bytes()
    complete = data.rfind(b"\n") + 1
    if complete != len(data):
        with path.open("r+b") as stream:
            stream.truncate(complete)
    if not complete:
        return {}
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(FIELDS):
            raise ValueError(f"Unexpected CSV header in {path}")
        rows = {}
        for row in reader:
            run_id = row["run_id"]
            if row.keys() != set(FIELDS) or None in row.values() or run_id in rows:
                raise ValueError(f"Invalid or duplicate row in {path}: {run_id}")
            rows[run_id] = row
        return rows


def writer(stream):
    return csv.DictWriter(stream, FIELDS, lineterminator="\n")


def flush(stream):
    stream.flush()
    os.fsync(stream.fileno())


def program_writers(stack, work, programs, previous):
    writers = {}
    for program in programs:
        path = ROOT / program / "stats" / "runs.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=work, delete=False, mode="w",
                                         encoding="utf-8", newline="") as stream:
            pending = Path(stream.name)
            out = writer(stream)
            out.writeheader()
            out.writerows(row for row in previous.values() if row["program"] == program)
        pending.replace(path)
        stream = stack.enter_context(path.open("a", newline="", encoding="utf-8"))
        writers[program] = (writer(stream), stream)
    return writers


def stop_process(proc):
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        if proc.poll() is None:
            proc.kill()
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    proc.communicate()


def invoke(command, deadline):
    timeout = None if deadline is None else deadline - time.monotonic()
    if timeout is not None and timeout <= 0:
        raise RuntimeError("Smoke-test time limit reached")
    started = time.perf_counter()
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding="utf-8", errors="replace", start_new_session=os.name != "nt") as proc:
        try:
            output, _ = proc.communicate(timeout=timeout)
        except (KeyboardInterrupt, subprocess.TimeoutExpired):
            stop_process(proc)
            raise
    wall_s = time.perf_counter() - started
    lines = output.splitlines()
    metrics = [line.removeprefix("SMT_METRICS ") for line in lines if line.startswith("SMT_METRICS ")]
    if proc.returncode or len(metrics) != 1:
        excerpt = "\n".join(line[:400] for line in lines[-6:])
        raise RuntimeError(f"Generator exit {proc.returncode}, metrics lines {len(metrics)}\n{excerpt}")
    raw = dict(field.split("=", 1) for field in metrics[0].split())
    return {"wall_s": round(wall_s, 6), "smt_wall_s": float(raw["smt_wall_s"]),
            **{field: int(raw[field]) for field in COUNTS}}


def check_metrics(metrics, mode, cold):
    if any(metrics[key] < 0 for key in COUNTS):
        raise ValueError("Negative SMT count")
    if not math.isfinite(metrics["smt_wall_s"]) or not 0 <= metrics["smt_wall_s"] <= metrics["wall_s"]:
        raise ValueError("Invalid SMT timing")
    if sum(metrics[key] for key in (EXACT, GEN, CORE, NOW)) != metrics["proved"]:
        raise ValueError("Closure reasons do not sum to the number of proved parts")
    if sum(metrics[key] for key in ("proved", "open", "errors", "refuted")) != metrics["parts"]:
        raise ValueError("SMT results do not sum to the number of parts")
    if (cold or mode == "none") and any(metrics[key] for key in (EXACT, GEN, CORE)):
        raise ValueError("Historical proof reused without a warm store")
    if "--smt-slice" not in MODES[mode] and (metrics[GEN] or metrics["gen_solve_calls"]):
        raise ValueError("Generalized queries used outside a slicing mode")
    if "--smt-cores" not in MODES[mode] and any(
        metrics[key] for key in (CORE, "core_extract_calls", "core_recheck_calls")
    ):
        raise ValueError("Unsat cores used outside a core mode")


def run_one(run, plan, work, args, deadline):
    run_id, program, version, mode, repeat = run
    cold = version == "cold"
    source_dir = ROOT / program
    source = (source_dir / "original" / plan["programs"][program] if cold
              else source_dir / "mutations" / f"{version}.rcs")
    snapshot = work / "snapshots" / program / mode / f"r{repeat}.mv.db"
    with tempfile.TemporaryDirectory(dir=work, prefix="run-") as directory:
        dest = Path(directory)
        store = dest / "store"
        database = store.with_suffix(".mv.db")
        command = [
            args.java, "-jar", str(args.jar), "-s", str(source), "-o", str(dest),
            "-p", args.cvc5, "-x", plan["extra_invariants"], "-t", plan["temporal"],
            "--smt-timeout", str(plan["query_ms"]), "--smt-threads", str(plan["threads"]),
            "--smt-vc-timeout", "0", "--no-smt-queries", *MODES[mode],
        ]
        if mode != "none":
            command.extend(("--store", str(store)))
            if not cold:
                if not snapshot.is_file():
                    raise FileNotFoundError(f"Cold snapshot missing for {run_id}: {snapshot}")
                shutil.copyfile(snapshot, database)
        metrics = invoke(command, deadline)
        check_metrics(metrics, mode, cold)
        if mode != "none" and cold:
            snapshot.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(database, snapshot)
    return dict(run_id=run_id, program=program, mutation=version, mode=mode, repeat=repeat,
                query_ms=plan["query_ms"], threads=plan["threads"], **metrics)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jar", type=Path, default=ROOT / "generator.jar")
    parser.add_argument("--java", default="java")
    parser.add_argument("--cvc5", default=os.environ.get("CVC5") or "-")
    parser.add_argument("--smoke", metavar="PROGRAM", help="run cold, M2 and M6 for one program")
    parser.add_argument("--smoke-seconds", type=float, help="total time limit for this smoke-test invocation")
    args = parser.parse_args()
    args.jar = args.jar.resolve(strict=True)
    if args.smoke_seconds is not None and (not args.smoke or args.smoke_seconds <= 0):
        parser.error("--smoke-seconds requires --smoke and a positive value")
    plan = json.loads((ROOT / "plan.json").read_text(encoding="utf-8"))
    if args.smoke and args.smoke not in plan["programs"]:
        parser.error(f"program not in plan: {args.smoke}")
    runs = list(scheduled_runs(plan, args.smoke))
    work = ROOT / "work" / "smoke" if args.smoke else ROOT / "work"
    work.mkdir(parents=True, exist_ok=True)
    aggregate = ROOT / "work" / "smoke_runs.csv" if args.smoke else ROOT / "runs.csv"
    previous = load_rows(aggregate)
    run_ids = {run[0] for run in runs}
    if any(run_id not in run_ids or int(row["query_ms"]) != plan["query_ms"]
           or int(row["threads"]) != plan["threads"] for run_id, row in previous.items()):
        raise ValueError(f"Existing rows do not match this plan: {aggregate}")
    deadline = None if args.smoke_seconds is None else time.monotonic() + args.smoke_seconds
    completed = len(previous)
    with ExitStack() as stack:
        program_outputs = {} if args.smoke else program_writers(stack, work, plan["programs"], previous)
        stream = stack.enter_context(aggregate.open("a", newline="", encoding="utf-8"))
        out = writer(stream)
        if stream.tell() == 0:
            out.writeheader()
            flush(stream)
        for run in runs:
            if run[0] in previous:
                continue
            row = run_one(run, plan, work, args, deadline)
            out.writerow(row)
            flush(stream)
            if program_outputs:
                program_out, program_stream = program_outputs[row["program"]]
                program_out.writerow(row)
                flush(program_stream)
            completed += 1
            print(f"[{completed}/{len(runs)}] {row['program']} {row['mutation']} {row['mode']} "
                  f"r{row['repeat']} wall={row['wall_s']:.2f}s proved={row['proved']} "
                  f"exact={row[EXACT]} gen={row[GEN]} core={row[CORE]}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except subprocess.TimeoutExpired:
        sys.exit("Smoke-test time limit reached")
    except (KeyError, OSError, RuntimeError, ValueError) as error:
        sys.exit(str(error))
