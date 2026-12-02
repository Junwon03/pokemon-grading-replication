"""Verify a public release folder or Git checkout without restricted inputs."""

import ast
from collections import Counter
import csv
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
from statistics import median
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = 'validation/public_manifest.csv'
CHECKSUMS = 'validation/SHA256SUMS'
S26 = 'results/heterogeneity/c_final/manuscript_table.csv'
LOCAL_ROOT_DIRECTORIES = {'.git', '.pytest_cache', '.venv', 'venv', 'local_output', 'configured-code'}
MAX_FILE_BYTES = 20_000_000


def sha(path):
    with path.open('rb') as file:
        return file_digest(file, 'sha256').hexdigest()


def read(rel):
    with (ROOT / rel).open(encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))


def release_files():
    """Skip only known execution artifacts, while checking other hidden files."""
    for folder, directories, filenames in os.walk(ROOT):
        parent = Path(folder)
        root_level = parent == ROOT
        excluded = LOCAL_ROOT_DIRECTORIES if root_level else set()
        directories[:] = sorted(d for d in directories if d not in excluded and d != '__pycache__')
        for directory in directories:
            assert not (parent / directory).is_symlink(), f'Symlinked release directory: {directory}'
        for name in filenames:
            if root_level and name == '.git':  # Linked Git worktree file
                continue
            yield (parent / name).relative_to(ROOT).as_posix()


def check_inventory():
    records = read(MANIFEST)
    manifest_paths = {r['path'] for r in records}
    assert len(records) == len(manifest_paths), 'Duplicate manifest entry'
    expected = manifest_paths | {MANIFEST, CHECKSUMS}
    assert len(expected) == len(records) + 2, 'Manifest must omit the two control files'
    public = set(release_files())
    missing, unexpected = sorted(expected - public), sorted(public - expected)
    assert not (missing or unexpected), f'Missing files: {missing}; unexpected files: {unexpected}'

    actual_hashes = {}
    for row in records:
        path = ROOT / row['path']
        assert path.is_file() and not path.is_symlink(), row['path']
        size = int(row['bytes'])
        assert path.stat().st_size == size <= MAX_FILE_BYTES, row['path']
        actual_hashes[row['path']] = sha(path)
        assert actual_hashes[row['path']] == row['sha256'], f"SHA-256 mismatch: {row['path']}"

    assert all(not (ROOT / control).is_symlink() for control in (MANIFEST, CHECKSUMS))
    actual_hashes[MANIFEST] = sha(ROOT / MANIFEST)
    digest_lines = (ROOT / CHECKSUMS).read_text(encoding='utf-8').splitlines()
    digests = {path: digest for digest, path in (line.split('  ', 1) for line in digest_lines)}
    assert len(digest_lines) == len(digests) and actual_hashes == digests, 'Invalid SHA256SUMS'
    return public


def check_structure(public):
    python_files = links = 0
    for name in sorted(public):
        path = ROOT / name
        if path.suffix == '.py':
            ast.parse(path.read_bytes(), filename=name)
            python_files += 1
        if path.suffix == '.md':
            for target in re.findall(r'\]\(([^)\n]+)\)', path.read_text(encoding='utf-8-sig')):
                parsed = urlsplit(target.strip('<>'))
                if parsed.scheme or parsed.netloc or not parsed.path:
                    continue
                local = (path.parent / unquote(parsed.path)).resolve()
                assert local.is_relative_to(ROOT) and local.exists(), f'Broken link: {name} → {target}'
                links += 1
    print(f'Checked {len(public)} release files, {python_files} Python files and {links} local links.')


def near(value, target):
    return abs(float(value) - target) < .005


def check_results():
    cards = read('data_public/sample/card_manifest_public_identifiers.csv')
    assert len(cards) == len({r['Sample_ID'] for r in cards}) == 200
    assert Counter(r['Language'] for r in cards) == {'EN': 100, 'JP': 100}
    assert Counter(r['Category'] for r in cards) == {'General': 170, 'Promo': 30}
    pair_ids = Counter(r['Pair_ID'] for r in cards if r['Category'] == 'General')
    assert len(pair_ids) == 85 and set(pair_ids.values()) == {2}

    assert len(read('data_public/historical_psa_fees/psa_official_fee_evidence.csv')) == 482
    assert len(read('data_public/historical_psa_fees/psa_historical_fees.csv')) == 567
    primary = read('results/primary/primary_regression_results.csv')
    assert len(primary) == 144
    adjusted = [r for r in primary if r['p_holm'] and float(r['p_holm']) < .05]
    assert len(adjusted) == 1
    focal = adjusted[0]
    assert (focal['grade'], focal['outcome'], focal['term'], focal['horizon_months']) == ('9', 'return', 'CCR', '3')
    assert float(focal['coefficient']) > 0

    breakeven = read('data_public/derived_data/breakeven_card_month.csv')
    assert len(breakeven) == 1982 and len({r['Sample_ID'] for r in breakeven}) == 170
    counts = [sum(float(r[f'under_fee_{grade}']) == 1 for r in breakeven) for grade in (9, 10)]
    assert counts == [1631, 102]
    assert all(near(100 * count / len(breakeven), pct) for count, pct in zip(counts, (82.29, 5.15)))
    assert near(100 * (counts[0] - counts[1]) / len(breakeven), 77.14)
    qstar = [float(r['break_even_min_psa10_probability']) for r in breakeven
             if r['break_even_min_psa10_probability']]
    assert len(qstar) == 1551 and near(100 * median(qstar), 22.93)

    events = read('data_public/derived_data/event_stability.csv')
    assert len(events) == 276 and Counter(r['grade'] for r in events) == {'9': 86, '10': 190}
    for grade, value in [('9', 10.36), ('10', 4.33)]:
        assert near(median(float(r['drawdown']) for r in events if r['grade'] == grade), value)
    assert sum(float(r['drawdown']) > 15 and float(r['return28']) >= 5 for r in events) == 21
    assert sum(float(r['drawdown']) <= 5 for r in events) == 130
    support = read('results/approach_events/measurement/stable_event_quality.csv')
    assert sum(int(r['events']) for r in support if r['post_data_quality_class'].startswith('C1_')) == 106

    pairs = read('results/heterogeneity/c_final/pair_month_derived.csv')
    assert len(pairs) == 819 and len({r['Pair_ID'] for r in pairs}) == 68
    assert len({r['month'] for r in pairs}) == 13
    contrast = read(S26)[-1]
    fields = ('obs_gap', 'obs_gap_lo', 'obs_gap_hi', 'equal_gap', 'equal_gap_lo', 'equal_gap_hi')
    assert all(near(contrast[k], v) for k, v in zip(fields, (5.01, -3.81, 12.08, 2.94, -5.77, 10.27)))
    monthly = [float(r['estimate']) for r in read('results/heterogeneity/c_final/leave_one_month_out.csv')
               if r['group'] == 'Paired' and r['metric'] == 'diff_gap' and r['weight'] == 'observation']
    assert len(monthly) == 13 and near(min(monthly), 3.97) and near(max(monthly), 5.70)
    seal = json.loads((ROOT / 'validation/c_freeze.json').read_text())
    assert sha(ROOT / 'protocols/heterogeneity/c_final/C_Analysis_Protocol_Frozen.md') == seal['protocol_sha256']
    assert sha(ROOT / 'code/heterogeneity/c_final/analyze.py') == seal['analysis_code_sha256']


def check_shards():
    shards = read('documentation/csv_shards.csv')
    assert len({r['public_shard'] for r in shards}) == len(shards) == 17
    headers = {}
    totals = Counter()
    for row in shards:
        path = ROOT / row['public_shard']
        group = row['logical_path']
        assert sha(path) == row['sha256'] and path.stat().st_size == int(row['bytes']) <= MAX_FILE_BYTES
        with path.open(encoding='utf-8-sig', newline='') as file:
            records = csv.reader(file)
            header = next(records)
            assert headers.setdefault(group, header) == header
            n_rows = 0
            for record in records:
                assert len(record) == len(header), row['public_shard']
                n_rows += 1
        assert n_rows == int(row['rows'])
        totals[group] += n_rows
    assert totals == {
        'data_public/derived_data/cost_coverage.csv': 705198,
        'results/robustness/cost/model_card_participation.csv': 1753033,
        'results/robustness/cost/regression_all_coefficients.csv': 89944,
    }


def main():
    if not __debug__:
        raise SystemExit('Run the release validator without Python optimization.')
    check_structure(check_inventory())
    check_results()
    check_shards()
    print('PASS: release integrity, saved paper values, C seal and CSV shards.')


if __name__ == '__main__':
    main()
