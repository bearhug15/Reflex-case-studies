"""Compare the balanced slice-cores-v2 results with the baseline experiment."""

import json
import statistics
import sys
from pathlib import Path

from analyze_rq2_rq3 import (
    add_deltas, audit, audit_lines, change_calls, change_proved, cold_table, fmt, interval,
    mean_cell, read_runs, reduce_columns, reuse, summarize, table, timing,
)
from run_experiment import MODES, scheduled_runs
from run_slice_cores_v2 import CSV_NAME, MODE, MUTATIONS, PROGRAMS, SETTINGS, schedule


ROOT = Path(__file__).resolve().parent
SUMMARY = "summary_slice_cores_v2.md"
OLD = "slice-cores"
COLD_MODES = ("none", "slice", "cores", OLD, MODE)
WARM_MODES = ("exact", "slice", "cores", OLD, MODE)
COMPARE_MODES = ("cores", OLD, MODE)
STABILITY = ("M2", "M5", "M6", "M7", "M10", "M3", "M9")


def compare_cold(groups, programs):
    rows = []
    for reference in (OLD, "cores"):
        differences = {}
        for program in programs:
            recent = groups.get((program, "cold", MODE), {}).copy()
            baseline = groups.get((program, "cold", reference), {})
            if recent and baseline:
                add_deltas(recent, baseline, reference)
                for key in ("extra_calls", "extra_ms"):
                    recent[f"{key}_delta"] = recent[key] - baseline[key]
            differences[program] = recent
        if len(programs) > 1:
            differences["Среднее по программам"] = reduce_columns(differences.values(), statistics.mean)
        for program, cell in differences.items():
            rows.append([
                program, reference, timing(cell, "wall", reference), timing(cell, "smt", reference),
                fmt(cell.get("extra_calls_delta"), signed=True), fmt(cell.get("extra_ms_delta"), signed=True),
            ])
    return table(["Программа", "Режим сравнения", "Δ Wall v2", "Δ SMT v2",
                  "Δ дополнительных вызовов", "Δ времени дополнительных вызовов, мс"], rows)


def warm_wall(cell):
    return " / ".join(timing(cell, "wall", reference) for reference in ("none", "exact"))


def compare_warm(groups, programs, mutations):
    scopes = [(m, (m,)) for m in mutations] + [("Среднее M1–M11", mutations)]
    sections = (
        ("Переиспользование доказанных частей", "Всего (exact / gen / core) от числа доказанных частей.", reuse),
        ("Вызовы решателя", "Δ основных / Δ всех вызовов к none. Все вызовы включают обобщение, "
         "извлечение ядра и его перепроверку.", change_calls),
        ("Полное время", "Δ к none / Δ к exact в секундах и процентах.", warm_wall),
        ("Доказанные части", "Δ числа / Δ доли доказанных частей к none.", change_proved),
    )
    lines = []
    for title, legend, formatter in sections:
        rows = [[label, *(formatter(mean_cell(groups, programs, versions, mode)) for mode in WARM_MODES)]
                for label, versions in scopes]
        lines.extend([f"### {title}", "", legend, "", *table(["Правка", *WARM_MODES], rows)])
    return lines


def exact_gen(cell):
    exact, gen = cell.get("exact"), cell.get("gen")
    return exact + gen if exact is not None and gen is not None else None


def stability_table(groups, programs):
    rows = []
    for mutation in STABILITY:
        for mode in COMPARE_MODES:
            cells = [groups.get((program, mutation, mode), {}) for program in programs]
            rows.append([
                mutation, mode, interval(cells, "reuse", suffix="%"),
                interval([{"exact_gen": exact_gen(cell)} for cell in cells], "exact_gen", suffix="%"),
                interval(cells, "gen", suffix="%"), interval(cells, "core", suffix="%"),
                interval(cells, "wall_none_pct", signed=True, suffix="%"),
            ])
    return table(["Правка", "Режим", "Переиспользование", "Exact + Gen", "Gen", "Core", "Δ Wall к none"], rows)


def focus_table(groups, program):
    rows = []
    for mutation in STABILITY:
        cells = [groups.get((program, mutation, mode), {}) for mode in COMPARE_MODES]
        rows.append([mutation, *[
            " / ".join((fmt(exact_gen(cell), suffix="%"), fmt(cell.get("gen"), suffix="%"),
                        fmt(cell.get("core"), suffix="%"), fmt(cell.get("wall"), suffix=" с")))
            for cell in cells
        ]])
    return table(["Правка", *COMPARE_MODES], rows)


def program_summary(groups, program, mutations):
    rows = []
    for mode in WARM_MODES:
        cell = mean_cell(groups, (program,), mutations, mode)
        rows.append([mode, reuse(cell), change_calls(cell), warm_wall(cell), change_proved(cell)])
    return table(["Режим", "Всего (exact / gen / core)", "Δ основных / всех вызовов к none",
                  "Δ Wall к none / к exact", "Δ доказанных к none"], rows)


def render(groups, plan, baseline, v2, local, effective, program=None):
    programs = (program,) if program else PROGRAMS
    title = f" · {program}" if program else ""
    lines = [
        f"# Сравнение slice-cores-v2{title}",
        "",
        "Лимит SMT-запроса — 500 мс, четыре потока, два повтора.",
        "",
        "## Полнота и целостность",
        "",
        f"Базовая серия — {baseline['completed']} из {baseline['expected']}. Ниже приведены проверки серии v2.",
        "",
    ]
    if program:
        errors = sum(row["errors"] for row in v2["rows"])
        lines.extend([f"Запуски v2 — {v2['completed']} из {v2['expected']}. Ошибок SMT — {errors}. "
                      f"Нарушений баланса — {len(v2['closure'])}.", ""])
    else:
        lines.extend(audit_lines(v2))
    lines.extend([
        *table(["Программа", "Строк в программном CSV v2", "Сверка с общим CSV"], [
            (name, local[name][0], "совпадает" if local[name][1] else "расходится") for name in programs
        ]),
        "Расчёт использует повторы, для которых доступны корректные результаты всех шести режимов "
        "для той же программы и версии. Число таких повторов на комбинацию — "
        + ", ".join(map(str, sorted({n for (name, _), n in effective.items() if name in programs}))) + ".",
        "",
        "Сначала вычисляется медиана по повторам для каждой программы, правки и режима. "
        "Доли вычисляются внутри запуска. Дельты сравнивают медианы соответствующих режимов, "
        "а итоговые строки усредняют программы и правки с равным весом. "
        "Средние в секундах и процентах считаются отдельно. Прочерк означает пропуск или нулевой знаменатель.",
        "",
        "## RQ3. Холодный запуск",
        "",
        *cold_table(groups, programs, COLD_MODES, program is None),
        "### Стоимость холодного запуска v2",
        "",
        *compare_cold(groups, programs),
        "## RQ2. Запуск после правки",
        "",
    ])
    if program:
        lines.extend(["Среднее по M1–M11.", "", *program_summary(groups, program, plan["mutations"])])
    else:
        lines.extend(compare_warm(groups, programs, plan["mutations"]))
        lines.extend(["## Стабильность между программами", "",
                      "Минимум и максимум по четырём программам. Доли приведены от доказанных частей.", "",
                      *stability_table(groups, programs)])
    focus = program or "Microgrid"
    lines.extend([
        f"## Ключевые правки · {focus}",
        "",
        "В ячейке последовательно указаны Exact + Gen, Gen, Core и полное время. "
        "Все доли приведены от доказанных частей.",
        "",
        *focus_table(groups, focus),
    ])
    return "\n".join(lines)


def scope(result, rows, expected, plan, program):
    return result if program is None else audit(
        [row for row in rows if row["program"] == program],
        {key: pair for key, pair in expected.items() if pair[0] == program}, plan,
    )


def main():
    plan = json.loads((ROOT / "plan.json").read_text(encoding="utf-8"))
    if (any(plan.get(key) != value for key, value in SETTINGS.items())
            or set(plan["programs"]) != set(PROGRAMS) or plan["modes"] != ["none", *WARM_MODES[:-1]]
            or plan["mutations"] != MUTATIONS):
        raise ValueError("The baseline plan does not match the balanced experiment")
    # The old validation rules already describe the solver flags of v2.
    MODES[MODE] = MODES[OLD]
    old_expected = {run_id: (program, mutation, mode, repeat)
                    for run_id, program, mutation, mode, repeat in scheduled_runs(plan, None)}
    v2_expected = {run_id: (program, mutation, MODE, repeat)
                   for run_id, program, mutation, repeat in schedule(False)}
    old_rows = read_runs(ROOT / "runs.csv")
    v2_rows = read_runs(ROOT / CSV_NAME)
    baseline = audit(old_rows, old_expected, plan)
    v2 = audit(v2_rows, v2_expected, plan)
    combined = {**plan, "modes": [*plan["modes"], MODE]}
    groups, effective = summarize(combined, baseline["good"] | v2["good"])
    local = {}
    for program in PROGRAMS:
        try:
            rows = read_runs(ROOT / program / "stats" / CSV_NAME)
            local[program] = len(rows), rows == [row for row in v2_rows if row["program"] == program]
        except (OSError, ValueError) as error:
            local[program] = 0, False
            print(error, file=sys.stderr)
    for program in (None, *PROGRAMS):
        path = ROOT if program is None else ROOT / program / "stats"
        report = render(groups, plan, scope(baseline, old_rows, old_expected, plan, program),
                        scope(v2, v2_rows, v2_expected, plan, program), local, effective, program)
        (path / SUMMARY).write_text(report, encoding="utf-8", newline="\n")

    print(f"База — {baseline['completed']}/{baseline['expected']}, v2 — {v2['completed']}/{v2['expected']}. "
          f"Ошибок SMT v2 — {sum(row['errors'] for row in v2_rows)}, нарушений баланса — {len(v2['closure'])}.")
    print("Сверка программных CSV — " + ", ".join(f"{name} {n} " + ("OK" if ok else "FAIL")
                                                  for name, (n, ok) in local.items()))
    cold = mean_cell(groups, PROGRAMS, ("cold",), MODE)
    warm = mean_cell(groups, PROGRAMS, plan["mutations"], MODE)
    print("RQ3, v2 · холодный Wall — " + fmt(cold.get("wall"), suffix=" с") + ", Δ к none "
          + timing(cold, "wall", "none"))
    print("RQ2, v2 · Δ Wall к none / exact — " + warm_wall(warm) + ", переиспользование " + reuse(warm))
    for mutation, label, metric in (("M2", "Exact + Gen", exact_gen), ("M6", "Core", lambda cell: cell.get("core"))):
        values = [f"{mode} {fmt(metric(groups.get(('Microgrid', mutation, mode), {})), suffix='%')}"
                  for mode in COMPARE_MODES]
        print(f"Microgrid {mutation} · {label} — " + ", ".join(values))
    return int(len(baseline["good"]) != len(old_expected) or len(v2["good"]) != len(v2_expected)
               or not all(ok for _, ok in local.values()))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        sys.exit(main())
    except (KeyError, OSError, ValueError) as error:
        sys.exit(str(error))
