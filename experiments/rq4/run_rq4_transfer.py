#!/usr/bin/env python3
"""Run the three cumulative RQ4 proof-transfer modes with the pinned generator."""
import argparse
import concurrent.futures
import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import textwrap
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


MODES = ("fingerprint", "key_fits", "replay")
RUNGS = {"as written": 1, "renamed": 2, "with definitions": 3, "standard": 4}
VERSIONS = tuple(f"M{i}" for i in range(1, 12))
HEADER = re.compile(r"(?m)^\(\* GENERATED key=(.*?) keyhash=([0-9a-f]+) fp=([0-9a-f]+) \*\)$")
DEFS = re.compile(r"(?m)^\(\* DEFS (.*?) \*\)$")
BLOCK = re.compile(r"(?s)\(\* PROOF-BEGIN (\S+) \*\)\n(.*?)\(\* PROOF-END \1 \*\)")
RUNG = re.compile(r"\(\* replayed: ([^,]+), from a proof of an earlier version \*\)")
BAD_BUILD = re.compile(
    r"(?im)^\*{3} (?:Timeout\b|Undefined session\b|Bad session\b|No such file\b|"
    r"Failed to start\b|Cannot find\b|Out of memory\b|"
    r"Error in (?:ML|Bash) system\b)|(?:java|Isabelle).{0,40}OutOfMemoryError"
)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def json_text(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def atomic_write(path, text):
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False
    ) as output:
        output.write(text)
        output.flush()
        os.fsync(output.fileno())
    os.replace(output.name, path)


def content(path):
    return path.read_text(encoding="utf-8")


def normalized(proof):
    return textwrap.dedent(proof).strip()


def keyed(name):
    return hashlib.sha256(name.encode("utf-8")).hexdigest()[:16]


@dataclass
class Condition:
    name: str
    key: str
    fingerprint: str
    definitions: dict
    blocks: dict


def condition_file(file):
    text = content(file)
    header = HEADER.search(text)
    if not header:
        return None
    definitions = dict(item.split("=", 1) for item in DEFS.search(text)[1].split())
    blocks = dict(BLOCK.findall(text))
    require(blocks, f"No proof markers: {file}")
    return Condition(file.stem, header[2], header[3], definitions, blocks)


def statuses(folder):
    result = {}
    for line in content(folder / "VerificationStatus.txt").splitlines():
        fields = line.split()
        if len(fields) <= 3 or fields[1] not in ("open", "proved"):
            continue
        for field in fields[3:]:
            name, _, status = field.partition("=")
            if status in ("isabelle", "open", "solver", "unchecked", "failed"):
                result[fields[0], name] = status
    require(result, f"No statuses in {folder}")
    return result


def moved_definitions(before, now):
    # ProofRenaming.definitions and ProofKeeper.definitionsMoved in the pinned JAR.
    by_hash = {}
    for name, digest in now.items():
        by_hash.setdefault(digest, name)
    moved = {}
    for name, digest in before.items():
        target = by_hash.get(digest)
        if (
            name not in ("fixed", "everywhere") and digest != now.get(name)
            and target is not None and target != name and digest != before.get(target)
        ):
            moved[name] = target
    return moved


def relations(before, source_blocks, after):
    """Index correspondences and the exact/key source selected by AssignBlock."""
    old_by_key = {}
    exact_by_hash = {}
    for old in before.values():
        old_by_key.setdefault(old.key, old)
        for part in old.blocks:
            if (old.name, part) in source_blocks:
                exact_by_hash.setdefault((old.fingerprint, part), (old.name, part))

    existing = set()
    exact_sources = {}
    key_sources = {}
    for fresh in after.values():
        old = old_by_key.get(fresh.key)
        moved = moved_definitions(old.definitions, fresh.definitions) if old else {}
        reverse = {new: previous for previous, new in moved.items()}
        for part in fresh.blocks:
            target = fresh.name, part
            exact = exact_by_hash.get((fresh.fingerprint, part))
            if exact:
                exact_sources[target] = exact
            if old and (part in reverse or part not in moved):
                source = old.name, reverse.get(part, part)
                if source in source_blocks:
                    key_sources[target] = source
            existing.update(source for source in (exact, key_sources.get(target)) if source)
    return existing, exact_sources, key_sources


def seed_mode(directory, baseline, mode):
    for file in baseline:
        text = content(file)
        if mode == "fingerprint":
            # Isolate the first branch without changing proofs, fingerprints, or the JAR.
            # Keeping the generated header lets ProofKeeper still archive displaced proofs.
            artificial = "RQ4_FINGERPRINT_ONLY_" + file.stem
            text, replaced = HEADER.subn(
                lambda match: f"(* GENERATED key={artificial} keyhash={keyed(artificial)}"
                f" fp={match[3]} *)",
                text,
            )
            require(replaced == 1, f"Invalid GENERATED header: {file}")
        (directory / file.name).write_text(text, encoding="utf-8", newline="\n")


def run_generator(directory, input_file, settings, jar, java, mode, timeout):
    command = [
        str(java), "-Disabelle=" + settings["isabelle_home"], "-jar", str(jar),
        "-s", str(input_file), "-o", str(directory), "-t", settings["settings"]["temporal"],
        "-x", settings["settings"]["extra_invariants"],
        "--check", str(settings["settings"]["final_check_seconds"]),
    ]
    if mode == "replay":
        command += ["--replay", str(settings["settings"]["final_check_seconds"])]
    with (directory / "generator.log").open("wb") as log:
        log.write(("argv " + json_text(command) + "\n").encode("utf-8"))
        log.flush()
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
        try:
            code = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)],
                               stdout=log, stderr=subprocess.STDOUT, check=False, timeout=30)
            else:
                process.kill()
            process.wait(timeout=30)
            raise RuntimeError(f"Generator exceeded {timeout}s: {directory}")
    log = (directory / "generator.log").read_text(encoding="utf-8", errors="replace")
    require(code in (0, 3) and (directory / "VerificationReport.txt").is_file(),
            f"Generator/FinalCheck exit {code}: {directory / 'generator.log'}")
    require("Proving with " not in log and "SMT_METRICS " not in log, f"SMT started: {directory}")
    require("no Isabelle found" not in log, f"Isabelle unavailable: {directory}")
    for build in directory.glob("isabelle-work/*/build.out"):
        bad = BAD_BUILD.search(build.read_text(encoding="utf-8", errors="replace"))
        require(not bad, f"Isabelle infrastructure error: {build}: {bad[0] if bad else ''}")
    return log


def check_preservation(source_blocks, targets, directory):
    index = {}
    for file in sorted((directory / "archive").rglob("*.thy*")):
        for part, block in BLOCK.findall(content(file)):
            index.setdefault(normalized(block), []).append(("archive", str(file.relative_to(directory)), part))
    for fresh in targets.values():
        for part, block in fresh.blocks.items():
            index.setdefault(normalized(block), []).append(("output", fresh.name + ".thy", part))

    witnesses = {}
    for source, text in source_blocks.items():
        matches = index.get(normalized(text), [])
        require(matches, f"Source proof lost {source}: {directory}")
        name, part = source
        preferred = [match for match in matches
                     if Path(match[1]).name.split(".thy", 1)[0] == name and match[2] == part]
        location = next(iter(preferred or matches))
        witnesses[source] = location
    return witnesses


def analyze(directory, program, version, mode, before, source_blocks, elapsed, log):
    files = sorted(directory.glob(f"{program}_*.thy"))
    after = {file.stem: current for file in files if (current := condition_file(file))}
    found = statuses(directory)
    output_parts = {(name, part) for name, current in after.items() for part in current.blocks}
    require(output_parts == found.keys(), f"FinalCheck omitted parts in {directory}")
    require(set(found.values()) <= {"isabelle", "open", "failed"},
            f"Unexpected solver or unchecked status in {directory}")
    present, exact, same_key = relations(before, source_blocks, after)
    transferred = {}
    for target, status in found.items():
        if status != "isabelle":
            continue
        name, part = target
        block = after[name].blocks[part]
        marked = RUNG.search(block)
        require(mode == "replay" or not marked, f"Unexpected replay at {target}: {directory}")
        rung = RUNGS[marked[1]] if marked else 0
        source = exact.get(target) or (same_key.get(target) if mode != "fingerprint" else None)
        require(source, f"No baseline attribution for {target} in {directory}")
        if target in exact:
            require(not rung and normalized(block) == normalized(source_blocks[source]),
                    f"Exact block changed or replayed: {target} in {directory}")
        if rung == 1:
            require(normalized(RUNG.sub("", block)) == normalized(source_blocks[source]),
                    f"Replay rung 1 altered the text: {target} in {directory}")
        transferred.setdefault(source, []).append((name, part, rung))

    accepted_count = sum(status == "isabelle" for status in found.values())
    report = content(directory / "VerificationReport.txt")
    require(re.search(rf"(?m)^parts\s+\d+, proved {accepted_count} \(solver 0, Isabelle {accepted_count}\)$", report),
            f"Status/report disagreement: {directory}")
    if mode == "replay":
        counters = re.search(r"Replayed stale proofs: Isabelle accepted (\d+) of (\d+)", log)
        emitted_rungs = sum(bool(RUNG.search(block)) for current in after.values() for block in current.blocks.values())
        require(emitted_rungs == (int(counters[1]) if counters else 0),
                f"Replay log and output markers disagree: {directory}")

    preserved = check_preservation(source_blocks, after, directory)
    disappeared = sorted(source_blocks.keys() - present)
    best_rung = {source: min(match[2] for match in matches) for source, matches in transferred.items()}
    counts = Counter(best_rung.values())
    require(not set(disappeared).intersection(transferred), f"Accepted a disappeared part in {directory}")
    return {
        "program": program, "mutation": version, "mode": mode, "baseline_parts": len(source_blocks),
        "finalcheck_accepted_base_parts": sum(counts[rung] for rung in range(4)),
        "finalcheck_accepted_targets": accepted_count,
        "disappeared_base_parts": len(disappeared),
        "replay_rung_1_base_parts": counts[1], "replay_rung_2_base_parts": counts[2],
        "replay_rung_3_base_parts": counts[3], "replay_rung_4_new_parts": counts[4],
        "replay_rung_4_new_targets": sum(match[2] == 4 for matches in transferred.values() for match in matches),
        "finalcheck_rejected_targets": sum(status == "failed" for status in found.values()),
        "source_texts_preserved": len(preserved), "source_texts_missing": len(source_blocks) - len(preserved),
        "disappeared_pairs": json_text(disappeared),
        "accepted_mapping": json_text([[source, matches] for source, matches in sorted(transferred.items())]),
        "preservation_mapping": json_text([[source, evidence] for source, evidence in sorted(preserved.items())]),
        "wall_s": round(elapsed, 3), "output_directory": str(directory),
    }


def run_pair(program, version, baseline, source_blocks, source, settings, run_dir, jar, java, timeout, signature):
    checkpoint = run_dir / f"{program}-{version}.json"
    if checkpoint.exists():
        saved = json.loads(content(checkpoint))
        if saved["signature"] == signature and all(
            (Path(row["output_directory"]) / "VerificationReport.txt").is_file() for row in saved["rows"]
        ):
            return saved["rows"]

    attempt = Path(tempfile.mkdtemp(prefix=f"{program}-{version}-", dir=run_dir))
    before = {file.stem: condition_file(file) for file in baseline}
    rows = []
    for mode in MODES:
        directory = attempt / mode
        directory.mkdir()
        seed_mode(directory, baseline, mode)
        start = time.monotonic()
        log = run_generator(directory, source, settings, jar, java, mode, timeout)
        rows.append(analyze(directory, program, version, mode, before, source_blocks,
                            time.monotonic() - start, log))
    require(len({row["disappeared_pairs"] for row in rows}) == 1, f"Modes disagree on disappeared parts: {attempt}")
    atomic_write(checkpoint, json_text({"signature": signature, "rows": rows}) + "\n")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--run-timeout", type=int, default=900)
    parser.add_argument("--pair", action="append", help="Restrict execution to Program/Mn for a smoke check")
    args = parser.parse_args()
    require(args.jobs > 0 and args.run_timeout > 0, "Jobs and run timeout must be positive")
    root = args.artifacts.resolve(strict=True)
    settings = json.loads(content(root / "paths.json"))
    jar, java = Path(settings["generator"]), Path(settings["java"])
    jar_hash = sha256(jar)
    require(jar_hash == settings["generator_sha256"], f"Generator JAR hash changed: {jar}")
    require(Path(settings["isabelle"]).is_file(), "Isabelle executable missing")

    with (root / "rq4_baseline.csv").open(encoding="utf-8", newline="") as stream:
        baseline_rows = list(csv.DictReader(stream))
    require(len({row["program"] for row in baseline_rows}) == len(baseline_rows), "Duplicate baseline program")

    run_dir = root / "work" / "transfer_runs"
    run_dir.mkdir(parents=True, exist_ok=True)
    logfile = run_dir.parent / "rq4_transfer.log"

    with logfile.open("a", encoding="utf-8", buffering=1) as logfile_stream:
        def log(message):
            print(message, file=logfile_stream)

        log(f"Starting RQ4 transfer; generator_sha256={jar_hash}; jobs={args.jobs}")
        planned = {}
        baseline_count = 0
        for row in baseline_rows:
            program = row["program"]
            accepted = int(row["finalcheck_accepted_blocks"])
            if not accepted:
                log(f"{program}: skipped (no provable SMT-open baseline parts)")
                continue
            baseline_count += accepted
            pairs = [tuple(pair) for pair in json.loads(row["accepted_vc_part_pairs"])]
            info = settings["programs"][program]
            directory = Path(info["baseline_directory"])
            baseline = [directory / f"{name}.thy" for name in sorted({name for name, _ in pairs})]
            before = {file.stem: condition_file(file) for file in baseline}
            proof_texts = {(name, part): before[name].blocks[part] for name, part in pairs}
            require(len(proof_texts) == accepted, f"Invalid baseline pairs for {program}")
            require({pair for pair, value in statuses(directory).items() if value == "isabelle"} == set(pairs),
                    f"Baseline FinalCheck and manifest disagree for {program}")
            stored = {(name, part) for name, cond in before.items() for part, block in cond.blocks.items()
                      if normalized(block) != "sorry" and re.search(r"\b(?:by|proof|apply|done)\b", block)
                      and not re.search(r"\bsorry\b", block)}
            require(stored == set(pairs), f"Unlisted proof in the baseline seed for {program}")
            baseline_hash = [sha256(file) for file in baseline]
            for version in VERSIONS:
                source = Path(info["mutations"][version])
                fingerprint = [sha256(Path(__file__)), jar_hash, settings["settings"],
                               str(java), settings["isabelle"], baseline_hash, sha256(source)]
                signature = hashlib.sha256(json_text(fingerprint).encode("utf-8")).hexdigest()
                planned[f"{program}/{version}"] = (
                    program, version, baseline, proof_texts, source, settings, run_dir, jar, java,
                    args.run_timeout, signature,
                )
        require(baseline_count == 24 and len(planned) == 33, f"Unexpected baseline size: {baseline_count}/{len(planned)}")
        chosen = list(dict.fromkeys(args.pair)) if args.pair else list(planned)
        require(set(chosen) <= planned.keys(), "Unknown pair for --pair")
        results = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            futures = {pool.submit(run_pair, *planned[key]): key for key in chosen}
            for future in concurrent.futures.as_completed(futures):
                key = futures[future]
                try:
                    results[key] = future.result()
                except Exception as error:
                    log(f"ERROR {key}: {error}")
                else:
                    counts = [str(row["finalcheck_accepted_base_parts"]) for row in results[key]]
                    log(f"{key}: FinalCheck " + "/".join(counts) + f" ({len(results)}/{len(chosen)} pairs)")
        require(len(results) == len(chosen), f"{len(chosen)-len(results)} failed pairs; see {logfile}")
        for mode in MODES:
            rows = [row for key in chosen for row in results[key] if row["mode"] == mode]
            totals = Counter()
            for row in rows:
                totals.update({name: value for name, value in row.items() if isinstance(value, int)})
            print(f"{mode}: {len(rows)} pairs, {totals['finalcheck_accepted_base_parts']} reused, "
                  f"{totals['disappeared_base_parts']} disappeared, {totals['replay_rung_4_new_parts']} new, "
                  f"{totals['source_texts_missing']} lost")
        if not args.pair:
            matrix = [row for key in chosen for row in results[key]]
            require(len(matrix) == 99, "Incomplete transfer matrix")
            csv_buffer = io.StringIO(newline="")
            writer = csv.DictWriter(csv_buffer, fieldnames=list(matrix[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(matrix)
            atomic_write(root / "rq4_transfer.csv", csv_buffer.getvalue())
            log("Completed all 33 pairs and 99 mode outcomes.")


if __name__ == "__main__":
    main()
