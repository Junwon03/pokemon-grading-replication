"""Reproduce and describe the frozen Strict Value Bulk cohort."""
import argparse
import csv
from datetime import datetime, timezone
from hashlib import file_digest
import json
from pathlib import Path
import platform
import runpy

import numpy as np
import pandas as pd


DRAWS = 2000
SEED = 20261201
MIN_UNITS = 20
MIN_ROWS = 100
GRADE_METRICS = ['short_9', 'short_10', 'gap', 'short9_cover10']
RAW_BANDS = ['<25', '25–<100', '100–<250', '250+']
PAIR_KEYS = ['Pair_ID', 'month', 'official_fee_usd']
PAIR_SOURCE = GRADE_METRICS + [
    'Sample_ID', 'PSA_Spec_ID', 'date', 'fee_source_record_id', 'raw_price', 'qstar', 'reversal',
]
ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def write_csv(frame, file):
    frame.to_csv(file, index=False, encoding='utf-8-sig', float_format='%.12g')


def supported(units, rows):
    return units >= MIN_UNITS and rows >= MIN_ROWS


def identify_frozen_files(workspace, desktop):
    research = desktop / 'pokedata_research'
    cost = research / 'Pokemon_Cost_Floor_Analysis_2026-11-14'
    approach = workspace / 'outputs/Pokemon_Cost_Approach_2026-11-19'
    breakeven = workspace / 'outputs/Pokemon_PSA10_Breakeven_2026-11-19'
    ms = desktop / 'Pokemon_Manuscript_v5'
    prior = ms / 'Final_Extension_Feasibility'
    return {
        'parent_plan': prior / 'Candidate_Analysis_Protocol.md',
        'prior_support': prior / 'Feasibility_Diagnostics/C_Subgroup_Support.csv',
        'prior_pair_support': prior / 'Feasibility_Diagnostics/C_Paired_Support_by_Month.csv',
        'prior_code': breakeven / 'calculate_breakeven.py',
        'prior_common_rows': breakeven / 'BreakEven_Card_Month.csv',
        'prior_validation': breakeven / 'BreakEven_Validation.json',
        'coverage': cost / 'Price_Cost_Coverage.csv',
        'fee_panel': cost / 'PSA_Service_Cost_Panel.csv',
        'overlap': research / 'Pokemon_Paper_Preparation_2026-11-15/tables/same_card_month_grade_overlap.csv',
        'manifest': research / 'Pokemon_Sample_Master_200_Revised_2026-11-14.csv',
        'years': workspace / 'outputs/Pokemon_Heterogeneity_Analysis/Metadata_Support.csv',
        'manuscript': ms / 'Pokemon_CIJ_Manuscript_KO_v7.docx',
        'si': ms / 'Pokemon_CIJ_Supporting_Information_KO_v1.1.docx',
        'cost_protocol': cost / 'Analysis_Protocol.md',
        'cost_coefficients': cost / 'tables/regression_focal_coefficients.csv',
        'approach_status': approach / 'Approach_Result_Status.csv',
        'price_archive': research / 'PokeDATA_200_History_2026-11-13/02_combined/price_history.csv',
    }


def reproduce(files):
    legacy = runpy.run_path(str(files['prior_code']), run_name='frozen_breakeven_functions')
    extract = legacy['source_sample']
    extract.__globals__.update(COVERAGE=files['coverage'], FEE_PANEL=files['fee_panel'], OVERLAP=files['overlap'])
    frame = legacy['classify'](extract())
    saved = pd.read_csv(files['prior_common_rows'], dtype={'PSA_Spec_ID': str})
    assert sorted(frame.columns) == sorted(saved.drop(columns='year').columns)
    pd.testing.assert_frame_equal(
        frame.sort_index(axis=1),
        saved.drop(columns='year').sort_index(axis=1),
        check_dtype=False, atol=1e-10, rtol=1e-10,
    )
    prior = json.loads(files['prior_validation'].read_text())['summary']
    got = legacy['summarize'](frame)
    for key, value in prior['total'].items():
        assert np.isclose(got[key], value, atol=1e-12, rtol=1e-12), key
    assert (got['cards'], got['card_months'], frame.month.nunique()) == (170, 1982, 13)
    assert got['valid_thresholds'] == 1551 and got['nonincreasing_grade_price'] == 52
    assert (frame.date.min(), frame.date.max()) == tuple(prior['sample_dates'])
    for g in (9, 10):
        assert frame[f'under_fee_{g}'].sum() == prior['old_under_fee'][str(g)]
        assert frame[f'at_benchmark_{g}'].sum() == prior['at_benchmark'][str(g)] == 0
        assert (~frame[f'covers_{g}']).eq(frame[f'under_fee_{g}']).all()
        frame[f'short_{g}'] = frame[f'under_fee_{g}'].astype(int)
    assert (frame.short_9.sum(), frame.short_10.sum()) == (1631, 102)
    assert round(got['threshold_median'] * 100, 2) == 22.93
    frame['gap'] = frame.short_9 - frame.short_10
    frame['short9_cover10'] = frame.short_9 * (1 - frame.short_10)
    frame['reversal'] = frame.case.eq('nonincreasing_grade_price')
    frame['qstar'] = frame.break_even_min_psa10_probability
    assert frame.qstar.notna().eq(frame.short9_cover10.eq(1)).all()
    return frame, got


def join_manifest(frame, files):
    ids = ['Sample_ID', 'PSA_Spec_ID', 'Category', 'Language']
    fields = ids + ['Pair_ID', 'Set', 'Card_Number', 'Card_Title']
    manifest = pd.read_csv(files['manifest'], usecols=fields, dtype={'PSA_Spec_ID': str, 'Card_Number': str})
    assert len(manifest) == manifest.Sample_ID.nunique() == manifest.PSA_Spec_ID.nunique() == 200
    years = pd.read_csv(files['years'], usecols=['Sample_ID', 'PSA_Spec_ID', 'release_year_proxy', 'year_conflict'],
                        dtype={'PSA_Spec_ID': str})
    assert len(years) == len(manifest)
    full = manifest.merge(years, on=ids[:2], validate='one_to_one')
    assert len(full) == len(manifest)
    joined = frame.merge(full.drop(columns='Card_Title'), on=ids, validate='many_to_one')
    assert len(joined) == len(frame) and not joined.duplicated(['Sample_ID', 'month']).any()
    joined['Raw_band'] = pd.cut(joined.raw_price, [0, 25, 100, 250, np.inf], right=False, labels=RAW_BANDS)
    joined['Era'] = np.select(
        [joined.year_conflict | joined.release_year_proxy.isna(), joined.release_year_proxy.lt(2010),
         joined.release_year_proxy.lt(2020)],
        ['unknown', 'before_2010', '2010_2019'], default='2020_later',
    )
    joined['Language_category'] = joined.Language + ' ' + joined.Category
    assert joined.Raw_band.notna().all()
    return joined, full


def make_pairs(frame, manifest, expected_path):
    general = manifest[manifest.Category.eq('General')]
    assert general.Pair_ID.notna().all() and general.Pair_ID.nunique() == 85
    assert general.groupby('Pair_ID').Language.agg(lambda v: sorted(v) == ['EN', 'JP']).all()
    rows = frame[frame.Category.eq('General')]
    assert rows.Pair_ID.isin(general.Pair_ID).all()
    assert not rows.duplicated(PAIR_KEYS + ['Language']).any()
    en = rows.loc[rows.Language.eq('EN'), PAIR_KEYS + PAIR_SOURCE]
    jp = rows.loc[rows.Language.eq('JP'), PAIR_KEYS + PAIR_SOURCE]
    both = en.merge(jp, on=PAIR_KEYS, suffixes=('_EN', '_JP'), validate='one_to_one').sort_values(PAIR_KEYS)
    assert (both.Pair_ID.nunique(), len(both), both.month.nunique()) == (68, 819, 13)
    assert not both.duplicated(['Pair_ID', 'month']).any()
    for name in ('date', 'fee_source_record_id'):
        assert both[f'{name}_EN'].eq(both[f'{name}_JP']).all(), name
    bymonth = both.groupby('month', as_index=False).agg(pairs=('Pair_ID', 'size'))
    pd.testing.assert_frame_equal(bymonth, pd.read_csv(expected_path))
    for label in GRADE_METRICS:
        both['diff_' + label] = both[label + '_EN'] - both[label + '_JP']
    both['en_gap_larger'] = both.diff_gap.gt(0).astype(int)
    both['gap_equal'] = both.diff_gap.eq(0).astype(int)
    both['en_gap_smaller'] = both.diff_gap.lt(0).astype(int)
    both['raw_en_jp_ratio'] = both.raw_price_EN / both.raw_price_JP
    assert both.diff_gap.eq(both.diff_short_9 - both.diff_short_10).all()

    indexes = ['Pair_ID', 'Language']
    pair_index = general.set_index(indexes)[['Sample_ID', 'PSA_Spec_ID', 'Card_Title', 'Set', 'Card_Number']]
    card_rows = rows.groupby(indexes).size().rename('eligible_card_months')
    wide_index = pair_index.join(card_rows).unstack('Language')
    wide_index.columns = [f'{name}_{lang}' for name, lang in wide_index.columns]
    pair_audit = wide_index.join(both.groupby('Pair_ID').size().rename('common_pair_months'))
    for col in ('eligible_card_months_EN', 'eligible_card_months_JP', 'common_pair_months'):
        pair_audit[col] = pair_audit[col].fillna(0).astype(int)
    pair_audit['status'] = np.select(
        [pair_audit.common_pair_months.gt(0),
         pair_audit.eligible_card_months_EN.gt(0) & pair_audit.eligible_card_months_JP.gt(0)],
        ['included', 'no_common_month_fee'], default='one_or_both_sides_without_eligible_rows',
    )
    return both, pair_audit.reset_index()


def support_rows(frame, prior_path):
    rows = []
    for name in ['Language', 'Category', 'Language_category', 'Era', 'Raw_band', 'official_fee_usd']:
        for value, subset in frame.groupby(name, observed=True):
            cards = subset.Sample_ID.nunique()
            rows.append({'variable': name, 'group': str(value), 'cards': cards, 'card_months': len(subset),
                         'months': subset.month.nunique(), 'raw_median': subset.raw_price.median(),
                         'row_minimum_descriptive': supported(cards, len(subset))})
    result = pd.DataFrame(rows)
    prior = pd.read_csv(prior_path)
    pd.testing.assert_frame_equal(result.sort_values(['variable', 'group']).reset_index(drop=True),
                                  prior.sort_values(['variable', 'group']).reset_index(drop=True), atol=1e-10)
    return result


def q_summary(data, unit, qcol, reversal):
    valid = data[data[qcol].notna()]
    n_units = int(valid[unit].nunique())
    qs = valid[qcol].quantile([.25, .5, .75]) * 100 if supported(n_units, len(valid)) else [np.nan] * 3
    return dict(q_valid_rows=len(valid), q_valid_units=n_units, q_share_pct=100 * len(valid) / len(data),
                q_p25_pct=qs[.25] if isinstance(qs, pd.Series) else np.nan,
                q_median_pct=qs[.5] if isinstance(qs, pd.Series) else np.nan,
                q_p75_pct=qs[.75] if isinstance(qs, pd.Series) else np.nan,
                reversals=int(data[reversal].sum()))


def estimates(data, unit, metrics, rng=None):
    by_unit = data.groupby(unit, sort=True)[metrics]
    sums = by_unit.sum().to_numpy(dtype=float)
    sizes = by_unit.size().to_numpy(dtype=float)
    assert len(sizes) == data[unit].nunique() and sizes.sum() == len(data)
    means = sums / sizes[:, None]
    points = [100 * sums.sum(axis=0) / sizes.sum(), 100 * means.mean(axis=0)]
    if rng is None:
        limits = [np.full((2, len(metrics)), np.nan)] * 2
    else:
        multiplicity = rng.multinomial(len(sizes), np.full(len(sizes), 1 / len(sizes)), size=DRAWS)
        assert np.all(multiplicity.sum(axis=1) == len(sizes))
        draws = [100 * (multiplicity @ sums) / (multiplicity @ sizes)[:, None],
                 100 * (multiplicity @ means) / len(sizes)]
        limits = [np.quantile(values, [.025, .975], axis=0) for values in draws]
    return [
        {'weight': weight, 'metric': key, 'estimate': v[j], 'lower': ci[0, j], 'upper': ci[1, j],
         'units': len(sizes), 'rows': len(data), 'support': supported(len(sizes), len(data))}
        for weight, v, ci in zip(['observation', 'unit_equal'], points, limits)
        for j, key in enumerate(metrics)
    ]


def make_unmatched_contrasts(rows):
    gaps = rows[rows.metric.eq('gap')].set_index(['excluded_month', 'weight', 'group'])
    out = []
    for (month, w), _ in gaps.groupby(level=[0, 1], sort=False):
        for name, left, right in [('Promo-General', 'Promo', 'General'), ('EN-JP', 'EN', 'JP')]:
            a, b = (gaps.loc[(month, w, g)] for g in (left, right))
            out.append(dict(group=name, metric='diff_gap', weight=w, excluded_month=month,
                            estimate=a.estimate-b.estimate, support=bool(a.support and b.support),
                            left_units=a.units, left_rows=a.rows, right_units=b.units, right_rows=b.rows))
    return pd.DataFrame(out)


def analyze(frame, pairs):
    rng = np.random.Generator(np.random.PCG64(SEED))
    groups = [(label, frame.loc[mask]) for label, mask in [
        ('All', frame.Sample_ID.notna()),
        ('General', frame.Category.eq('General')),
        ('Promo', frame.Category.eq('Promo')),
        ('EN', frame.Language.eq('EN')),
        ('JP', frame.Language.eq('JP')),
    ]]
    groups += [(label, g) for label in RAW_BANDS for g in [frame[frame.Raw_band.eq(label)]]
               if supported(g.Sample_ID.nunique(), len(g))]
    metrics = [f'{metric}_{lang}' for lang in ('EN', 'JP') for metric in GRADE_METRICS]
    metrics += ['diff_' + name for name in GRADE_METRICS] + ['en_gap_larger', 'gap_equal', 'en_gap_smaller']
    full_rates, full_pairs, monthly, groups_q = [], [], [], []
    for label, data in groups:
        full_rates.extend(dict(group=label, **x) for x in estimates(data, 'Sample_ID', GRADE_METRICS, rng))
        groups_q.append(dict(group=label, total_units=data.Sample_ID.nunique(), total_rows=len(data),
                             raw_median=data.raw_price.median(), **q_summary(data, 'Sample_ID', 'qstar', 'reversal')))
    for label in RAW_BANDS:
        if label in {r['group'] for r in groups_q}:
            continue
        data = frame[frame.Raw_band.eq(label)]
        groups_q.append(dict(group=label, total_units=data.Sample_ID.nunique(), total_rows=len(data),
                             raw_median=data.raw_price.median(), **q_summary(data, 'Sample_ID', 'qstar', 'reversal')))
    full_pairs = [dict(group='Paired', **x) for x in estimates(pairs, 'Pair_ID', metrics, rng)]
    for lang in ('EN', 'JP'):
        groups_q.append(dict(group=f'Paired_{lang}', total_units=pairs.Pair_ID.nunique(), total_rows=len(pairs),
                             raw_median=pairs[f'raw_price_{lang}'].median(),
                             **q_summary(pairs, 'Pair_ID', f'qstar_{lang}', f'reversal_{lang}')))
    for month in sorted(frame.month.unique()):
        for label, data in groups:
            kept = data[data.month.ne(month)]
            monthly.extend(dict(group=label, excluded_month=month, **x)
                           for x in estimates(kept, 'Sample_ID', GRADE_METRICS))
        kept_pairs = pairs[pairs.month.ne(month)]
        monthly.extend(dict(group='Paired', excluded_month=month, **x)
                       for x in estimates(kept_pairs, 'Pair_ID', metrics))

    group_results = pd.DataFrame(full_rates)
    pair_results = pd.DataFrame(full_pairs)
    by_month = pd.DataFrame(monthly).drop(columns=['lower', 'upper'])
    all_points = pd.concat([group_results, pair_results], ignore_index=True).assign(excluded_month='none')
    contrasts = make_unmatched_contrasts(pd.concat([all_points, by_month], ignore_index=True))
    # Independent identities for the paired subtraction and state shares.
    for weight, z in pair_results.groupby('weight'):
        v = z.set_index('metric').estimate
        for key in GRADE_METRICS:
            assert np.isclose(v['diff_'+key], v[key+'_EN'] - v[key+'_JP']), (weight, key)
        assert np.isclose(v.diff_gap, v.diff_short_9 - v.diff_short_10)
        assert np.isclose(v.en_gap_larger + v.gap_equal + v.en_gap_smaller, 100)
    assert pairs.en_gap_smaller.sum() + pairs.gap_equal.sum() + pairs.en_gap_larger.sum() == len(pairs)
    assert by_month.groupby(['group','weight','metric']).size().eq(13).all()
    return group_results, pair_results, pd.DataFrame(groups_q), by_month, contrasts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, default=Path.cwd())
    parser.add_argument('--desktop', type=Path, default=Path.home() / 'Desktop')
    parser.add_argument('--out', type=Path, default=ROOT / 'results')
    args = parser.parse_args()
    lock = json.loads((ROOT / 'C_Analysis_Freeze.json').read_text())
    assert sha256(ROOT / 'C_Analysis_Protocol_Frozen.md') == lock['protocol_sha256']
    assert sha256(Path(__file__)) == lock['analysis_code_sha256']
    files = identify_frozen_files(args.workspace.resolve(), args.desktop.resolve())
    before = {key: sha256(p) for key, p in files.items()}
    assert before == lock['input_sha256_by_role']
    args.out.mkdir(parents=True, exist_ok=False)
    print('UTC execution start', datetime.now(timezone.utc).isoformat(), flush=True)
    print('Frozen lock verified', lock['frozen_utc'], flush=True)
    frame, baseline = reproduce(files)
    print('PASS: exact reused cohort and saved fields. 170 cards / 1,982 card-months; 1,631 / 102 short; q* 1,551.', flush=True)
    frame, manifest = join_manifest(frame, files)
    pairs, pair_audit = make_pairs(frame, manifest, files['prior_pair_support'])
    support = support_rows(frame, files['prior_support'])
    print('PASS: card keys, pair-month keys and prior group support. 85 mapped pairs; 68 / 819 retained.', flush=True)
    group, pair, q, monthly, contrast = analyze(frame, pairs)
    print(f'Executed {DRAWS} block bootstrap draws per reported set, seed {SEED}, and 13 month omissions.', flush=True)

    audits = pairs[['Pair_ID', 'month', 'official_fee_usd', 'Sample_ID_EN', 'Sample_ID_JP',
                    'PSA_Spec_ID_EN', 'PSA_Spec_ID_JP', 'fee_source_record_id_EN',
                    'short_9_EN', 'short_10_EN', 'short_9_JP', 'short_10_JP', 'diff_gap',
                    'qstar_EN', 'qstar_JP', 'raw_en_jp_ratio']].copy()
    pair_monthly = pairs.groupby('month', as_index=False).agg(
        pair_months=('Pair_ID', 'size'), nominal_fee=('official_fee_usd', 'first'))
    both_q = pairs.qstar_EN.notna() & pairs.qstar_JP.notna()
    report = {
        'baseline': baseline,
        'under_fee_counts': {'9': int(frame.short_9.sum()), '10': int(frame.short_10.sum())},
        'pair': {'manifest_pairs': 85, 'common_pairs': int(pairs.Pair_ID.nunique()), 'pair_months': len(pairs),
                 'months': int(pairs.month.nunique()), 'joint_q_rows': int(both_q.sum()),
                 'joint_q_pairs': int(pairs.loc[both_q, 'Pair_ID'].nunique()),
                 'en_larger': int(pairs.en_gap_larger.sum()), 'equal': int(pairs.gap_equal.sum()),
                 'en_smaller': int(pairs.en_gap_smaller.sum()),
                 'median_raw_en': float(pairs.raw_price_EN.median()), 'median_raw_jp': float(pairs.raw_price_JP.median()),
                 'raw_ratio_quartiles': pairs.raw_en_jp_ratio.quantile([.25,.5,.75]).tolist(),
                 'months_per_pair': pairs.groupby('Pair_ID').size().quantile([0,.5,1]).tolist()},
        'seed': SEED, 'draws_per_set': DRAWS,
        'python': platform.python_version(), 'pandas': pd.__version__, 'numpy': np.__version__,
    }
    for name, data in [('Group_Coverage', group), ('Paired_Coverage', pair), ('Conditional_qstar', q),
                       ('Leave_One_Month_Out', monthly), ('Unmatched_Gap_Contrasts', contrast),
                       ('Subgroup_Support', support), ('Pair_Membership', pair_audit),
                       ('Pair_Month_Audit', audits), ('Pair_Month_Support', pair_monthly)]:
        write_csv(data, args.out / f'{name}.csv')
    assert before == {key: sha256(p) for key, p in files.items()}
    with (args.out / 'Input_Integrity.csv').open('w', newline='', encoding='utf-8-sig') as f:
        out = csv.writer(f)
        out.writerow(['input_role','path','sha256_before','sha256_after','unchanged'])
        for role, p in files.items():
            out.writerow([role, p, before[role], before[role], True])
    (args.out / 'Validation.json').write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)+'\n')
    print('PASS: paired decomposition, support and 13 omission identities; frozen inputs preserved.', flush=True)
    print('No regression, p-value, subsequent price outcome, or new POP analysis.', flush=True)
    print('UTC execution finish', datetime.now(timezone.utc).isoformat(), flush=True)


if __name__ == '__main__':
    main()
