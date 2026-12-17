"""Reproduce the frozen E cost sensitivity from the existing E package."""
import argparse
from collections import Counter, defaultdict
from html import escape
import csv
from decimal import Decimal
import hashlib
import math
from pathlib import Path
import platform

ROOT = Path(__file__).resolve().parent
AMENDMENT = 'E_Cost_Sensitivity_Amendment_Frozen.md'
SEAL = 'E_Cost_Sensitivity_Amendment.sha256'
RATES = (0, 5, 10, 15)
STATES = ('shortfall', 'indeterminate', 'covers')
EPS = Decimal('1e-8')
KEY = ('Sample_ID', 'PSA_Spec_ID', 'date')
FULL = 'E2_full_cumulative'
CUM = 'E4_matched_cumulative'
REC = 'E4_matched_recent90'
THREE = (FULL, CUM, REC)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def read(path):
    with path.open(newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with (ROOT / name).open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def key(row):
    return tuple(row[k] for k in KEY)


def index(frame):
    by_key = {key(r): r for r in frame}
    assert len(by_key) == len(frame), 'Duplicate card-month key'
    return by_key


def verify_sources(parent):
    before = {}
    for line in (parent / 'SHA256SUMS.txt').read_text().splitlines():
        value, name = line.split('  ', 1)
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        p = parent / name
        assert sha(p) == value, f'E output hash mismatch: {name}'
        before[p] = value
    raw = read(parent / 'Input_SHA256.csv')
    assert len(raw) == 219
    for row in raw:
        p = Path(row['path'])
        assert p.stat().st_size == int(row['bytes']) and sha(p) == row['sha256'], p
        before[p] = row['sha256']
    before[parent / 'SHA256SUMS.txt'] = sha(parent / 'SHA256SUMS.txt')
    return before, len(raw)


def panels(parent):
    full = index([r for r in read(parent/'E1_E2_Strict_Card_Month.csv') if r['e2_valid']=='True'])
    r90 = index([r for r in read(parent/'E4_Recent_Card_Month.csv')
                 if r['analysis']=='PokeDATA_Strict_90d_min30' and r['e2_valid']=='True'])
    link = index(read(parent/'E4_Primary_Within_Observation_Transitions.csv'))
    assert set(link) == set(full) & set(r90)
    sets = {FULL: list(full.values()), CUM: [full[k] for k in link],
            REC: [r90[k] for k in link]}
    for name, data in sets.items():
        target = (1930, 169) if name == FULL else (1399, 151)
        assert (len(data), len({r['Sample_ID'] for r in data})) == target
    for k,l in link.items():
        c, r = full[k], r90[k]
        for v in ('price9','price10','raw_price','official_fee_usd','fee_source_record_id'):
            assert c[v] == r[v], (k,v)
        assert c['state']==l['state_cumulative'] and r['state']==l['state_recent']
        assert r['window_status']=='valid' and r['pop_status']=='valid'
        assert Decimal(r['negative_update_dates'])==0 and Decimal(r['total'])>=30
    return sets


def observations(panels_in):
    out = []
    base = {}
    for name, rows in panels_in.items():
        counts = Counter(r['Sample_ID'] for r in rows)
        for r in rows:
            p9,p10 = (Decimal(r[c]) for c in ('p9','p10'))
            price9,price10,raw,fee = (Decimal(r[c]) for c in ('price9','price10','raw_price','official_fee_usd'))
            assert 0 <= p9 <= 1 and 0 <= p10 <= 1 and p9+p10 <= 1+EPS
            assert price10 >= price9 > 0 and raw > 0 and fee > 0 and r['pop_date'] <= r['date']+' 00:00:00'
            cost = raw+fee
            gross_low = p10*price10+p9*price9
            gross_high = p10*price10+(1-p10)*price9
            prior = None
            for s in RATES:
                multiplier = 1-Decimal(s)/100
                low = multiplier*gross_low-cost
                high = multiplier*gross_high-cost
                assert low <= high+EPS
                state = 'shortfall' if high < -EPS else 'covers' if low >= -EPS else 'indeterminate'
                if prior:
                    pl, pu, ps = prior
                    assert low <= pl+EPS and high <= pu+EPS and STATES.index(state) <= STATES.index(ps)
                else:
                    assert state == r['state'], (name,key(r),state,r['state'])
                    assert abs(low-Decimal(r['L']))<=EPS and abs(high-Decimal(r['U']))<=EPS
                    base[(name,key(r))] = state
                prior = low, high, state
                out.append(dict(panel=name, **{c:r[c] for c in KEY}, selling_deduction_pct=s,
                                baseline_state=base[(name,key(r))], state=state, L_usd=low,U_usd=high,
                                raw_usd=raw, fee_usd=fee, p9=p9,p10=p10, psa9_usd=price9, psa10_usd=price10,
                                pop_state_at_utc=r['pop_date'], pop_window_start_at_utc=r.get('pop_start_date',''),
                                weight_card_month=1/len(rows), weight_card=1/len(counts)/counts[r['Sample_ID']]))
    for panel, expected in [(FULL,(179,69,1682)),(CUM,(105,40,1254)),(REC,(160,101,1138))]:
        n = Counter(r['state'] for r in out if r['panel']==panel and r['selling_deduction_pct']==0)
        assert tuple(n[s] for s in STATES)==expected
    return out


def summaries(obs):
    groups = defaultdict(list)
    for r in obs:
        groups[r['panel'],r['selling_deduction_pct']].append(r)
    summary, transitions = [], []
    for (sample,rate), rows in groups.items():
        assert set(map(key, rows))==set(map(key, groups[sample,0]))
        assert len(rows) == (1930 if sample==FULL else 1399)
        for weighting in ('card_month','card'):
            c = f'weight_{weighting}'
            assert math.isclose(sum(r[c] for r in rows),1,abs_tol=1e-12)
            for st in STATES:
                end = [r for r in rows if r['state']==st]
                start = [r for r in rows if r['baseline_state']==st]
                share = 100*math.fsum(r[c] for r in end)
                b = 100*math.fsum(r[c] for r in start)
                summary.append(dict(panel=sample,selling_deduction_pct=rate,weighting=weighting,state=st,
                                    rows=len(rows),cards=len({r['Sample_ID'] for r in rows}),state_rows=len(end),
                                    state_cards=len({r['Sample_ID'] for r in end}),share_pct=share,
                                    baseline_share_pct=b,change_from_zero_pp=share-b))
                for dest in STATES:
                    cell = [r for r in start if r['state']==dest]
                    weight = 100*math.fsum(r[c] for r in cell)
                    transitions.append(dict(panel=sample,selling_deduction_pct=rate,weighting=weighting,
                                            baseline_state=st,scenario_state=dest,rows=len(rows),
                                            baseline_state_rows=len(start),transition_rows=len(cell),
                                            transition_pct_full=weight,
                                            transition_pct_within_baseline=100*weight/b if b else ''))
            for source, column in ((summary,'state_rows'),(transitions,'transition_rows')):
                r = [x for x in source if x['panel']==sample and x['selling_deduction_pct']==rate and x['weighting']==weighting]
                assert sum(x[column] for x in r)==len(rows)
            t = [r for r in transitions if r['panel']==sample and r['selling_deduction_pct']==rate and r['weighting']==weighting]
            assert all(not r['transition_rows'] or STATES.index(r['scenario_state'])<=STATES.index(r['baseline_state']) for r in t)
    ss = {(r['panel'],r['selling_deduction_pct'],r['weighting'],r['state']):r for r in summary}
    comparison = []
    for s in RATES:
        for w in ('card_month','card'):
            for st in STATES:
                a,b = (ss[k,s,w,st] for k in (CUM,REC))
                a0,b0 = (ss[k,0,w,st] for k in (CUM,REC))
                comparison.append(dict(selling_deduction_pct=s,weighting=w,state=st,rows=a['rows'],cards=a['cards'],
                                       cumulative_state_rows=a['state_rows'],recent90_state_rows=b['state_rows'],
                                       cumulative_share_pct=a['share_pct'],recent90_share_pct=b['share_pct'],
                                       recent90_minus_cumulative_pp=b['share_pct']-a['share_pct'],
                                       cumulative_change_from_zero_pp=a['change_from_zero_pp'],
                                       recent90_change_from_zero_pp=b['change_from_zero_pp'],
                                       gap_change_from_zero_pp=(b['share_pct']-a['share_pct'])-(b0['share_pct']-a0['share_pct'])))
    return summary, transitions, comparison,ss


def exhibits(ss,font_regular,font_bold):
    labels = {FULL:'E2 full sample, cumulative POP',CUM:'E4 matched sample, cumulative POP',REC:'E4 matched sample, recent 90-day POP'}
    cols = ['Sample and grade distribution','Deduction','Card-months','Lower bound covers, %',
            'Upper bound falls short, %','Indeterminate, %','Cover change, pp']
    html = ['<table style="font-family: Times New Roman, Times, serif; color: #000; border-collapse: collapse; border-top: 1.5px solid #000; border-bottom: 1.5px solid #000;">']
    html.extend(['<thead><tr>'] + [
        f'<th scope="col" style="padding: 4px 8px; border-bottom: 1px solid #000;">{escape(col)}</th>'
        for col in cols] + ['</tr></thead>', '<tbody>'])
    for name in THREE:
        for rate in RATES:
            a,b,c = [ss[name,rate,'card_month',s] for s in ('covers','shortfall','indeterminate')]
            values = [labels[name], f'{rate}%', f"{a['rows']:,}", f"{a['share_pct']:.2f}",
                      f"{b['share_pct']:.2f}", f"{c['share_pct']:.2f}", f"{a['change_from_zero_pp']:.2f}"]
            cells = [f'<td style="padding: 3px 8px; text-align: {"left" if i == 0 else "right"};">{escape(value)}</td>'
                     for i,value in enumerate(values)]
            html.append('<tr>' + ''.join(cells) + '</tr>')
    html.append('</tbody></table>')
    note = (
        '*Notes.* Value Bulk grading fees, the Raw benchmark, graded prices, and sample membership are fixed across deductions. '
        'The upper and lower bounds assign unobserved grades below PSA 9, respectively, the PSA 9 value and a zero value before deducting a proportional selling cost. '
        'The hypothetical deduction applies to graded-sale proceeds. Rates are equal card-month shares. '
        'The full E2 sample contains 169 variants. The matched E4 comparison uses the same 151 variants and 1,399 card-months under both POP measures. '
        'POP measures use historical completed grades. Shipping, insurance, membership, upcharges and time costs are outside the benchmark.'
    )
    (ROOT/'Table_E_Cost_Sensitivity.md').write_text(
        '# Table E. Conditional fee coverage under selling deductions\n\n'
        + '\n'.join(html)+'\n\n'+note+'\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from matplotlib.ticker import PercentFormatter
    for font in (font_regular,font_bold):
        font_manager.fontManager.addfont(font)
    family = font_manager.FontProperties(fname=font_regular).get_name()
    assert family=='Times New Roman'
    plt.rcParams.update({'font.family':family,'font.size':11,'axes.spines.top':False,'axes.spines.right':False})
    fig,(ax1,ax2) = plt.subplots(1,2,figsize=(8.2,4.45),gridspec_kw={'wspace':.27})
    series = [(FULL,'o','-','0'),(CUM,'s','--','.25'),(REC,'^',':','0')]
    for ax,state,title in [(ax1,'covers','A. Lower bound covers'),(ax2,'shortfall','B. Upper bound falls short')]:
        for name,mark,style,tone in series:
            values = [ss[name,r,'card_month',state]['share_pct'] for r in RATES]
            ax.plot(RATES,values,marker=mark,linestyle=style,color=tone,markerfacecolor='white',
                    markeredgewidth=1.0,linewidth=1.45,markersize=6,label=labels[name])
        ax.set_title(title,loc='left',fontweight='bold')
        ax.set_xticks(RATES, [f'{s}%' for s in RATES])
        ax.yaxis.set_major_formatter(PercentFormatter(100,decimals=0))
        ax.set_ylabel('Share of card-months')
        ax.grid(axis='y',color='.87',linewidth=.6)
        ax.set_axisbelow(True)
    ax1.set_ylim(0,100)
    ax2.set_ylim(0,100)
    fig.supxlabel('Hypothetical deduction from graded-sale proceeds',y=.187)
    handles,labels_ = ax1.get_legend_handles_labels()
    fig.legend(handles,labels_,loc='lower center',bbox_to_anchor=(.515,.006),ncol=1,
               frameon=False,labelspacing=.35,handlelength=3)
    fig.subplots_adjust(bottom=.31,top=.89,left=.10,right=.97)
    fig.savefig(ROOT/'Figure_E_Cost_Sensitivity.png',dpi=350,facecolor='white')
    plt.close(fig)
    print(f'English figure rendered in {family}, matplotlib {matplotlib.__version__}')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--parent', type=Path, required=True, help='Original validated E_Final_Analysis folder')
    ap.add_argument('--regular-font',type=Path,default=Path('/System/Library/Fonts/Supplemental/Times New Roman.ttf'))
    ap.add_argument('--bold-font',type=Path,default=Path('/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf'))
    args = ap.parse_args()
    seal = sha(ROOT / AMENDMENT)
    assert seal == (ROOT / SEAL).read_text().split()[0]
    print(f'Python {platform.python_version()}, verified amendment SHA-256 {seal}')
    before, n_raw = verify_sources(args.parent)
    print(f'Before execution: {len(before)} files verified including the old manifest and {n_raw} earlier inputs')
    obs = observations(panels(args.parent))
    assert len(obs) == 18912
    s,t,ch,m = summaries(obs)
    assert len(s)==72 and len(t)==216 and len(ch)==24
    write('E_Cost_Sensitivity_Card_Month.csv',obs)
    write('E_Cost_Sensitivity_Summary.csv',s)
    write('E_Cost_Sensitivity_Transitions.csv',t)
    write('E_Cost_Sensitivity_Recent90_Comparison.csv',ch)
    exhibits(m,args.regular_font,args.bold_font)
    after,_ = verify_sources(args.parent)
    assert before==after and sha(ROOT/AMENDMENT)==seal
    print(f'After execution: same {len(after)} input and original-output file hashes')
    print('PASS: baseline states, original bounds, all 12 cells of scenario support, constant denominators, '
          'monotone bounds and states, weighting, and transition reconciliation')


if __name__=='__main__':
    main()
