"""Check deterministic analysis outputs against the frozen source and an optional replay."""
import argparse
import csv
from hashlib import file_digest
import json
from pathlib import Path
import re
from zipfile import ZipFile

from docx import Document
import numpy as np
import pandas as pd
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay', type=Path)
    a = parser.parse_args()
    out = ROOT / 'results'
    frozen = json.loads((ROOT / 'C_Analysis_Freeze.json').read_text())
    assert sha(ROOT / 'C_Analysis_Protocol_Frozen.md') == frozen['protocol_sha256']
    assert sha(ROOT / 'code/analyze.py') == frozen['analysis_code_sha256']
    paths = {}
    with (out / 'Input_Integrity.csv').open(encoding='utf-8-sig') as f:
        for rec in csv.DictReader(f):
            role, path = rec['input_role'], Path(rec['path'])
            assert sha(path) == rec['sha256_before'] == rec['sha256_after'] == frozen['input_sha256_by_role'][role]
            paths[role] = path
    assert set(paths) == set(frozen['input_sha256_by_role'])
    base = pd.read_csv(paths['prior_common_rows'], dtype={'PSA_Spec_ID': str})
    margin9 = base.grade_price_9 - base.raw_price - base.official_fee_usd
    margin10 = base.grade_price_10 - base.raw_price - base.official_fee_usd
    base['u9'] = margin9.lt(-1e-8).astype(int)
    base['u10'] = margin10.lt(-1e-8).astype(int)
    base['delta'] = base.u9 - base.u10
    valid = base.grade_price_10.gt(base.grade_price_9) & base.u9.eq(1) & base.u10.eq(0)
    saved = base.break_even_min_psa10_probability
    assert saved.notna().eq(valid).all()
    assert np.allclose(saved[valid], -margin9[valid] / (base.grade_price_10[valid] - base.grade_price_9[valid]))
    assert (base.u9.sum(), base.u10.sum(), valid.sum()) == (1631, 102, 1551)

    g = pd.read_csv(out / 'Group_Coverage.csv')
    p = pd.read_csv(out / 'Paired_Coverage.csv')
    month = pd.read_csv(out / 'Leave_One_Month_Out.csv')
    audit = pd.read_csv(out / 'Pair_Month_Audit.csv', dtype={'PSA_Spec_ID_EN': str, 'PSA_Spec_ID_JP': str})
    assert (len(audit), audit.Pair_ID.nunique(), audit.month.nunique()) == (819, 68, 13)
    for label in ('EN', 'JP'):
        ids = ['Sample_ID', 'PSA_Spec_ID', 'month']
        matching = audit[[f'Sample_ID_{label}', f'PSA_Spec_ID_{label}', 'month']].set_axis(ids, axis=1)
        checked = matching.merge(base[ids + ['u9','u10','break_even_min_psa10_probability']], on=ids,
                                 validate='one_to_one', sort=False)
        assert len(checked) == len(audit)
        for grade in (9, 10):
            assert checked[f'u{grade}'].eq(audit[f'short_{grade}_{label}']).all()
        np.testing.assert_allclose(checked.break_even_min_psa10_probability, audit[f'qstar_{label}'],
                                   equal_nan=True, atol=1e-10)
    check_gap = audit.short_9_EN - audit.short_10_EN - audit.short_9_JP + audit.short_10_JP
    assert check_gap.eq(audit.diff_gap).all()
    for name, rows in [('All', base), ('General', base[base.Category.eq('General')]),
                       ('Promo', base[base.Category.eq('Promo')]), ('EN', base[base.Language.eq('EN')]),
                       ('JP', base[base.Language.eq('JP')])]:
        expected = 100 * np.array([rows.delta.mean(), rows.groupby('Sample_ID').delta.mean().mean()])
        actual = g[(g.group.eq(name)) & g.metric.eq('gap')].estimate.to_numpy()
        np.testing.assert_allclose(actual, expected)
    for w in ('observation', 'unit_equal'):
        average = lambda rows: (rows.diff_gap.mean() if w == 'observation'
                                else rows.groupby('Pair_ID').diff_gap.mean().mean()) * 100
        actual, = p.loc[p.weight.eq(w) & p.metric.eq('diff_gap'), 'estimate']
        assert np.isclose(actual, average(audit))
        for r in month[month.weight.eq(w) & month.group.eq('Paired') & month.metric.eq('diff_gap')].itertuples():
            assert np.isclose(r.estimate, average(audit[audit.month.ne(r.excluded_month)]))
    for table in (g, p):
        assert table.lower.le(table.upper).all()
    if a.replay:
        names = sorted(p.name for p in out.glob('*.csv') if p.name != 'Manuscript_Table.csv') + ['Validation.json']
        assert all(sha(out / name) == sha(a.replay / name) for name in names)
        print(f'PASS: byte-identical independent replay for {len(names)} core outputs.')
    for md in ROOT.glob('*.md'):
        for target in re.findall(r'\]\(([^)]+)\)', md.read_text()):
            if not target.startswith(('https:', 'http:')):
                assert (md.parent / target.strip('<>')).exists(), (md, target)
    word = ROOT / 'Pokemon_C_Heterogeneity_Analysis_KO.docx'
    with ZipFile(word) as z:
        assert z.testzip() is None
    assert len(Document(word).tables) == 4
    pdf = PdfReader(ROOT / 'Pokemon_C_Heterogeneity_Analysis_KO.pdf')
    assert len(pdf.pages) == 3 and all(len(p.extract_text()) > 250 for p in pdf.pages)
    print(f'PASS: {len(paths)} frozen input hashes, independent grade and q* data checks, weights and all paired month omissions.')
    print('PASS: Word package, tables, report links and three nonempty PDF pages.')
    print('The retained pandas FutureWarning concerns comparison of equivalent null representations. Independent checks verify the validity mask and values.')


if __name__ == '__main__':
    main()
