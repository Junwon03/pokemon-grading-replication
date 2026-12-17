"""Independent assertions on released E artifacts, using only the standard library."""
import csv
from collections import Counter
from datetime import datetime as dt, timedelta
from hashlib import file_digest
import json
from math import isclose
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
URL_SHA = 'a272a639bf1e8d4e1cc9cdbd0d7a8d7842867e086b129d0532c17a1a30489279'


def load(name):
    with (ROOT / name).open(newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def sha(p):
    with p.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def key(r):
    return r['Sample_ID'], r['PSA_Spec_ID'], r['date']


def close(a, b, eps=1e-8):
    assert isclose(float(a), float(b), abs_tol=eps, rel_tol=1e-10), (a, b)


def check_levels():
    strict = load('E1_E2_Strict_Card_Month.csv')
    sensitivity = load('E1_E2_Sensitivity_Card_Month.csv')
    sr = {key(r): r for r in sensitivity}
    assert len(strict) == 1982 == len(set(map(key, strict)))
    counts = Counter()
    thresholds = []
    for row in strict:
        other = sr[key(row)]
        for col in ['official_fee_usd', 'p9', 'p10', 'D', 'L', 'U', 'state']:
            assert row[col] == other[col]
        cost = float(row['raw_price']) + float(row['official_fee_usd'])
        p9, p10 = float(row['p9']), float(row['p10'])
        x9, x10 = float(row['price9']), float(row['price10'])
        assert 0 <= p9 + p10 <= 1 + 1e-10
        assert dt.fromisoformat(row['pop_date']) <= dt.fromisoformat(row['date'])
        counts['psa9_below'] += x9 < cost
        counts['psa10_below'] += x10 < cost
        if x10 < x9:
            counts['reversals'] += 1
            assert not row['L'] and not row['U']
            continue
        expected_lo = p10*x10 + p9*x9 - cost
        expected_hi = p10*x10 + (1-p10)*x9 - cost
        close(row['L'], expected_lo)
        close(row['U'], expected_hi)
        close(row['width'], expected_hi-expected_lo)
        assert expected_lo <= expected_hi + 1e-8
        category = 'shortfall' if expected_hi < -1e-8 else 'covers' if expected_lo >= -1e-8 else 'indeterminate'
        assert row['state'] == category
        counts[category] += 1
        if row['q_star']:
            q = (cost-x9)/(x10-x9)
            thresholds.append(q)
            close(row['q_star'], q)
            close(row['D'], q-p10)
            close(float(row['D'])*(x10-x9), -expected_hi)
    assert len(thresholds) == 1551
    close(median(thresholds), .2292886818441415)
    assert counts == Counter(psa9_below=1631, psa10_below=102, reversals=52,
                             shortfall=179, indeterminate=69, covers=1682)
    print('Strict & Sensitivity: input cutoffs, formulas, coverage, and state counts independently verified.')


def check_events():
    fee_rows = load('E3_Fee_Events.csv')
    groups = Counter(r['status'] for r in fee_rows)
    assert len(fee_rows) == 22 and groups == {'supported': 3, 'terms_not_jointly_verified': 19}
    e = load('E3_Event_Card_Results.csv')
    assert len({(r['change_id'], key(r)) for r in e}) == len(e)
    for summary in fee_rows:
        if summary['status'] != 'supported':
            continue
        selected = [r for r in e if r['change_id'] == summary['change_id'] and r['e2_valid'] == 'True']
        assert len(selected) == int(summary['comparison_cards']) == 142
        for row in selected:
            pre, post = float(row['old_fee']), float(row['new_fee'])
            close(row['delta_q_pp'], 100*(post-pre)/float(row['spread']))
            assert dt.fromisoformat(row['date']) < dt.fromisoformat(summary['event_date'])
        for k, m in [('covers','indeterminate'), ('indeterminate','shortfall'), ('covers','shortfall')]:
            count = sum(r['state_before']==k and r['state_after']==m for r in selected)
            assert count == int(summary[f'{k}_to_{m}_n'])
    print('E3: event/variant uniqueness, pre-event anchors, fee-only changes, and transitions verified.')


def check_recent():
    e = load('E4_Recent_Card_Month.csv')
    baseline = [r for r in e if r['analysis']=='PokeDATA_Strict_90d_min30']
    assert len(baseline) == 1982
    flags = Counter(r['pop_status'] for r in baseline)
    assert flags == {'valid': 1429, 'below_min_increment': 392, 'negative_grade_update': 157,
                     'before_fully_initialized': 4}
    for r in baseline:
        if r['pop_status'] == 'valid':
            t = dt.fromisoformat(r['date'])
            assert dt.fromisoformat(r['pop_date']) <= t
            assert dt.fromisoformat(r['pop_start_date']) <= t-timedelta(days=90)
            assert int(float(r['negative_update_dates'])) == 0
            assert float(r['total']) >= 30
            close(r['p10'], float(r['signed_delta_pop10'])/float(r['signed_delta_total']))
        else:
            assert not r['p10']
    a = load('E4_External_Feasibility.csv')
    assert all(not int(r['common_e2_rows']) for r in a if r['mode']=='Strict' or int(r['days']))
    assert {int(r['universe']): int(r['common_e2_rows']) for r in a if r['mode']=='Sensitivity' and r['days']=='0'} == {173: 115, 182: 118}
    print('E4: observed timing, no decrease replacement, exclusion counts and same-source support verified.')


def check_exhibits():
    e = load('E1_D_Experience_CDF.csv')
    for col in ('ecdf_equal_card_month','ecdf_equal_card'):
        series = [float(r[col]) for r in e]
        assert series == sorted(series) and series[0] > 0
        close(series[-1], 1.0)
    table = load('manuscript_candidates/Table_E1_Conditional_Fee_Coverage.csv')
    assert table[0]['Card-months'] == '1930' and table[0]['Lower bound at least zero (%)'] == '87.15'
    assert table[-1]['Card-months'] == '1399' and table[-1]['Lower bound at least zero (%)'] == '81.34'
    assert len(load('manuscript_candidates/Table_E2_Fee_Only_Scenarios.csv')) == 3
    print('English tables and ECDF verified against the final aggregate results.')


if __name__ == '__main__':
    expected = (ROOT/'E_Protocol_Freeze.sha256').read_text().split()[0]
    assert sha(ROOT/'E_Analysis_Protocol_Frozen.md') == expected
    f = json.loads((ROOT/'Validation_Facts.json').read_text())
    assert f['protocol_sha256'] == expected and f['decision']['decision'] == 'LIMITED GO'
    inputs = load('Input_SHA256.csv')
    assert len(inputs) == 219
    for r in inputs:
        assert sha(Path(r['path'])) == r['sha256']
        if r['source'] == 'public_zip':
            assert r['sha256'] == URL_SHA
    print('Frozen protocol and 219 archival input hashes verified.')
    check_levels()
    check_events()
    check_recent()
    check_exhibits()
