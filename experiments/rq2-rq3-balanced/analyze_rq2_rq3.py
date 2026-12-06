"""Build the RQ2 and RQ3 reports from completed experiment runs."""

import csv
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

from run_experiment import CORE, COUNTS, EXACT, FIELDS, GEN, NOW, ROLES, check_metrics, scheduled_runs


ROOT = Path(__file__).resolve().parent
EXTRA_ROLES = ("gen_solve", "core_extract", "core_recheck")
STABILITY_MUTATIONS = ("M2", "M5", "M6", "M7", "M3", "M9")
INTEGER_FIELDS = {"repeat", "query_ms", "threads", *COUNTS}


def read_runs(path):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(FIELDS):
            raise ValueError(f"{path}: неожиданные столбцы")
        rows = []
        for raw in reader:
            try:
                if raw.keys() != set(FIELDS) or None in raw.values():
                    raise ValueError("неполная строка")
                row = {key: int(value) if key in INTEGER_FIELDS else value for key, value in raw.items()}
                for key in ("wall_s", "smt_wall_s"):
                    row[key] = float(row[key])
                    if not math.isfinite(row[key]):
                        raise ValueError(f"неконечное значение {key}")
            except ValueError as error:
                raise ValueError(f"{path}, строка {reader.line_num}: {error}") from error
            rows.append(row)
        return rows


def audit(rows, expected, plan):
    ids = Counter(row["run_id"] for row in rows)
    good, closure, invalid, metadata = {}, [], [], []
    for row in rows:
        run_id = row["run_id"]
        key = (row["program"], row["mutation"], row["mode"], row["repeat"])
        if sum(row[field] for field in (EXACT, GEN, CORE, NOW)) != row["proved"]:
            closure.append(run_id)
        if expected.get(run_id) != key or any(row[field] != plan[field] for field in ("query_ms", "threads")):
            metadata.append(run_id)
            continue
        try:
            check_metrics(row, row["mode"], row["mutation"] == "cold")
        except ValueError as error:
            invalid.append((run_id, str(error)))
            continue
        if ids[run_id] == 1 and row["errors"] == 0 and row["untranslated"] == 0:
            good[key] = row
    return {
        "expected": len(expected),
        "completed": len(ids.keys() & expected.keys()),
        "missing": sorted(expected.keys() - ids.keys()),
        "duplicates": sorted(key for key, count in ids.items() if count > 1),
        "unexpected": sorted(ids.keys() - expected.keys()),
        "metadata": metadata,
        "closure": closure,
        "invalid": invalid,
        "rows": rows,
        "good": good,
    }


def percent(numerator, denominator):
    return 100 * numerator / denominator if denominator else None


def numbers(row):
    return {
        "wall": row["wall_s"],
        "smt": row["smt_wall_s"],
        "coverage": percent(row["proved"], row["parts"]),
        "proved": row["proved"],
        "exact": percent(row[EXACT], row["proved"]),
        "gen": percent(row[GEN], row["proved"]),
        "core": percent(row[CORE], row["proved"]),
        "reuse": percent(row[EXACT] + row[GEN] + row[CORE], row["proved"]),
        "full": row["full_solve_calls"],
        "all_calls": sum(row[f"{role}_calls"] for role in ROLES),
        "extra_calls": sum(row[f"{role}_calls"] for role in EXTRA_ROLES),
        "extra_ms": sum(row[f"{role}_sum_ms"] for role in EXTRA_ROLES),
        **{f"{role}_{unit}": row[f"{role}_{unit}"] for role in EXTRA_ROLES for unit in ("calls", "sum_ms")},
    }


def reduce_columns(cells, statistic):
    values = defaultdict(list)
    for cell in cells:
        for key, value in cell.items():
            if value is not None:
                values[key].append(value)
    return {key: statistic(column) for key, column in values.items()}


def add_deltas(cell, baseline, reference):
    for key in ("wall", "smt"):
        delta = cell[key] - baseline[key]
        cell[f"{key}_{reference}_delta"] = delta
        cell[f"{key}_{reference}_pct"] = percent(delta, baseline[key])
    if reference == "none":
        for key in ("full", "all_calls"):
            cell[f"{key}_pct"] = percent(cell[key] - baseline[key], baseline[key])
        cell["proved_delta"] = cell["proved"] - baseline["proved"]
        if "coverage" in cell and "coverage" in baseline:
            cell["coverage_delta"] = cell["coverage"] - baseline["coverage"]


def summarize(plan, good):
    groups, used_repeats = {}, {}
    for program in plan["programs"]:
        for mutation in ("cold", *plan["mutations"]):
            repeats = [
                repeat for repeat in range(1, plan["repeats"] + 1)
                if all((program, mutation, mode, repeat) in good for mode in plan["modes"])
            ]
            used_repeats[program, mutation] = len(repeats)
            if not repeats:
                continue
            for mode in plan["modes"]:
                groups[program, mutation, mode] = reduce_columns(
                    (numbers(good[program, mutation, mode, repeat]) for repeat in repeats), statistics.median
                )
            baselines = {name: groups[program, mutation, name].copy() for name in ("none", "exact")}
            for mode in plan["modes"]:
                for name, baseline in baselines.items():
                    add_deltas(groups[program, mutation, mode], baseline, name)
    return groups, used_repeats


def mean_cell(groups, programs, mutations, mode):
    return reduce_columns(
        (groups.get((program, mutation, mode), {}) for program in programs for mutation in mutations),
        statistics.mean,
    )


def fmt(value, *, signed=False, suffix=""):
    if value is None:
        return "—"
    if round(value, 2) == 0:
        value = 0
        signed = False
    return f"{value:+.2f}{suffix}" if signed else f"{value:.2f}{suffix}"


def table(header, rows):
    return [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join("---" for _ in header) + " |",
        *("| " + " | ".join(map(str, row)) + " |" for row in rows),
        "",
    ]


def timing(cell, key, reference):
    seconds = fmt(cell.get(f"{key}_{reference}_delta"), signed=True, suffix=" с")
    change = fmt(cell.get(f"{key}_{reference}_pct"), signed=True, suffix="%")
    return f"{seconds} ({change})"


def calls(cell, key):
    return f"{fmt(cell.get(key + '_calls'))} / {fmt(cell.get(key + '_sum_ms'))}"


def cold_table(groups, programs, modes, combined):
    scopes = [(program, (program,)) for program in programs]
    if combined:
        scopes.append(("Среднее по программам", programs))
    rows = []
    for scope, names in scopes:
        for mode in modes:
            cell = mean_cell(groups, names, ("cold",), mode)
            rows.append([
                scope, mode, fmt(cell.get("wall")), fmt(cell.get("smt")),
                timing(cell, "wall", "none"), timing(cell, "smt", "none"),
                fmt(cell.get("coverage"), suffix="%"),
                calls(cell, "gen_solve"), calls(cell, "core_extract"), calls(cell, "core_recheck"),
                f"{fmt(cell.get('extra_calls'))} / {fmt(cell.get('extra_ms'))}",
            ])
    return table([
        "Программа", "Режим", "Wall, с", "SMT, с", "Δ Wall к none", "Δ SMT к none", "Доказано",
        "Обобщение, выз. / мс", "Извлечение ядра, выз. / мс", "Перепроверка ядра, выз. / мс",
        "Все дополнительные, выз. / мс",
    ], rows)


def reuse(cell):
    total, exact, gen, core = (fmt(cell.get(key), suffix="%") for key in ("reuse", "exact", "gen", "core"))
    return f"{total} ({exact} / {gen} / {core})"


def change_calls(cell):
    return " / ".join(fmt(cell.get(f"{key}_pct"), signed=True, suffix="%") for key in ("full", "all_calls"))


def change_proved(cell):
    count = fmt(cell.get("proved_delta"), signed=True, suffix=" част.")
    coverage = fmt(cell.get("coverage_delta"), signed=True, suffix=" п.п.")
    return f"{count} / {coverage}"


def warm_tables(groups, programs, mutations, modes):
    cells = {(mutation, mode): mean_cell(groups, programs, (mutation,), mode)
             for mutation in mutations for mode in modes}
    overall = {mode: mean_cell(groups, programs, mutations, mode) for mode in modes}
    sections = [
        ("Переиспользование доказанных частей", "Всего (exact / gen / core) в процентах от доказанных частей.", reuse),
        ("Число вызовов относительно none", "Δ основных / Δ всех вызовов. Все вызовы включают обобщение и обе операции с ядрами.",
         change_calls),
        ("Полное время", "Δ к none / Δ к exact в секундах и процентах.",
         lambda cell: " / ".join(timing(cell, "wall", name) for name in ("none", "exact"))),
        ("Время внутри SMT", "Δ к none / Δ к exact в секундах и процентах.",
         lambda cell: " / ".join(timing(cell, "smt", name) for name in ("none", "exact"))),
        ("Доказанные части относительно none", "Δ числа доказанных частей / Δ доли доказанных частей.",
         change_proved),
    ]
    report = []
    for title, legend, render in sections:
        rows = [[mutation, *(render(cells[mutation, mode]) for mode in modes)] for mutation in mutations]
        rows.append(["Среднее M1–M11", *(render(overall[mode]) for mode in modes)])
        report.extend([f"### {title}", "", legend, "", *table(["Правка", *modes], rows)])
    return report


def interval(cells, key, *, signed=False, suffix=""):
    values = [cell[key] for cell in cells if cell.get(key) is not None]
    if not values:
        return "—"
    lo, hi = (fmt(value, signed=signed, suffix=suffix) for value in (min(values), max(values)))
    return f"{lo} … {hi}"


def stability_table(groups, programs, modes, mutations):
    rows = []
    for mutation in STABILITY_MUTATIONS:
        if mutation not in mutations:
            continue
        for mode in modes:
            if mode == "none":
                continue
            cells = [groups.get((program, mutation, mode), {}) for program in programs]
            rows.append([
                mutation, mode, interval(cells, "reuse", suffix="%"),
                interval(cells, "wall_none_pct", signed=True, suffix="%"),
                interval(cells, "all_calls_pct", signed=True, suffix="%"),
                interval(cells, "coverage_delta", signed=True, suffix=" п.п."),
            ])
    return table(["Правка", "Режим", "Переиспользовано", "Δ Wall к none", "Δ всех вызовов к none",
                  "Δ доли доказанных к none"], rows)


def audit_lines(result):
    rows = result["rows"]
    check_rows = [
        ("Ожидаемые run_id с результатом", f"{result['completed']} из {result['expected']}"),
        ("Пропущенные / дублированные / неожиданные run_id",
         " / ".join(str(len(result[key])) for key in ("missing", "duplicates", "unexpected"))),
        ("Строки с расхождениями по плану", len(result["metadata"])),
        ("Запуски с ошибками SMT / всего ошибок",
         f"{sum(row['errors'] > 0 for row in rows)} / {sum(row['errors'] for row in rows)}"),
        ("Не переведено в SMT / опровергнуто", f"{sum(row['untranslated'] for row in rows)} / "
         f"{sum(row['refuted'] for row in rows)}"),
        ("Запуски с OPEN / всего открытых частей",
         f"{sum(row['open'] > 0 for row in rows)} / {sum(row['open'] for row in rows)}"),
        ("Нарушения closed_exact_cache + closed_gen_cache + closed_core_cache + closed_proved_this_run == proved",
         len(result["closure"])),
        ("Строки, отклонённые check_metrics", len(result["invalid"])),
    ]
    lines = [
        *table(["Проверка", "Результат"], check_rows),
        "CSV содержит завершённые запуски. Тайм-ауты отдельных запросов и причины статуса OPEN "
        "в нём не выделены. Проверка полноты показывает, сколько запусков осталось без результата.",
        "",
    ]
    for key in ("missing", "duplicates", "unexpected", "metadata", "closure", "invalid"):
        if result[key]:
            lines.extend([f"**{key}** ({len(result[key])}) — " + ", ".join(map(str, result[key][:10])), ""])
    return lines


def render(plan, groups, used_repeats, result, programs, local_ok, program=None):
    combined = program is None
    effective = sorted({used_repeats[name, mutation] for name in programs
                        for mutation in ("cold", *plan["mutations"])})
    lines = [
        "# RQ2 и RQ3" + (f" · {program}" if program else ""),
        "",
        f"Лимит запроса — {plan['query_ms']} мс. SMT-потоков — {plan['threads']}. "
        f"Повторов по актуальному плану — {plan['repeats']}.",
        "",
        "## Полнота и проверка данных",
        "",
        *audit_lines(result),
    ]
    if combined:
        local_rows = [[name, count, "совпадает" if matches else "расходится"]
                      for name, (count, matches) in local_ok.items()]
        lines.extend(table(["Программа", "Строки в stats/runs.csv", "Сверка с общим CSV"], local_rows))
        if plan.get("run_count") != result["expected"]:
            lines.extend([f"В поле run_count задано {plan.get('run_count')}, "
                          f"а комбинации из плана дают {result['expected']} запусков.", ""])
    if plan["repeats"] != 3:
        lines.extend(["В задании указаны три повтора. Расчёт использует фактически запланированные повторы "
                      + ", ".join(map(str, range(1, plan["repeats"] + 1))) + ".", ""])
    lines.extend([
        "В анализ входят повторы, где присутствуют корректные результаты всех пяти режимов "
        "для той же программы и версии. Число таких повторов на комбинацию — "
        + ", ".join(map(str, effective)) + ".",
        "",
        "Для каждого показателя сначала берётся медиана по повторам. Проценты доказанных и "
        "переиспользованных частей считаются внутри каждого запуска до медианы. Дельты рассчитываются "
        "между медианами режимов для той же программы и версии. Относительная дельта — разность, "
        "делённая на значение базового режима. Прочерк означает отсутствие данных или нулевой знаменатель.",
        "",
        ("Общая таблица усредняет программы с равным весом. Итоговая строка RQ2 усредняет "
         "комбинации программы и правки. " if combined else "Итоговая строка RQ2 усредняет правки. ")
        + "Средние в секундах и процентах рассчитываются отдельно, поэтому их знаки могут различаться. "
        "Для двух повторов медиана равна полусумме значений.",
        "",
        "## RQ3. Холодный запуск",
        "",
        *cold_table(groups, programs, plan["modes"], combined),
        "## RQ2. Запуск после правки",
        "",
        *warm_tables(groups, programs, plan["mutations"], plan["modes"]),
    ])
    if combined:
        lines.extend([
            "## Стабильность между программами",
            "",
            "Минимум и максимум по программам для каждого режима и правки. Отрицательная дельта "
            "времени или вызовов означает сокращение относительно none.",
            "",
            *stability_table(groups, programs, plan["modes"], plan["mutations"]),
        ])
    return "\n".join(lines)


def print_changes(label, groups, programs, versions, modes):
    changes = []
    for mode in modes:
        if mode != "none":
            cell = mean_cell(groups, programs, versions, mode)
            changes.append(f"{mode} {fmt(cell.get('wall_none_pct'), signed=True, suffix='%')}")
    print(f"{label} · Δ Wall к none — " + ", ".join(changes))


def main():
    plan = json.loads((ROOT / "plan.json").read_text(encoding="utf-8"))
    programs = tuple(plan["programs"])
    expected = {run_id: (program, mutation, mode, repeat)
                for run_id, program, mutation, mode, repeat in scheduled_runs(plan, None)}
    rows = read_runs(ROOT / "runs.csv")
    result = audit(rows, expected, plan)
    groups, used_repeats = summarize(plan, result["good"])
    by_program = {program: [row for row in rows if row["program"] == program] for program in programs}
    local_ok = {}
    for program in programs:
        try:
            local = read_runs(ROOT / program / "stats" / "runs.csv")
            local_ok[program] = len(local), (local == by_program[program])
        except (OSError, ValueError) as error:
            local_ok[program] = 0, False
            print(error, file=sys.stderr)
    report = render(plan, groups, used_repeats, result, programs, local_ok)
    (ROOT / "summary_tables.md").write_text(report, encoding="utf-8", newline="\n")
    for program in programs:
        scope = audit(by_program[program], {key: value for key, value in expected.items() if value[0] == program}, plan)
        report = render(plan, groups, used_repeats, scope, (program,), local_ok, program=program)
        (ROOT / program / "stats" / "summary.md").write_text(report, encoding="utf-8", newline="\n")
    print(f"Матрица {result['completed']}/{result['expected']}, {plan['repeats']} повтора, "
          f"ошибок SMT — {sum(row['errors'] for row in rows)}, нарушений баланса — {len(result['closure'])}.")
    print_changes("RQ3", groups, programs, ("cold",), plan["modes"])
    print_changes("RQ2", groups, programs, plan["mutations"], plan["modes"])
    print(f"Сводок записано — {1 + len(programs)}.")
    problems = any(result[key] for key in ("missing", "duplicates", "unexpected", "metadata", "closure", "invalid"))
    return int(problems or len(result["good"]) != len(expected) or not all(matches for _, matches in local_ok.values()))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        sys.exit(main())
    except (OSError, KeyError, ValueError) as error:
        sys.exit(str(error))
