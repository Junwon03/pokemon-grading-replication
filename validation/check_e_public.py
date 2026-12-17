"""Check the frozen public E outputs without accessing original prices or POP."""
from collections import Counter
import csv
from decimal import Decimal, ROUND_HALF_UP
from hashlib import file_digest
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E = 'results/follow_up_E/'
COST = 'results/cost_sensitivity/'
DERIVED = 'data_public/derived_data/follow_up_E/'
BANNED = {'price10','price9','raw_price','pop_event_utc','total_pop','psa_9_pop','psa_10_pop',
          'total','pop9','pop10','pop_date','pop_start_date','raw_usd','psa9_usd','psa10_usd',
          'pop_state_at_utc','pop_window_start_at_utc'}


def read(rel):
    with (ROOT/rel).open(newline='', encoding='utf-8-sig') as src:
        return list(csv.DictReader(src))


def decimal(n):
    return Decimal(n)


def shown(n):
    return decimal(n).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)


def digest(rel):
    with (ROOT/rel).open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def verify():
    seals = [('follow_up_E','E_Protocol_Freeze.sha256'),('cost_sensitivity','E_Cost_Sensitivity_Amendment.sha256')]
    for group, filename in seals:
        base = f'protocols/{group}/'
        value, name = (ROOT/(base+filename)).read_text().split()
        assert digest(base+name) == value
    facts=json.loads((ROOT/'validation/follow_up_E/Validation_Facts.json').read_text())
    assert facts['decision']['decision']=='LIMITED GO'
    strict=read(DERIVED+'E1_E2_Strict_Card_Month.csv')
    assert len(strict)==1982 and len({r['Sample_ID'] for r in strict})==170
    assert sum(r['e1_valid']=='True' for r in strict)==1551
    assert sum(r['e2_valid']=='True' for r in strict)==1930
    fee=read(E+'E3_Fee_Events.csv')
    supported=[r for r in fee if int(r['comparison_cards'] or 0)>0]
    assert len(fee)==22 and len(supported)==3 and {r['event_date'] for r in supported}=={'2026-02-10'}
    assert {r['comparison_cards'] for r in supported}=={'142'}
    transitions=read(E+'E4_Primary_Within_Observation_Transitions.csv')
    assert len(transitions)==1399 and len({r['Sample_ID'] for r in transitions})==151
    assert len(read(E+'E4_External_Feasibility.csv'))>0
    assert len(read(E+'E4_Filter_Flow.csv'))>0
    cdf=read(E+'E1_D_Experience_CDF.csv')
    assert len(cdf)>0
    for k in ('ecdf_equal_card_month','ecdf_equal_card'):
        series=[decimal(r[k]) for r in cdf]
        assert series==sorted(series) and series[-1]==1
    for folder in ('follow_up_E','cost_sensitivity'):
        for f in (ROOT/'data_public/derived_data'/folder).glob('*.csv'):
            with f.open(encoding='utf-8-sig',newline='') as src:
                assert not (BANNED & set(next(csv.reader(src)))), f.name
    summary=read(COST+'E_Cost_Sensitivity_Summary.csv')
    cs={(r['panel'],r['weighting'],r['selling_deduction_pct'],r['state']):r for r in summary}
    assert len(cs)==len(summary)==72
    targets={'E2_full_cumulative':(1930,169,'87.15','74.30'),
             'E4_matched_cumulative':(1399,151,'89.64','76.48'),
             'E4_matched_recent90':(1399,151,'81.34','62.97')}
    rows=read('data_public/derived_data/cost_sensitivity/E_Cost_Sensitivity_Card_Month.csv')
    states=Counter()
    for row in rows:
        assert decimal(row['L_usd'])<=decimal(row['U_usd'])+Decimal('1e-8')
        states[row['panel'],row['selling_deduction_pct'],row['state']]+=1
    for label,(n,c,start,end) in targets.items():
        for rate in ('0','5','10','15'):
            for weighting in ('card_month','card'):
                group=[cs[label,weighting,rate,s] for s in ('covers','shortfall','indeterminate')]
                assert {(int(r['rows']),int(r['cards'])) for r in group}=={(n,c)}
                assert sum(int(r['state_rows']) for r in group)==n
                assert abs(sum(decimal(r['share_pct']) for r in group)-100)<Decimal('1e-9')
                assert all(states[label,rate,r['state']]==int(r['state_rows']) for r in group)
        assert shown(cs[label,'card_month','0','covers']['share_pct'])==decimal(start)
        assert shown(cs[label,'card_month','15','covers']['share_pct'])==decimal(end)
    assert len(read(COST+'E_Cost_Sensitivity_Transitions.csv'))==216
    ids={r['Result_ID']:r for r in read('manuscript_exhibits/Manuscript_Core_Results.csv')}
    numeric=read('manuscript_exhibits/Manuscript_Number_Map_v3.csv')
    verified=set()
    for row in numeric:
        assert row['Result_ID'] in ids and row['Exact_Value']==ids[row['Result_ID']]['Exact_Value']
        if row['Source_File']!='NA' and row['Source_File'] not in verified:
            assert digest(row['Source_File'])==row['Public_Source_SHA256']
            verified.add(row['Source_File'])
    s75={r['Planned_Display_Value'] for r in numeric if r['Planned_Section']=='SI S7.5'}
    assert s75=={'1,829','87.04%','9.24%','3.72%','86.62%','87.59%','87.06%','87.74%'}
    t28=(ROOT/'manuscript_exhibits/tables/Table_S28.csv').read_text()
    assert all(val+'%' in t28 for tpl in targets.values() for val in tpl[2:])
    assert digest('manuscript_exhibits/figures/Figure_S4.png')==digest('manuscript_exhibits/cost_sensitivity/Figure_E_Cost_Sensitivity.png')
    print(f'PASS: E1–E4, {len(rows):,} saved scenario observations, seals and SSRN v3 crosswalk.')


if __name__=='__main__':
    verify()
