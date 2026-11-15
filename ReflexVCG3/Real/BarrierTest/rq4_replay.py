#!/usr/bin/env python3
"""Reproduce RQ4: import manual proofs, mutate Reflex program, replay and check.

Requires Java 17+, ReflexVCG.jar, Isabelle, and the original program/proofs.
The output directory is intentionally short to avoid Windows path length issues.
"""

import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def proof_names(path: Path) -> set[str]:
    """Read condition keys in the legacy <condition><TAB><proof> file."""
    result = set()
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if not line.strip() or line.lstrip().startswith(('#', '@')):
            continue
        if '\t' in line:
            result.add(line.split('\t', 1)[0].strip())
    return result


def status(path: Path) -> tuple[dict[tuple[str, str], str], dict[str, str]]:
    """Parse actual VerificationStatus.txt format from Statuses.write."""
    if not path.is_file():
        raise RuntimeError(f'Missing {path}; --check may not have run')
    parts = {}
    fingerprints = {}
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        fields = line.split()
        if len(fields) < 4 or fields[1] not in ('proved', 'open') or not fields[2].startswith('fp='):
            continue
        name = fields[0]
        fingerprints[name] = fields[2][3:]
        for field in fields[3:]:
            if '=' not in field:
                continue
            label, value = field.split('=', 1)
            if label not in ('fp', 'file') and value in ('solver', 'isabelle', 'failed', 'unchecked', 'open'):
                parts[(name, label)] = value
    return parts, fingerprints


def imported_name(generated_name: str, keys: set[str]) -> bool:
    return any(generated_name == key or generated_name.endswith('_' + key) for key in keys)


def run_java(cmd: list[str], log_path: Path, cwd: Path, env: dict[str, str]) -> tuple[int, float]:
    print('\n> ' + subprocess.list2cmdline(cmd), flush=True)
    start = time.monotonic()
    with log_path.open('w', encoding='utf-8') as log:
        log.write('COMMAND: ' + subprocess.list2cmdline(cmd) + '\n\n')
        log.flush()
        try:
            proc = subprocess.Popen(cmd, cwd=str(cwd), env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        except OSError as exc:
            raise RuntimeError(f'Cannot start generator: {exc}') from exc
        assert proc.stdout is not None
        for line in proc.stdout:
            sys.stdout.write(line)
            log.write(line)
        exit_code = proc.wait()
    elapsed = time.monotonic() - start
    print(f'Exit code: {exit_code}; elapsed: {elapsed:.1f} sec', flush=True)
    if exit_code not in (0, 3):
        raise RuntimeError(f'Generator failed (exit {exit_code}); see {log_path}')
    return exit_code, elapsed


def archive_reports(output: Path, logs: Path, tag: str) -> None:
    for name in ('VerificationStatus.txt', 'VerificationReport.txt',
                 'IncrementalReport.txt', 'SmtReport.txt'):
        source = output / name
        if source.is_file():
            shutil.copy2(source, logs / f'{tag}.{name}')
    work = output / 'isabelle-work'
    for purpose in ('check', 'check-parts', 'replay'):
        build_log = work / purpose / 'build.out'
        if build_log.is_file():
            shutil.copy2(build_log, logs / f'{tag}.{purpose}.build.out')


def make_mutant(original: Path, modified: Path, args: argparse.Namespace) -> None:
    if args.modified is not None:
        shutil.copy2(args.modified, modified)
        return
    source = original.read_text(encoding='utf-8-sig')
    marker = args.insert_after
    if source.count(marker) != 1:
        raise RuntimeError(f'--insert-after must occur exactly once, found {source.count(marker)} times')
    left, right = source.split(marker, 1)
    mutated = left + marker + '\n' + args.declaration.rstrip() + '\n' + right
    if mutated == source:
        raise RuntimeError('Mutation did not modify the program')
    modified.write_text(mutated, encoding='utf-8')


def main() -> int:
    p = argparse.ArgumentParser(description='Reproduce the manual proof import/replay experiment (RQ4).')
    p.add_argument('--jar', type=Path, required=True, help='ReflexVCG.jar')
    p.add_argument('--original', type=Path, required=True, help='Original palletizer .rcs')
    p.add_argument('--proofs', type=Path, required=True, help='Legacy proofs file, <condition> TAB <proof>')
    mutation = p.add_mutually_exclusive_group(required=True)
    mutation.add_argument('--modified', type=Path, help='Edited .rcs with one UNUSED constant added')
    mutation.add_argument('--insert-after', help='Unique literal marker in original source')
    p.add_argument('--declaration', help='Exact Reflex declaration to insert after the marker')
    p.add_argument('--work', type=Path, default=Path(r'C:\r\q4') if os.name == 'nt' else Path('/tmp/rq4'),
                   help='EMPTY, short work directory (default: C:\\r\\q4 on Windows)')
    p.add_argument('--isabelle-home', type=Path, help='Optional Isabelle installation directory')
    p.add_argument('--java', default='java', help='Java executable')
    p.add_argument('--check-seconds', type=int, default=300)
    p.add_argument('--replay-seconds', type=int, default=300)
    p.add_argument('--expected-proofs', type=int, default=36)
    p.add_argument('--expected-parts', type=int, default=68)
    args = p.parse_args()

    if args.modified is None and not args.declaration:
        p.error('--declaration is required with --insert-after')
    if args.check_seconds < 1 or args.replay_seconds < 1:
        p.error('Timeouts must be positive')
    paths = [args.jar, args.original, args.proofs]
    if args.modified is not None:
        paths.append(args.modified)
    for path in paths:
        if not path.is_file():
            p.error(f'Input file does not exist: {path}')
    paths = [path.resolve() for path in paths]
    args.jar, args.original, args.proofs = paths[:3]
    if args.modified is not None:
        args.modified = paths[3]

    work = args.work.absolute()
    if work.is_dir() and any(work.iterdir()):
        p.error(f'Work directory is not empty: {work}. Choose a new --work directory.')
    if work.exists() and not work.is_dir():
        p.error(f'--work is a file: {work}')
    work.mkdir(parents=True, exist_ok=True)
    logs = work / 'l'
    logs.mkdir()
    output = work / 'o'
    output.mkdir()
    staged = work / args.original.name
    original_copy = logs / ('original-' + args.original.name)
    modified_copy = logs / ('modified-' + args.original.name)
    shutil.copy2(args.original, original_copy)
    make_mutant(args.original, modified_copy, args)
    if original_copy.read_bytes() == modified_copy.read_bytes():
        raise RuntimeError('Original and modified sources are identical')

    keys = proof_names(args.proofs)
    if not keys:
        raise RuntimeError('No conditions found in proofs file: expected tab-separated records')
    env = os.environ.copy()
    if args.isabelle_home:
        home = args.isabelle_home.resolve()
        if not home.is_dir():
            raise RuntimeError(f'Isabelle installation not found: {home}')
        env['ISABELLE_HOME'] = str(home)

    manifest = {'java': args.java, 'jar_sha256': sha256(args.jar),
                'original_sha256': sha256(original_copy), 'mutant_sha256': sha256(modified_copy),
                'proofs_sha256': sha256(args.proofs), 'import_keys': sorted(keys),
                'work': str(work), 'check_seconds': args.check_seconds,
                'replay_seconds': args.replay_seconds}
    (logs / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')

    # Same staged file and SAME output directory are essential for carrying proofs forward.
    shutil.copy2(original_copy, staged)
    base_cmd = [args.java, '-jar', str(args.jar), '-s', str(staged), '-o', str(output)]
    initial_cmd = base_cmd + ['--import-proofs', str(args.proofs), '--check', str(args.check_seconds)]
    first_code, first_time = run_java(initial_cmd, logs / '01-import-check.log', work, env)
    archive_reports(output, logs, '01')
    before, before_fp = status(output / 'VerificationStatus.txt')
    imported = {(name, part) for (name, part), s in before.items()
                if s == 'isabelle' and imported_name(name, keys)}
    imported_conditions = {name for name, _ in imported}
    print(f'Original: {len(keys)} keys in proofs file; {len(imported_conditions)} conditions '
          f'with {len(imported)} Isabelle-accepted parts')
    if not imported:
        raise RuntimeError('No Isabelle-accepted imported parts. Check Isabelle discovery, '
                           'generator settings and the proofs file. See 01-import-check.log')

    # DO NOT generate the mutated source once without --replay: stale quotations may be lost.
    shutil.copy2(modified_copy, staged)
    replay_cmd = base_cmd + ['--replay', str(args.replay_seconds), '--check', str(args.check_seconds)]
    second_code, second_time = run_java(replay_cmd, logs / '02-replay-check.log', work, env)
    archive_reports(output, logs, '02')
    after, after_fp = status(output / 'VerificationStatus.txt')
    reaccepted = {(name, part) for (name, part) in imported if after.get((name, part)) == 'isabelle'}
    changed = {name for name in imported_conditions if before_fp.get(name) != after_fp.get(name)}
    remaining = imported - reaccepted
    statuses = collections.Counter(after.values())
    result = {
        'import_keys_in_proofs_file': len(keys),
        'imported_conditions_accepted_before': len(imported_conditions),
        'imported_parts_accepted_before': len(imported),
        'conditions_with_changed_fingerprint': len(changed),
        'imported_parts_accepted_after_mutation': len(reaccepted),
        'imported_parts_not_accepted_after_mutation': len(remaining),
        'parts_by_status_after_mutation': dict(statuses),
        'original_exit': first_code, 'mutant_exit': second_code,
        'original_elapsed_seconds': round(first_time, 2),
        'mutant_elapsed_seconds': round(second_time, 2),
        'not_reaccepted': [f'{name}:{part}' for name, part in sorted(remaining)],
    }
    (logs / 'summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    summary = [
        'RQ4: replay of manually imported Isabelle proofs',
        f'Input proof keys:                       {len(keys)} (article: {args.expected_proofs})',
        f'Conditions with accepted import:        {len(imported_conditions)} (article: {args.expected_proofs})',
        f'Initially accepted parts:              {len(imported)} (article: {args.expected_parts})',
        f'Changed fingerprints among these:      {len(changed)}',
        f'Same parts accepted after mutation:    {len(reaccepted)}',
        f'Previously accepted but not accepted:  {len(remaining)}',
        '',
        'IMPORTANT: The last count measures acceptance after --replay and --check.',
        'It does not prove that every accepted part was restored by the replay ladder:',
        'some proofs might have been kept directly. Inspect replay logs if relevant.',
        f'Reports and logs: {logs}',
    ]
    if len(keys) != args.expected_proofs or len(imported) != args.expected_parts:
        summary += ['', 'WARNING: original experiment counts do not match the article.']
    if len(changed) != len(imported_conditions):
        summary += ['', 'WARNING: not all initially accepted conditions changed fingerprint.']
    (logs / 'summary.txt').write_text('\n'.join(summary) + '\n', encoding='utf-8')
    print('\n' + '\n'.join(summary))
    return 0 if (len(keys) == args.expected_proofs
                 and len(imported) == args.expected_parts
                 and len(changed) == len(imported_conditions)) else 4


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (RuntimeError, OSError, UnicodeError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(1)
