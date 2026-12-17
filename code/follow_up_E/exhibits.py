"""Build English manuscript candidates from sealed aggregate CSV outputs."""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, MultipleLocator
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'manuscript_candidates'
OUT.mkdir(exist_ok=True)
data = pd.read_csv(ROOT / 'E_All_Summaries.csv').set_index(['group','weight'])
ec = pd.read_csv(ROOT / 'E1_D_Experience_CDF.csv')
events = pd.read_csv(ROOT / 'E3_Fee_Events.csv')
cols = ['shortfall', 'indeterminate', 'covers']


def fmt(n, digits=2):
    return '—' if pd.isna(n) else f'{n:.{digits}f}'


def pct(n):
    return fmt(100*n)


def pct_pp(n):
    return fmt(100*n)


table = []
for label, group, weighting in [
        ('Cumulative POP', 'Strict_full', 'equal_card_month'),
        ('Cumulative POP', 'Strict_full', 'equal_card'),
        ('Cumulative POP, matched to 90-day support', 'PokeDATA_Strict_90d_min30_common_cumulative', 'equal_card_month'),
        ('90-day POP increments, matched', 'PokeDATA_Strict_90d_min30_common_recent', 'equal_card_month')]:
    z = data.loc[(group, weighting)]
    table.append({'Population measure': label,
                  'Weighting': 'Card-month' if weighting == 'equal_card_month' else 'Card',
                  'Card-months': int(z.e2_n), 'Cards': int(z.e2_cards),
                  'Upper bound below zero (%)': pct(z.shortfall_share),
                  'Indeterminate (%)': pct(z.indeterminate_share),
                  'Lower bound at least zero (%)': pct(z.covers_share),
                  'Median interval width (USD)': fmt(z.width_p50)})
table = pd.DataFrame(table)
table.to_csv(OUT/'Table_E1_Conditional_Fee_Coverage.csv', index=False)
header = list(table)
lines = ['| ' + ' | '.join(header) + ' |', '| ' + ' | '.join(['---','---']+['---:']*(len(header)-2))+' |']
lines.extend('| ' + ' | '.join(map(str,row))+' |' for row in table.itertuples(index=False,name=None))
preview = """# Table E1. Conditional grading-cost coverage by population measure

""" + '\n'.join(lines) + """

*Notes.* The starting sample contains 1,982 month-end observations for 170 Pokémon card variants with positive Raw, PSA 9 and PSA 10 prices and common analytical eligibility for PSA’s verified Value Bulk fee. The table permits bounds where PSA 10 is priced at or above PSA 9 and complete numeric-grade counts are available. The lower bound values grades below PSA 9 at zero. The upper bound values them at the PSA 9 price. The latest eligible POP observation is as of the price anchor in UTC. Recent-share rows use the same card-months, at least 30 net numeric additions over 90 days, complete endpoints, and zero downward grade updates within the window. Card weights give each variant equal mass across its available months. Display values can differ from sale prices. Shipping, selling fees, membership costs, processing time and upcharges are outside the benchmark. These historical recorded distributions provide conditional scenarios for completed grades.
"""
(OUT/'Table_E1_Conditional_Fee_Coverage.md').write_text(preview)

hikes = events.query("status == 'supported'").copy()
fee_table = pd.DataFrame({
    'Service': hikes.service, 'Effective date': hikes.event_date,
    'Old fee (USD)': hikes.old_fee.map(fmt), 'New fee (USD)': hikes.new_fee.map(fmt),
    'Common comparison cards': hikes.comparison_cards.astype(int),
    'Median q* change (pp)': hikes.q_change_pp_median.map(fmt),
    'Cover to indeterminate (%)': hikes.covers_to_indeterminate_rate.map(pct),
    'Indeterminate to shortfall (%)': hikes.indeterminate_to_shortfall_rate.map(pct),
    'Cover to shortfall (%)': hikes.covers_to_shortfall_rate.map(pct),
    'Newly below q* (%)': hikes.becomes_p10_short_rate.map(pct),
})
fee_table.to_csv(OUT/'Table_E2_Fee_Only_Scenarios.csv', index=False)
headers = list(fee_table)
fee_lines = ['| ' + ' | '.join(headers)+' |',
             '| ' + ' | '.join(['---','---']+['---:']*(len(headers)-2))+' |']
fee_lines.extend('| '+' | '.join(map(str,row))+' |' for row in fee_table.itertuples(index=False,name=None))
(OUT/'Table_E2_Fee_Only_Scenarios.md').write_text(
    '# Table E2. Mechanical changes in coverage under verified fee increases\n\n'
    + '\n'.join(fee_lines) + '\n\n'
    + '*Notes.* Raw, PSA 9 and PSA 10 prices and numeric-grade distributions are held at the preceding calendar month end. '
      'Both graded prices must satisfy the service’s documented value range under both fee schedules. '
      'Transition rates use the full common comparison sample. Newly below q* uses observations with a positive grade-price spread. '
      'The algebraic change in q* is shown before truncation. These scenarios isolate the arithmetic of the posted fee.\n')

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.fonttype':'none',
                     'axes.spines.top':False,'axes.spines.right':False})
fig, ax = plt.subplots(figsize=(7, 4.05), layout='constrained')
x = pd.concat([pd.Series([-100]), 100*ec.D, pd.Series([100])], ignore_index=True)
for col, label, color, linestyle in [('ecdf_equal_card_month','Equal card-month weight','#205573','-'),
                                    ('ecdf_equal_card','Equal card weight','#ac6233','--')]:
    y = pd.concat([pd.Series([0]), ec[col], pd.Series([1])], ignore_index=True)
    ax.step(x, y, where='post', label=label, color=color, linewidth=2, linestyle=linestyle)
ax.axvline(0, color='#686868', linewidth=1, alpha=.85)
ax.axhline(.5, color='#bbbbbb', linestyle=':', linewidth=.85, zorder=-1)
ax.set_xlim(-100,100)
ax.set_ylim(0,1.02)
ax.xaxis.set_major_locator(MultipleLocator(25))
ax.yaxis.set_major_locator(MultipleLocator(.25))
ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
ax.set_xlabel('Break-even PSA 10 probability minus observed PSA 10 share (pp)')
ax.set_ylabel('Cumulative share of observations')
ax.set_title('Break-even gap in the Strict Value Bulk sample', loc='left', fontweight='bold')
ax.legend(loc='lower right', frameon=False)
fig.savefig(OUT/'Figure_E1_Break_Even_Gap_ECDF.svg', bbox_inches='tight')
fig.savefig(OUT/'Figure_E1_Break_Even_Gap_ECDF.png', dpi=320, bbox_inches='tight')
plt.close(fig)

n = int(data.loc[('Strict_full','equal_card_month')].e1_n)
(OUT/'Figure_E1_Caption.md').write_text(
    '# Figure E1. Distribution of the break-even gap\n\n'
    f'The figure plots the empirical cumulative distribution of q* minus the historical PSA 10 share for {n:,} '
    'eligible Strict Value Bulk card-months with a defined conditional threshold and positive numeric-grade population. '
    'The vertical line marks parity. A positive gap implies that even the upper bound on conditional net value is below zero. '
    'The PSA 10 share describes completed grades in a historical population series.\n')
print('English figures and tables generated from aggregate CSVs')
