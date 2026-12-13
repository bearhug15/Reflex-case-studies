#!/usr/bin/env python3
"""Measure the real Isabelle build cache and render the RQ4 report from four CSVs."""
import argparse
import concurrent.futures
import csv
import hashlib
import json
import statistics
import subprocess
import tempfile
from pathlib import Path


MEASUREMENT = "wall_ms build_calls base_builds cache_entries_before cache_entries_after accepted_blocks rejected_blocks"
CACHE_FIELDS = ("program mode repeat " + MEASUREMENT + " isabelle_id theory_set_sha256 verdict_file").split()
CONTROL_FIELDS = (
    "program control target result " + MEASUREMENT
    + " original_isabelle_id isabelle_id original_cache_entries target_status"
    + " archived_base_parts active_base_parts_after mutation verdict_file"
).split()
MODES = ("cold_with_base", "cold", "warm")
TRANSFER_MODES = ("fingerprint", "key_fits", "replay")
MUTATIONS = tuple(f"M{i}" for i in range(1, 12))


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def load_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def from_tsv(path, fields):
    with path.open(encoding="utf-8", newline="") as stream:
        return [dict(zip(fields, row, strict=True)) for row in csv.reader(stream, delimiter="\t")]


def total(rows, field):
    return sum(int(row[field]) for row in rows)


def run_program(run_dir, row, paths, classpath, java, mutation):
    program = row["program"]
    work = run_dir / program
    work.mkdir()
    pairs = json.loads(row["accepted_vc_part_pairs"])
    require(len(pairs) == int(row["finalcheck_accepted_blocks"]), f"Invalid baseline pairs for {program}")
    (work / "pairs.tsv").write_text("".join("\t".join(pair) + "\n" for pair in pairs), encoding="utf-8")
    settings = paths["settings"]
    details = paths["programs"][program]
    command = [
        str(java), "-Dfile.encoding=UTF-8", "-Disabelle=" + paths["isabelle_home"],
        "-cp", classpath, "Rq4CacheHarness", str(work), program, details["original"],
        details["baseline_directory"], settings["temporal"], settings["extra_invariants"],
        str(settings["final_check_seconds"]), details["mutations"][mutation] if mutation else "", mutation,
    ]
    with (work / "run.log").open("wb") as log:
        log.write((json.dumps(command, ensure_ascii=False) + "\n").encode("utf-8"))
        log.flush()
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
    require(result.returncode == 0, f"{program}: harness exit {result.returncode}, see {work / 'run.log'}")
    return from_tsv(work / "cache.tsv", CACHE_FIELDS), from_tsv(work / "controls.tsv", CONTROL_FIELDS)


def table(lines, headers, rows):
    lines.extend(["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"])
    lines.extend("| " + " | ".join(map(str, row)) + " |" for row in rows)
    lines.append("")


def format_time(value):
    return f"{value:.1f}"


def range_text(values, format_value=str):
    low, high = min(values), max(values)
    return format_value(low) if low == high else f"{format_value(low)}–{format_value(high)}"


def transfer_row(label, rows):
    per_mode = {mode: [row for row in rows if row["mode"] == mode] for mode in TRANSFER_MODES}
    replay = per_mode["replay"]
    accepted = [total(per_mode[mode], "finalcheck_accepted_base_parts") for mode in TRANSFER_MODES]
    rungs = [total(replay, f"replay_rung_{rung}_base_parts") for rung in (1, 2, 3)]
    return [label, total(replay, "baseline_parts"), total(replay, "disappeared_base_parts"),
            *accepted, *rungs, total(replay, "replay_rung_4_new_parts")]


def report(root):
    baseline, transfer, cache, controls = [
        load_csv(root / name) for name in ("rq4_baseline.csv", "rq4_transfer.csv", "rq4_cache.csv", "rq4_controls.csv")
    ]
    eligible = [row["program"] for row in baseline if int(row["finalcheck_accepted_blocks"])]
    expected_transfer = {(p, v, m) for p in eligible for v in MUTATIONS for m in TRANSFER_MODES}
    require(len(transfer) == len(expected_transfer)
            and {(r["program"], r["mutation"], r["mode"]) for r in transfer} == expected_transfer,
            "Incomplete transfer matrix")
    require(all(not int(row["source_texts_missing"]) for row in transfer), "Missing proofs in transfer CSV")
    require(all(row["result"] == "pass" for row in controls), "A control failed")
    repeats = {row["exact_repeat"] for row in baseline}
    require(len(repeats) == 1, "Baseline repeats are inconsistent")
    barrier = next(row for row in baseline if row["program"] == "Barrier")
    lines = [
        "# RQ4. Перенос ручных доказательств и кэш проверок Isabelle/HOL", "",
        "## Базовые доказательства", "",
        f"Основа — холодный повтор exact r{next(iter(repeats))}. "
        f"У Barrier **{barrier['finalcheck_accepted_blocks']} доказуемых открытых частей** после exact. "
        "Для всех его открытых частей Isabelle подтвердила контрпримеры.", "",
    ]
    base_fields = ("program", "vcs", "parts", "open_vcs", "open_parts", "finalcheck_accepted_blocks",
                   "unique_proof_texts", "counterexample_parts")
    table(lines, ("Программа", "УК", "Части", "Открытые УК", "Открытые части", "Принято", "Уникальные тексты",
                  "Контрпримеры"), ([r[field] for field in base_fields] for r in baseline))
    lines += [
        "## Перенос после правок", "",
        "Исчезнувшие части — базовые части без соответствия по отпечатку или ключу с переименованием. "
        "Ступени воспроизведения перечислены в порядке проверки. "
        "Новые доказательства simp/auto учитываются отдельно от повторного принятия.", "",
    ]
    transfer_header = ("Вариант", "Базовые части", "Исчезло", "Fingerprint", "Key + Fits", "Replay",
                       "Исходный текст", "Переименование", "Раскрытие цели", "Новые simp/auto")
    scoped = [transfer_row(program, [row for row in transfer if row["program"] == program]) for program in eligible]
    table(lines, transfer_header, [*scoped, transfer_row("Всего", transfer)])
    lines += [
        "Подтверждено сохранение исходного текста в выходных файлах или архиве для "
        f"**{total(transfer, 'source_texts_preserved')}** экземпляров блоков.", "",
        "### По правкам", "",
    ]
    table(lines, transfer_header,
          (transfer_row(mutation, [row for row in transfer if row["mutation"] == mutation]) for mutation in MUTATIONS))
    lines += [
        "## Кэш проверок и время FinalCheck", "",
        "Таймер охватывает вызов VerificationGate.check, включая сборки Isabelle и работу с кэшем. "
        "Генерация УК, открытие H2 и подготовка файлов выполнялись до замера. "
        "Вызовы Kernel.build и фактические сборки базовых сессий посчитаны отдельно.", "",
        "В cold_with_base использовалась новая базовая сессия программы. В cold базовая сессия уже была собрана, "
        "а таблица kernel_result была пуста. В warm использовался кэш последнего холодного повтора на тех же файлах.", "",
    ]
    summaries = []
    for program in eligible:
        for mode in MODES:
            group = [r for r in cache if (r["program"], r["mode"]) == (program, mode)]
            times = [float(r["wall_ms"]) for r in group]
            summaries.append([
                program, mode, len(group), format_time(statistics.median(times)), range_text(times, format_time),
                range_text([int(r["build_calls"]) for r in group]), range_text([int(r["base_builds"]) for r in group]),
            ])
    table(lines, ("Программа", "Режим", "Повторы", "Медиана, мс", "Мин.–макс., мс", "Вызовы за повтор",
                  "Базовые сборки за повтор"), summaries)
    lines += [
        "## Контрольные проверки", "",
        "Для проверки идентификатора использовался тот же бинарник Isabelle с изменённым значением "
        "Kernel.describe(). Это изолирует смену ключа кэша при неизменных теориях. "
        "В проверке повреждения менялось только тело одного блока в копии теории.", "",
    ]
    control_labels = {
        "invalid_block_warm": "Испорченный блок",
        "isabelle_identity_change": "Смена идентификатора Isabelle",
        "rollback_without_archive": "Откат без выбора архива",
    }
    table(lines, ("Программа", "Контроль", "Цель или правка", "Сборки", "Кэш до → после", "Принято",
                  "Отклонено", "В архиве", "Активных после отката", "Время, мс", "Проверка"), (
        (r["program"], control_labels[r["control"]], r["target"] or r["mutation"] or "—", r["build_calls"],
         f"{r['cache_entries_before']} → {r['cache_entries_after']}", r["accepted_blocks"], r["rejected_blocks"],
         r["archived_base_parts"] or "—", r["active_base_parts_after"] or "—", format_time(float(r["wall_ms"])),
         "пройдена") for r in controls
    ))
    lines += [
        "## Ограничения", "",
        "- Базовый набор относится к одному холодному повтору exact. "
        "Перенос измерен на программах с подтверждёнными ручными доказательствами.",
        "- Исчезновение измерено по идентичности частей в алгоритме переноса. "
        "Логическую эквивалентность произвольных УК отдельно не проверяли.",
        "- В холодном режиме без базовой сессии заново строились теории программы поверх установленного HOL. "
        "Системный файловый кэш не сбрасывался.",
        "- Программы измерялись в отдельных процессах параллельно. На абсолютное время влияет конкуренция "
        "за ресурсы машины. Счётчики сборок измерялись отдельно для каждого вызова.",
        "- Контроль смены идентификатора проверяет разделение записей кэша по ключу на той же установке Isabelle. "
        "Откат проверен для правки из таблицы контролей.", "",
        "Данные и воспроизведение доступны в [baseline](rq4_baseline.csv), [transfer](rq4_transfer.csv), "
        "[cache](rq4_cache.csv), [controls](rq4_controls.csv) и [скрипте](run_rq4_cache.py).", "",
    ]
    (root / "RQ4_REPORT.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--report-only", action="store_true")
    args = parser.parse_args()
    root = args.artifacts.resolve(strict=True)
    if args.report_only:
        report(root)
        return
    paths = json.loads((root / "paths.json").read_text(encoding="utf-8"))
    jar, java = Path(paths["generator"]), Path(paths["java"])
    require(hashlib.sha256(jar.read_bytes()).hexdigest() == paths["generator_sha256"], "Generator hash changed")
    baseline = [r for r in load_csv(root / "rq4_baseline.csv") if int(r["finalcheck_accepted_blocks"])]
    transfer = load_csv(root / "rq4_transfer.csv")
    rollback = next(r for r in transfer if (r["program"], r["mutation"], r["mode"]) == ("Thermopot", "M9", "replay"))
    require(int(rollback["baseline_parts"]) == int(rollback["disappeared_base_parts"]), "Rollback fixture changed")
    work_root = root / "work"
    work_root.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="cache-", dir=work_root))
    classes = work / "classes"
    classes.mkdir()
    helper = Path(__file__).with_name("Rq4CacheHarness.java")
    result = subprocess.run(
        [str(java.with_name("javac.exe")), "-encoding", "UTF-8", "-cp", str(jar), "-d", str(classes), str(helper)],
        capture_output=True, text=True,
    )
    require(result.returncode == 0, result.stderr)
    classpath = f"{classes};{jar}"
    cache, controls, results = [], [], {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        tasks = {pool.submit(run_program, work, row, paths, classpath, java,
                             rollback["mutation"] if row["program"] == rollback["program"] else ""): row["program"]
                 for row in baseline}
        for future in concurrent.futures.as_completed(tasks):
            program = tasks[future]
            results[program] = future.result()
            print(f"{program}: {len(results[program][0])} measurements, {len(results[program][1])} controls", flush=True)
    for row in baseline:
        measurements, tests = results[row["program"]]
        cache.extend(measurements)
        controls.extend(tests)
    require(len(cache) == 30 and len(controls) == 5, "Unexpected measurement matrix")
    write_csv(root / "rq4_cache.csv", CACHE_FIELDS, cache)
    write_csv(root / "rq4_controls.csv", CONTROL_FIELDS, controls)
    report(root)


if __name__ == "__main__":
    main()
