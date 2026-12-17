"""Frozen descriptive E1–E4 analysis. Run with Python, pandas, numpy and matplotlib."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import platform
import re

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
EPS = 1e-8
GRADES = [v / 2 for v in range(2, 19)] + [10.0]
IDS = ['Sample_ID', 'PSA_Spec_ID']
KEY = IDS + ['date']
EXCLUDE = {f'JP-{i:03}' for i in [*range(1, 9), 33]}
STATES = ['shortfall', 'indeterminate', 'covers']
COUNTS = ['total', 'pop9', 'pop10']
PCTL = [.05, .10, .25, .50, .75, .90, .95]


def digest(path):
    with Path(path).open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def read(path, **kwargs):
    return pd.read_csv(path, dtype={k: str for k in IDS + ['psa_spec_id']},
                       low_memory=False, **kwargs)


def date(series):
    return pd.to_datetime(series, utc=True, format='mixed').dt.tz_localize(None)


def save(frame, filename):
    frame.to_csv(ROOT / filename, index=False, float_format='%.12g')


def write_json(obj, filename):
    def scalar(value):
        return value.item() if isinstance(value, np.generic) else str(value)
    (ROOT / filename).write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=scalar) + '\n')


def records(files):
    return pd.DataFrame([{'source': name, 'path': str(path), 'bytes': path.stat().st_size,
                          'sha256': digest(path)} for name, path in sorted(files.items())])


def parameters():
    p = ArgumentParser()
    p.add_argument('--archive', type=Path, required=True, help='Archived pokedata_research directory')
    p.add_argument('--manuscript-dir', type=Path, required=True)
    p.add_argument('--reference', type=Path, required=True, help='Frozen BreakEven_Card_Month.csv')
    p.add_argument('--dossier', type=Path, required=True)
    p.add_argument('--public-zip', type=Path, required=True)
    return p.parse_args()


def prepare_inputs(args):
    a = args.archive
    pos = a / 'PokeDATA_200_History_2026-11-13'
    cal = a / 'Pokemon_Cost_Floor_Analysis_2026-11-14'
    fees = a / 'PSA_Historical_Grading_Fees_2022_2026'
    ch = a / 'CollectHolo_External_POP_Validation_2026-11-15'
    m = args.manuscript_dir / 'English_Manuscript_v1.0'
    paths = {
        'reference': args.reference, 'dossier': args.dossier, 'public_zip': args.public_zip,
        'manuscript': m / 'Pokemon_Manuscript_EN_v1.1.docx',
        'si': m / 'Pokemon_Supporting_Information_EN_v1.1.docx',
        'manifest': pos / '00_manifest/Pokemon_Sample_Master_200_Revised_2026-11-14.csv',
        'price': pos / '02_combined/price_history.csv',
        'pop': pos / '02_combined/pop_all_grades_for_total.csv',
        'pop_total': pos / '02_combined/total_pop_calculated.csv',
        'cost_protocol': cal / 'Analysis_Protocol.md',
        'cost_protocol_seal': cal / 'reproducibility/protocol_freeze.json',
        'cost_cov': cal / 'Price_Cost_Coverage.csv', 'fee_panel': cal / 'PSA_Service_Cost_Panel.csv',
        'monthly': cal / 'data/monthly_actual_price_pop.csv',
        'fee_changes': fees / 'PSA_Fee_Changes.csv', 'fee_history': fees / 'PSA_Historical_Fees.csv',
        'ch': ch / 'data/CollectHolo_original_psa_population_daily.csv',
        'ch_182': ch / 'Matched_Cards.csv',
        'ch_173': a / 'CollectHolo_PokeDATA_Identity_POP_Audit_2026-11-17/Conservative_173_Cards.csv',
    }
    raw = sorted(pos.glob('01_cards/*/raw/population_page_*.json'))
    assert len(raw) == 200
    paths.update({f'raw_pop_{p.parents[1].name}': p for p in raw})
    print('Input archive sealed for analysis', len(paths), 'files', flush=True)
    return paths


def freeze_check(paths):
    expected = (ROOT / 'E_Protocol_Freeze.sha256').read_text().split()[0]
    actual = digest(ROOT / 'E_Analysis_Protocol_Frozen.md')
    assert expected == actual, 'E protocol hash mismatch'
    baseline = json.loads(paths['cost_protocol_seal'].read_text())
    assert baseline['sha256'] == digest(paths['cost_protocol'])
    print('Protocol SHA-256', actual, flush=True)
    return actual


def prepare_monthly(paths, manifest):
    fields = KEY + ['anchor', 'psa_9_price', 'psa_10_price', 'raw_price', 'total_pop',
                    'psa_9_pop', 'psa_10_pop', 'pop_event_utc']
    m = read(paths['monthly'], usecols=fields).query("anchor == 'month_end'").copy()
    m['date'] = date(m.date)
    m['pop_event_utc'] = date(m.pop_event_utc)
    m = m.drop(columns='anchor').rename(columns={'psa_9_price': 'price9', 'psa_10_price': 'price10'})
    assert not m.duplicated(KEY).any()
    check_identity(m, manifest)

    price = read(paths['price'], usecols=IDS + ['date_utc', 'series', 'value', 'currency'])
    price['date'] = date(price.date_utc)
    assert price.currency.eq('USD').all()
    assert price.date.eq(price.date.dt.normalize()).all()
    assert not price.duplicated(KEY + ['series']).any()
    check_identity(price, manifest)
    price = price.loc[price.date.dt.is_month_end & price.date.between(m.date.min(), m.date.max())]
    p = price.pivot(index=KEY, columns='series', values='value').rename(
        columns={'psa_9_price': 'price9', 'psa_10_price': 'price10'})
    for col in ('raw_price', 'price9', 'price10'):
        assert np.allclose(m.set_index(KEY)[col], p[col].reindex(m.set_index(KEY).index),
                           equal_nan=True, atol=EPS, rtol=0)
    return m.merge(manifest, on=IDS, validate='many_to_one')


def check_identity(frame, manifest):
    observed = frame[IDS].drop_duplicates()
    assert not observed.Sample_ID.duplicated().any()
    assert len(observed.merge(manifest[IDS], on=IDS)) == len(observed)


def common_value_bulk(paths, monthly, fees):
    cols = KEY + ['anchor', 'grade', 'service_offer_id', 'offer_type', 'benchmark',
                  'official_fee_usd', 'raw_price', 'grade_price', 'analysis_eligible',
                  'value_floor_usd', 'max_value_usd', 'fee_source_record_id']
    selected = []
    for chunk in pd.read_csv(paths['cost_cov'], usecols=cols, chunksize=80000,
                             dtype={**dict.fromkeys(IDS, str), 'grade': str}):
        use = chunk.query("anchor == 'month_end' and service_offer_id == 'STD_Value_Bulk' "
                          "and offer_type == 'standard' and analysis_eligible").copy()
        selected.append(use)
    base = pd.concat(selected, ignore_index=True)
    base['date'] = date(base.date)
    assert set(base.grade) == {'9', '10'}
    fields = ['official_fee_usd', 'raw_price', 'fee_source_record_id', 'value_floor_usd', 'max_value_usd']
    shares = {}
    for mode, g in base.groupby('benchmark'):
        m = g[g.grade.eq('9')].merge(g[g.grade.eq('10')], on=KEY, suffixes=('_9', '_10'),
                                      validate='one_to_one')
        for c in fields:
            a, b = m[c + '_9'], m[c + '_10']
            assert (a.eq(b) | (a.isna() & b.isna())).all()
        ref = m[KEY + [c + '_9' for c in fields] + ['grade_price_9', 'grade_price_10']]
        ref = ref.rename(columns={c + '_9': c for c in fields})
        f = fees.query("service_offer_id == 'STD_Value_Bulk' and benchmark_usable").loc[
            lambda x: x.benchmark.eq(mode), ['date', 'official_fee_usd', 'fee_source_record_id']]
        joined = ref.merge(f, on=['date', 'official_fee_usd', 'fee_source_record_id'],
                           validate='many_to_one')
        assert len(joined) == len(ref)
        d = ref.merge(monthly, on=KEY, validate='one_to_one', suffixes=('_fee_file', ''))
        assert len(d) == len(ref)
        for x, y in [('price9', 'grade_price_9'), ('price10', 'grade_price_10'), ('raw_price', 'raw_price_fee_file')]:
            assert np.allclose(d[x], d[y], atol=EPS, rtol=0)
        assert (d[['price9', 'price10', 'raw_price', 'official_fee_usd']] > 0).all().all()
        shares[mode] = d.drop(columns=['grade_price_9', 'grade_price_10', 'raw_price_fee_file'])
    return shares


def base_prices(frame):
    out = frame.copy()
    out['C'] = out.raw_price + out.official_fee_usd
    out['spread'] = out.price10 - out.price9
    under9, under10 = (out.price9 - out.C).le(EPS), (out.price10 - out.C).le(EPS)
    out['under9'] = under9
    out['under10'] = under10
    out['q_case'] = np.select(
        [out.spread.lt(0), out.spread.eq(0), (out.price9 - out.C).ge(-EPS),
         (out.price10 - out.C).ge(-EPS)],
        ['price_reversal', 'equal_grade_prices', 'PSA9_covers', 'conditional_q'],
        default='PSA10_shortfall')
    out['q_unbounded'] = (out.C - out.price9) / out.spread.where(out.spread.gt(0))
    out['q_star'] = out.q_unbounded.where(out.q_case.eq('conditional_q')).clip(upper=1)
    return out


def reproduce(strict, reference):
    d = strict.sort_values(KEY).reset_index(drop=True)
    r = read(reference).sort_values(KEY).reset_index(drop=True)
    r['date'] = date(r.date)
    assert len(d) == 1982 and d.Sample_ID.nunique() == 170 and d[KEY].equals(r[KEY])
    for col, legacy in [('raw_price', 'raw_price'), ('price9', 'grade_price_9'),
                        ('price10', 'grade_price_10'), ('official_fee_usd', 'official_fee_usd'),
                        ('q_star', 'break_even_min_psa10_probability')]:
        assert np.allclose(d[col], r[legacy], atol=EPS, rtol=0, equal_nan=True)
    assert (int(d.under9.sum()), int(d.under10.sum()), int(d.q_star.count()),
            int(d.spread.lt(0).sum())) == (1631, 102, 1551, 52)
    assert np.isclose(d.q_star.median(), .2292886818441415, atol=1e-12, rtol=0)
    return {'rows': len(d), 'cards': d.Sample_ID.nunique(), 'q_defined': d.q_star.count(),
            'q_median': d.q_star.median(), 'under9_n': d.under9.sum(), 'under10_n': d.under10.sum(),
            'under9_rate': d.under9.mean(), 'under10_rate': d.under10.mean(),
            'price_reversals': d.spread.lt(0).sum(), 'flat_grade_prices': d.spread.eq(0).sum()}


def population(paths, manifest):
    g = read(paths['pop'])
    g['date'] = date(g.date_utc)
    t = read(paths['pop_total'])
    t['date'] = date(t.date_utc)
    check_identity(g, manifest)
    check_identity(t, manifest)
    assert len(g[IDS].drop_duplicates()) == len(manifest)
    assert not g.duplicated(KEY + ['grade']).any()
    assert g['pop'].ge(0).all() and g['pop'].mod(1).eq(0).all()
    states = {}
    for sid, a in g.groupby('Sample_ID'):
        assert sorted(a.grade.unique()) == GRADES
        w = a.pivot(index='date', columns='grade', values='pop').sort_index().reindex(columns=GRADES).ffill()
        derived = w.sum(axis=1, min_count=18)
        t0 = t.loc[t.Sample_ID.eq(sid)].set_index('date').value
        assert derived.index.equals(t0.index)
        assert np.allclose(derived, t0, equal_nan=True, atol=0, rtol=0)
        p = next(p for name, p in paths.items() if name.startswith('raw_pop_') and name.endswith(sid))
        data = pd.DataFrame(json.loads(p.read_text())['pop_data'])
        data['date'] = date(data.date)
        data['grade'] = data.grade.astype(float)
        result = data.set_index(['date', 'grade']).sort_index()['pop']
        ref = a.set_index(['date', 'grade']).sort_index()['pop']
        assert ref.index.equals(result.index) and np.array_equal(ref, result), sid
        states[sid] = w
    assert len(states) == 200
    matrix = [s.diff() for s in states.values()]
    audit = {'cards': len(states), 'raw_grade_rows': len(g), 'state_dates': len(t),
             'all_grade_negative_updates': sum(int(d.lt(0).sum().sum()) for d in matrix),
             'negative_total_state_changes': sum(int(w.sum(axis=1, min_count=18).diff().lt(0).sum())
                                                for w in states.values()),
             'all_raw_POP_records_match_combined': True, 'all_total_file_matches': True}
    return states, audit


def state_counts(row):
    return np.array([row.sum(), row.iloc[-2], row.iloc[-1]], dtype=float)


def locate(w, ts, age=None):
    hit = w.index.searchsorted(ts, side='right') - 1
    if hit < 0:
        return 'before_fully_initialized', -1
    if ts > w.index[-1]:
        return 'after_last_source_event', -1
    if w.iloc[hit].isna().any():
        return 'before_fully_initialized', -1
    if age is not None and ts - w.index[hit] > age:
        return 'endpoint_stale', -1
    return 'valid', hit


def levels(rows, histories, external=False):
    result = []
    for r in rows.itertuples(index=False):
        found = {'Sample_ID': r.Sample_ID, 'PSA_Spec_ID': r.PSA_Spec_ID, 'date': r.date}
        w = histories.get(r.Sample_ID)
        status, j = ('no_matched_card', -1) if w is None else locate(
            w, r.date, pd.Timedelta(hours=48) if external else None)
        found['pop_status'] = status
        if j >= 0:
            found.update(zip(COUNTS, state_counts(w.iloc[j]), strict=True))
            found['pop_date'] = w.index[j]
        result.append(found)
    out = pd.DataFrame(result)
    for name in COUNTS + ['pop_date']:
        if name not in out:
            out[name] = pd.NaT if name == 'pop_date' else np.nan
    assert out.loc[out.pop_date.notna(), 'pop_date'].le(out.loc[out.pop_date.notna(), 'date']).all()
    return out


def states_by_bounds(lower, upper):
    return pd.Series(np.select([upper.lt(-EPS), lower.ge(-EPS), upper.ge(-EPS)],
                               ['shortfall', 'covers', 'indeterminate'],
                               default='unavailable'), index=lower.index)


def analyze_levels(frame):
    d = frame.copy()
    relevant = d[COUNTS].notna().all(axis=1)
    assert (d.loc[relevant, COUNTS] >= 0).all().all()
    assert (d.loc[relevant, 'pop9'] + d.loc[relevant, 'pop10']).le(d.loc[relevant, 'total']).all()
    has = relevant & d.total.gt(0)
    d['e1_valid'] = has & d.q_star.notna()
    d['e2_valid'] = has & d.spread.ge(0)
    d['p9'] = d.pop9 / d.total.where(has)
    d['p10'] = d.pop10 / d.total.where(has)
    d['D'] = (d.q_star - d.p10).where(d.e1_valid)
    d['lower_share'] = (d.total - d.pop9 - d.pop10) / d.total.where(has)
    d['Fmax_lower'] = (d.p10 * d.price10 + d.p9 * d.price9 - d.raw_price).where(d.e2_valid)
    d['Fmax_upper'] = (d.p10 * d.price10 + (1 - d.p10) * d.price9 - d.raw_price).where(d.e2_valid)
    d['L'] = d.Fmax_lower - d.official_fee_usd
    d['U'] = d.Fmax_upper - d.official_fee_usd
    d['width'] = d.U - d.L
    d['state'] = states_by_bounds(d.L, d.U)
    part = d[d.e2_valid]
    assert part.L.le(part.U + EPS).all()
    assert np.allclose(part.width, part.lower_share * part.price9, atol=EPS, rtol=0)
    relevant = d[d.e1_valid]
    assert np.allclose(relevant.U, -relevant.D * relevant.spread, atol=EPS, rtol=0)
    assert (relevant.U.lt(-EPS) == (relevant.D * relevant.spread).gt(EPS)).all()
    return d


def attach_levels(frame, source, external=False):
    return analyze_levels(frame.merge(levels(frame, source, external), on=KEY, validate='one_to_one'))


def weighted_quantile(x, w, q):
    i = np.argsort(x)
    z = np.cumsum(w[i])
    return x[i[min(np.searchsorted(z, q * z[-1]), len(x) - 1)]]


def stats(d, name, wcol):
    output = {'group': name, 'card_months': len(d), 'cards': d.Sample_ID.nunique(),
              'months': d.date.dt.to_period('M').nunique(), 'first': d.date.min(), 'last': d.date.max(),
              'weight': wcol, 'price_reversal': int(d.spread.lt(0).sum()),
              'equal_grade_prices': int(d.spread.eq(0).sum()), 'pop_positive': int(d.total.gt(0).sum()),
              'q_defined_n': int(d.q_star.notna().sum())}
    for k in ('e1', 'e2'):
        x = d[d[k + '_valid']].copy()
        output[k + '_n'] = len(x)
        output[k + '_cards'] = x.Sample_ID.nunique()
        output[k + '_months'] = x.date.dt.to_period('M').nunique()
        if not len(x):
            continue
        weights = 1 / x.groupby('Sample_ID').date.transform('size') if wcol == 'equal_card' else pd.Series(1., index=x.index)

        def mean(values):
            return float(np.average(values, weights=weights))

        def quant(col):
            a = x[col].to_numpy()
            output[col + '_mean'] = mean(a)
            for q in PCTL:
                output[f'{col}_p{int(round(q*100)):02}'] = (
                    float(weighted_quantile(a, weights.to_numpy(), q)) if wcol == 'equal_card'
                    else float(np.quantile(a, q)))

        if k == 'e1':
            for c in ['D', 'p10', 'q_star']:
                quant(c)
            for th in (.05, .10, .20, .30):
                output[f'D_ge_{int(th*100)}pp'] = mean(x.D.ge(th))
            output['D_gt_zero'] = mean(x.D.gt(0))
        else:
            for state in STATES:
                mask = x.state.eq(state)
                output[state + '_n'] = int(mask.sum())
                output[state + '_share'] = mean(mask)
                output[state + '_cards'] = x[mask].Sample_ID.nunique()
            for c in ['width', 'lower_share', 'L', 'U']:
                quant(c)
            output['width_ge_1_share'] = mean(x.width.ge(1))
    return output


def dual(d, name):
    return [stats(d, name, w) for w in ['equal_card_month', 'equal_card']]


def subset(frame, keys):
    return frame.merge(keys[KEY], on=KEY, validate='one_to_one')


def rolling(rows, histories, days, external=False):
    result = []
    for sid, group in rows.groupby('Sample_ID', sort=False):
        w = histories.get(sid)
        if w is None:
            for key in group[KEY].to_dict('records'):
                result.append(key | {'window_status': 'no_matched_card'})
            continue
        neg = w.diff().lt(0).any(axis=1).cumsum().to_numpy()
        day_indices = w.index.normalize().values
        age = pd.Timedelta(hours=48) if external else None
        for row in group.itertuples(index=False):
            result_row = {field: getattr(row, field) for field in KEY}
            start = row.date - pd.Timedelta(days=days)
            status_end, hi = locate(w, row.date, age)
            status_start, lo = locate(w, start, age)
            status = status_end if hi < 0 else status_start
            if status == 'valid':
                if external and (np.diff(day_indices[lo:hi+1]) > np.timedelta64(1, 'D')).any():
                    status = 'missing_internal_daily_snapshot'
                d = w.iloc[hi] - w.iloc[lo]
                total, p9, p10 = state_counts(d)
                result_row.update(zip(COUNTS, [total, p9, p10], strict=True))
                result_row.update(pop_start_date=w.index[lo], pop_date=w.index[hi],
                                  negative_update_dates=int(neg[hi] - neg[lo]))
                if status == 'valid' and neg[hi] > neg[lo]:
                    status = 'negative_grade_update'
                if status == 'valid' and (d.lt(0).any() or p9 + p10 > total or not d.mod(1).eq(0).all()):
                    status = 'inconsistent_increments'
            result_row['window_status'] = status
            result.append(result_row)
    d = pd.DataFrame(result)
    for col in COUNTS:
        if col not in d:
            d[col] = np.nan
    return d


def recent_frame(base, series, minimum):
    d = base.drop(columns=COUNTS + ['pop_date', 'pop_status'], errors='ignore').merge(
        series, on=KEY, validate='one_to_one')
    d['pop_status'] = d.window_status.mask(d.window_status.eq('valid') & d.total.lt(minimum), 'below_min_increment')
    for col in COUNTS:
        d['signed_delta_' + col] = d[col]
    d[COUNTS] = d[COUNTS].where(d.pop_status.eq('valid'), np.nan, axis=0)
    return analyze_levels(d)


def ch_source(paths, manifest):
    ch = read(paths['ch'])
    cols = [c for c in ch if c.startswith('grade_')] + ['psa_9', 'psa_10']
    qualified = [k for k in ch if k.startswith('qualified_') and k != 'qualified_total']
    assert len(cols) == 18 and ch[cols + qualified].notna().all().all()
    assert ch[cols + qualified].ge(0).all().all()
    assert ch.psa_total.eq(ch[cols].sum(axis=1) + ch.auth + ch.qualified_total).all()
    assert ch.qualified_total.eq(ch[qualified].sum(axis=1)).all()
    ch['date'] = date(ch.recorded_at_utc)
    assert not ch.duplicated(['psa_spec_id', 'date']).any()
    approved = {n: read(paths[f'ch_{n}'])[IDS] for n in (182, 173)}
    for n, cards in approved.items():
        check_identity(cards, manifest)
        assert len(cards) == n and cards.Sample_ID.is_unique
    assert set(approved[182].Sample_ID) - set(approved[173].Sample_ID) == EXCLUDE
    base = ch.merge(approved[182], left_on='psa_spec_id', right_on='PSA_Spec_ID', validate='many_to_one')
    return {sid: g.set_index('date')[cols].sort_index() for sid, g in base.groupby('Sample_ID')}, approved, {
        'external_numeric_grade_count': len(cols), 'native_total_decomposes_exactly': True,
        'official_ch_snapshot_rows': len(ch), 'chs_first': ch.date.min(), 'chs_last': ch.date.max(),
        'matched_ch_cards': len(approved[182]), 'conservative_ch_cards': len(approved[173])}


def pre_post_terms(event, fees, direction):
    local = fees.loc[fees.service.eq(event.service) & fees.benchmark.eq('Strict') &
                     fees.offer_type.eq('standard') & fees.benchmark_usable]
    diff = (local.date - event.event_date).dt.days
    side = diff.between(-45, -1) if direction == 'before' else diff.between(0, 45)
    amt = event.old_fee_usd if direction == 'before' else event.new_fee_usd
    matching = local[side & local.official_fee_usd.eq(amt)].sort_values(
        'date', ascending=direction == 'after')
    if matching.empty:
        return None, 'no_matching_strict_fee_month_end_within_45d'
    # A nearby fee with missing qualification is retained in diagnostics, but
    # the next eligible anchor can supply the terms within the frozen window.
    use = matching[matching[['max_value_usd', 'value_floor_usd']].notna().any(axis=1) &
                   matching.fee_basis.eq('per_card') &
                   matching.availability_status.isin(['listed_continuity_assumed',
                                                      'official_open_then_continuity_assumed'])]
    if use.empty:
        return matching.iloc[0], 'no_verified_value_range_or_fixed_per_card_terms'
    return use.iloc[0], 'verified_proxy_terms'


def price_eligible(terms, frame):
    eligible = pd.Series(True, index=frame.index)
    name = str(terms.offer_name).lower()
    clause = str(terms.eligibility).lower()
    excluded = bool(re.search(r'sports|vintage|nfl|star wars|one piece|1950', name)) and not bool(
        re.search(r'non-sports|tcg', name))
    excluded |= bool(re.search(r'all sports|pro football|sports cards only|major league baseball|star wars cards only|only one piece', clause))
    excluded &= not bool(re.search(r'tcg|non-sports|pokémon|pokemon', name))
    excluded |= bool(re.search(r'star wars|one piece|1950', name))
    year = bool(re.search(r'(?:199[7-9]|20\d{2})\s*(?:-|–|to)\s*(?:present|202\d)|2022\s*(?:&|and)\s*2023|1996\s*[-–]\s*2022', clause+' '+name))
    if excluded or year:
        return eligible & False
    for col in ['price9', 'price10']:
        if pd.notna(terms.max_value_usd):
            eligible &= frame[col].le(terms.max_value_usd)
        if pd.notna(terms.value_floor_usd):
            eligible &= frame[col].ge(terms.value_floor_usd)
    return eligible


def e3_analysis(paths, monthly, fees, all_levels):
    changes = read(paths['fee_changes'])
    changes['event_date'] = date(changes.event_date)
    histories = read(paths['fee_history']).set_index('record_id')
    event_rows = changes.query("event_date_status == 'official_exact' and "
                               "verification_status == 'official_confirmed' and new_fee_usd > old_fee_usd")
    write = []
    observations = []
    for e in event_rows.itertuples(index=False):
        anchor = e.event_date - pd.offsets.MonthEnd()
        pri = monthly.loc[monthly.date.eq(anchor)]
        pri = pri[pri[['raw_price', 'price9', 'price10']].gt(0).all(axis=1)].copy()
        pri = pri.merge(all_levels, on=KEY, validate='one_to_one')
        info = {'change_id': e.change_id, 'event_date': e.event_date, 'service': e.service,
                'old_fee': e.old_fee_usd, 'new_fee': e.new_fee_usd, 'date_anchor': anchor,
                'source_url': e.source_url, 'notes': e.notes, 'price_cards': len(pri)}
        near = changes[changes.event_date.sub(e.event_date).dt.days.abs().le(14) &
                       (changes.service.eq(e.service) | changes.event_date.eq(e.event_date))]
        info['concurrent_or_nearby_changes'] = ' | '.join(
            f'{n.event_date.date()} {n.service}: {n.change_type}' for n in near.itertuples(index=False)
            if n.change_id != e.change_id)
        terms_status = []
        for direction in ('before', 'after'):
            terms, status = pre_post_terms(e, fees, direction)
            terms_status.append(status)
            info[direction + '_terms_status'] = status
            if terms is None:
                continue
            for field in ['date', 'max_value_usd', 'value_floor_usd', 'membership', 'min_cards', 'minimum_condition',
                          'eligibility', 'exclusions', 'availability_status', 'qualification_source_record_id']:
                info[direction + '_' + field] = terms[field]
            qual = terms.qualification_source_record_id
            if qual in histories.index:
                source = histories.loc[qual]
                for k in ('estimated_turnaround', 'source_url', 'observed_date'):
                    info[direction + '_' + k] = source[k]
            if status == 'verified_proxy_terms':
                pri['eligible_' + direction] = price_eligible(terms, pri)
                info[direction + '_eligible_cards'] = int(pri['eligible_' + direction].sum())
        if terms_status != ['verified_proxy_terms'] * 2:
            write.append(info | {'status': 'terms_not_jointly_verified'})
            continue
        ba, aa = pri.eligible_before, pri.eligible_after
        pairs = pri[ba & aa].copy()
        info.update(joint_proxy_eligible=int((ba & aa).sum()), lost_proxy_eligible=int((ba & ~aa).sum()),
                    gained_proxy_eligible=int((aa & ~ba).sum()), neither_proxy_eligible=int((~ba & ~aa).sum()))
        bounds = analyze_levels(base_prices(pairs.assign(official_fee_usd=e.old_fee_usd)))
        n = int(bounds.e2_valid.sum())
        info['comparison_cards'] = n
        bounds['state_before'] = bounds.state
        bounds['state_after'] = states_by_bounds(bounds.Fmax_lower-e.new_fee_usd, bounds.Fmax_upper-e.new_fee_usd)
        bounds['price_held_fixed_pre_event'] = True
        positive = bounds.spread.gt(0) & bounds.e2_valid
        bounds['delta_q_pp'] = (100 * (e.new_fee_usd-e.old_fee_usd)/bounds.spread).where(positive)
        bounds['becomes_p10_short'] = np.where(positive, (bounds.Fmax_upper >= e.old_fee_usd-EPS) &
                                               (bounds.Fmax_upper < e.new_fee_usd-EPS), np.nan)
        if len(bounds):
            observations.append(bounds.assign(change_id=e.change_id, old_fee=e.old_fee_usd, new_fee=e.new_fee_usd))
        info.update(status=('supported' if n >= 30 else 'small_comparison' if n else 'no_comparison_cards'),
                    q_spread_positive_cards=int(positive.sum()), q_change_pp_mean=bounds.delta_q_pp.mean(),
                    q_change_pp_p25=bounds.delta_q_pp.quantile(.25),
                    q_change_pp_median=bounds.delta_q_pp.median(), q_change_pp_p75=bounds.delta_q_pp.quantile(.75),
                    becomes_p10_short_n=int(bounds.becomes_p10_short.sum()),
                    becomes_p10_short_rate=bounds.becomes_p10_short.mean())
        prior = int((positive & bounds.Fmax_upper.ge(e.old_fee_usd-EPS)).sum())
        info['becomes_p10_short_rate_among_previously_passing'] = info['becomes_p10_short_n']/prior if prior else np.nan
        for old, new in [('covers', 'indeterminate'), ('indeterminate', 'shortfall'), ('covers', 'shortfall')]:
            field = old + '_to_' + new
            old_n = int(bounds.state_before.eq(old).sum())
            count = int((bounds.state_before.eq(old) & bounds.state_after.eq(new)).sum())
            info[field + '_n'] = count
            info[field + '_rate'] = count/n if n else np.nan
            info[field + '_conditional_rate'] = count/old_n if old_n else np.nan
        transitions_order = dict(zip(STATES, range(3), strict=True))
        b = bounds[bounds.e2_valid]
        assert b.state_after.map(transitions_order).le(b.state_before.map(transitions_order)).all()
        write.append(info)
    a = pd.DataFrame(write)
    save(a, 'E3_Fee_Events.csv')
    if observations:
        save(pd.concat(observations, ignore_index=True), 'E3_Event_Card_Results.csv')
    return a


def recent_summary(strict, sensitivity, states, external, approved, base):
    collection = []
    details = []
    diagnostics = []
    core = strict[base.columns]
    for days in (90, 30, 180):
        window = rolling(core, states, days)
        for minimum in ([30, 10, 50] if days == 90 else [30]):
            recent = recent_frame(core, window, minimum)
            tag = f'PokeDATA_Strict_{days}d_min{minimum}'
            recent.insert(0, 'analysis', tag)
            details.append(recent)
            diagnostics.append(recent.groupby('pop_status').agg(rows=('Sample_ID', 'size'),
                               cards=('Sample_ID', 'nunique')).reset_index().assign(analysis=tag))
            collection.extend(dual(recent, tag))
            keys2 = recent[recent.e2_valid & strict.e2_valid]
            keys1 = recent[recent.e1_valid & strict.e1_valid]
            both = subset(strict, keys2)
            both['e1_valid'] = both.set_index(KEY).index.isin(keys1.set_index(KEY).index)
            paired = subset(recent, keys2)
            paired['e1_valid'] = paired.set_index(KEY).index.isin(keys1.set_index(KEY).index)
            collection.extend(dual(both, tag+'_common_cumulative'))
            collection.extend(dual(paired, tag+'_common_recent'))
            if days == 90 and minimum == 30:
                joined = both[KEY + ['state']].merge(paired[KEY + ['state']], on=KEY,
                                                      suffixes=('_cumulative', '_recent'))
                save(joined, 'E4_Primary_Within_Observation_Transitions.csv')

    external_diag = []
    pairs = []
    for mode, main in [('Strict', strict), ('Sensitivity', sensitivity)]:
        short = main[base.columns]
        for universe, match in approved.items():
            chosen = short.merge(match, on=IDS, validate='many_to_one')
            pdlevel = subset(main, chosen)
            chlevel = attach_levels(chosen, external, True)
            for days in (0, 90, 30, 180):
                label = f'External_{mode}_{universe}_{days}d'
                if days:
                    c_window = rolling(chosen, external, days, True)
                    p_window = rolling(chosen, states, days)
                    c = recent_frame(chosen, c_window, 30)
                    p = recent_frame(chosen, p_window, 30)
                else:
                    c, p = chlevel, pdlevel
                common = p.loc[p.e2_valid, KEY].merge(c.loc[c.e2_valid, KEY], on=KEY, validate='one_to_one')
                one, two = subset(p, common), subset(c, common)
                assert one[KEY].equals(two[KEY])
                if len(one):
                    compare = one[KEY + ['p9', 'p10', 'state', 'D']].merge(
                        two[KEY + ['p9', 'p10', 'state', 'D']], on=KEY, suffixes=('_PD', '_CH'))
                    pairs.append(compare.assign(analysis=label))
                for provider, frame in [('PokeDATA', one), ('CollectHolo', two)]:
                    collection.extend(dual(frame, label+'_common_'+provider))
                flag = c.groupby('pop_status').size().to_dict()
                external_diag.append({'analysis': label, 'mode': mode, 'universe': universe, 'days': days,
                                      'eligible_price_rows': len(chosen), 'individual_PD_valid': int(p.e2_valid.sum()),
                                      'individual_CH_valid': int(c.e2_valid.sum()), 'common_e2_rows': len(one),
                                      'common_cards': one.Sample_ID.nunique(),
                                      'common_months': one.date.dt.to_period('M').nunique(),
                                      'first_common': one.date.min(), 'last_common': one.date.max(),
                                      'state_agreement': (one.state.to_numpy() == two.state.to_numpy()).mean() if len(one) else np.nan,
                                      'mean_abs_p10_pp': 100*np.mean(np.abs(one.p10.to_numpy()-two.p10.to_numpy())) if len(one) else np.nan,
                                      **{f'CH_{k}': v for k, v in flag.items()}})
    save(pd.concat(details, ignore_index=True), 'E4_Recent_Card_Month.csv')
    save(pd.concat(diagnostics, ignore_index=True), 'E4_Filter_Flow.csv')
    save(pd.DataFrame(external_diag), 'E4_External_Feasibility.csv')
    if pairs:
        save(pd.concat(pairs, ignore_index=True), 'E4_External_Common_Results.csv')
    return collection


def e1e2_summaries(strict, sensitivity):
    output = dual(strict, 'Strict_full')
    output.extend(dual(strict[~strict.Sample_ID.isin(EXCLUDE)], 'Strict_exclude_identity9'))
    output.extend(dual(sensitivity, 'Sensitivity_full'))
    common = subset(sensitivity, strict[KEY])
    assert len(common) == len(strict)
    a = strict.merge(common, on=KEY, validate='one_to_one', suffixes=('_strict', '_sensitivity'))
    fee_same = np.allclose(a.official_fee_usd_strict, a.official_fee_usd_sensitivity, atol=EPS, rtol=0)
    assert fee_same
    for col in ('p9', 'p10', 'D', 'L', 'U'):
        assert np.allclose(a[col+'_strict'], a[col+'_sensitivity'], equal_nan=True, atol=EPS, rtol=0)
    output.extend(dual(common, 'Sensitivity_common_strict'))
    extras = sensitivity.merge(strict[KEY].assign(in_strict=True), how='left', on=KEY, validate='one_to_one')
    output.extend(dual(extras[extras.in_strict.isna()], 'Sensitivity_additional'))
    for key, g in strict.groupby(strict.date.dt.strftime('%Y-%m')):
        output.extend(dual(g, 'month_'+key))
    for key, g in strict.groupby(strict.date.dt.strftime('%Y')):
        output.extend(dual(g, 'year_'+key))
    contribution = []
    deletion = []
    for key in ('date', 'Sample_ID'):
        unit = 'month' if key == 'date' else 'card'
        for group, g in strict.groupby(key):
            contribution.append(stats(g, 'group', 'equal_card_month') |
                                {'unit': unit, 'value': group, 'price_rows': len(g)})
            d = strict.loc[strict[key].ne(group)]
            for out in dual(d, 'drop_'+unit):
                deletion.append(out | {'unit': unit, 'omitted': group})
    save(pd.DataFrame(contribution), 'E1_E2_Concentration.csv')
    save(pd.DataFrame(deletion), 'E1_E2_Leave_One_Out.csv')
    c = strict[strict.e1_valid].sort_values(['D', 'Sample_ID', 'date'])
    c = c.assign(obs_weight=1/len(c), card_weight=1/c.groupby('Sample_ID').date.transform('size')/c.Sample_ID.nunique())
    ec = c.groupby('D', sort=True)[['obs_weight','card_weight']].sum().cumsum().reset_index()
    save(ec.rename(columns={'obs_weight':'ecdf_equal_card_month','card_weight':'ecdf_equal_card'}),
         'E1_D_Experience_CDF.csv')
    return output


def check_decision(summary, e3):
    s = pd.DataFrame(summary)
    a = s.query("group == 'Strict_full' and weight == 'equal_card_month'").iloc[0]
    recent = s.query("group == 'PokeDATA_Strict_90d_min30_common_recent' and weight == 'equal_card_month'").iloc[0]
    cum = s.query("group == 'PokeDATA_Strict_90d_min30_common_cumulative' and weight == 'equal_card_month'").iloc[0]
    audit = {
        'E1_match_rate': a.e1_n/a.q_defined_n,
        'E2_match_rate': a.e2_n/(a.card_months-a.price_reversal),
        'E4_primary_balanced_n': recent.e2_n, 'E4_primary_balanced_cards': recent.e2_cards,
        'E4_primary_balanced_months': recent.e2_months,
        'E4_primary_balanced_share': recent.e2_n/a.e2_n,
        'E2_width_ge_1_share': a.width_ge_1_share,
        'E3_supported_all': int(e3.status.eq('supported').sum()),
        'E3_supported_value_bulk': int((e3.status.eq('supported') & e3.service.eq('Value Bulk')).sum()),
    }
    cols = [k+'_share' for k in STATES]
    identity = s.query("group == 'Strict_exclude_identity9' and weight == 'equal_card_month'").iloc[0]
    drops = pd.read_csv(ROOT/'E1_E2_Leave_One_Out.csv').query("unit == 'month' and weight == 'equal_card_month'")
    changes = (drops[cols] - a[cols].astype(float)).abs()
    audit.update(max_abs_state_share_recent_minus_cum=float((recent[cols]-cum[cols]).abs().max()),
                 max_abs_state_share_identity9=float((identity[cols]-a[cols]).abs().max()),
                 max_abs_state_share_leave_month=float(changes.max().max()))
    audit['main_feasibility'] = (min(audit['E1_match_rate'], audit['E2_match_rate']) >= .8 and
                                 min(a.e1_cards,a.e2_cards) >= 100 and min(a.e1_months,a.e2_months) >= 12)
    audit['E4_support'] = (audit['E4_primary_balanced_share'] >= .5 and
                           recent.e2_cards >= 75 and recent.e2_months >= 8)
    audit['state_stability'] = max(audit[k] for k in ('max_abs_state_share_recent_minus_cum',
                                'max_abs_state_share_identity9', 'max_abs_state_share_leave_month')) <= .10
    support = audit['main_feasibility'] and audit['E2_width_ge_1_share'] >= .20
    go = support and audit['E4_support'] and audit['state_stability'] and audit['E3_supported_value_bulk'] >= 2
    audit['decision'] = 'GO' if go else 'LIMITED GO' if support else 'NO-GO'
    return audit


def run():
    print('Python', platform.python_version(), 'pandas', pd.__version__, 'numpy', np.__version__, flush=True)
    files = prepare_inputs(parameters())
    seal = freeze_check(files)
    before = records(files)
    save(before, 'Input_SHA256.csv')
    manifest = read(files['manifest'])[IDS + ['Card_Title', 'Category', 'Language', 'Pair_ID']]
    assert len(manifest) == 200 and manifest.Sample_ID.is_unique and manifest.PSA_Spec_ID.is_unique
    monthly = prepare_monthly(files, manifest)
    fees = read(files['fee_panel']).query("anchor == 'month_end'").copy()
    fees['date'] = date(fees.date)
    common = common_value_bulk(files, monthly, fees)
    base = {k: base_prices(v) for k, v in common.items()}
    reproductions = reproduce(base['Strict'], files['reference'])
    states, pop_audit = population(files, manifest)
    all_levels = levels(monthly, states)
    old = monthly.merge(all_levels, on=KEY, validate='one_to_one')
    for new, legacy in [('total','total_pop'), ('pop9','psa_9_pop'), ('pop10','psa_10_pop')]:
        assert np.allclose(old[new], old[legacy], atol=0, rtol=0, equal_nan=True)
    assert (old.pop_date.eq(old.pop_event_utc) | (old.pop_date.isna() & old.pop_event_utc.isna())).all()
    pop_audit['monthly_total_and_grades_match_frozen_no_future'] = True
    frames = {mode: analyze_levels(b.merge(all_levels, on=KEY, validate='one_to_one')) for mode, b in base.items()}
    strict, sensitivity = frames['Strict'], frames['Sensitivity']
    for mode, d in frames.items():
        save(d, f'E1_E2_{mode}_Card_Month.csv')
    ea = e1e2_summaries(strict, sensitivity)
    print('Baseline reproduction and E1/E2 identities verified.', flush=True)
    e3 = e3_analysis(files, monthly, fees, all_levels)
    print('E3 official fee increases screened:', len(e3), flush=True)
    ch, approved, ch_audit = ch_source(files, manifest)
    ec = recent_summary(strict, sensitivity, states, ch, approved, base['Strict'])
    summary = ea + ec
    save(pd.DataFrame(summary), 'E_All_Summaries.csv')
    decision = check_decision(summary, e3)
    write_json({'protocol_sha256': seal, 'baseline': reproductions, 'population': pop_audit,
                'collectholo': ch_audit, 'decision': decision}, 'Validation_Facts.json')
    after = records(files)
    assert after.equals(before), 'Input files changed'
    print('Input SHA-256 verified unchanged:', len(before), 'files', flush=True)
    print('E1–E4 complete', decision['decision'], flush=True)


if __name__ == '__main__':
    run()
