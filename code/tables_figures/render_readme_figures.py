"""Render the English README figures from saved aggregate results."""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use('Agg')

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import PercentFormatter


ROOT = Path(__file__).resolve().parents[2]
COVERAGE = 'results/heterogeneity/c_final/manuscript_table.csv'
DRAWDOWN = 'results/approach_events/event_heterogeneity/drawdown_distribution.csv'
PAIRED = 'results/heterogeneity/c_final/paired_coverage.csv'


def read_results(path):
    with (ROOT / path).open(encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))



def fee_coverage_figure(out):
    overall, = [row for row in read_results(COVERAGE)
                if row['panel'] == 'A' and row['group'] == '전체']
    labels = ('Below benchmark', 'At or above benchmark')
    colors = ('#24475E', '#DDE7ED')
    fig, ax = plt.subplots(figsize=(9.4, 3.4))
    fig.subplots_adjust(left=.13, right=.96, bottom=.23, top=.74)
    grades = (10, 9)
    for position, grade in enumerate(grades):
        below = float(overall[f'obs_psa{grade}'])
        if not 0 <= below <= 100:
            raise ValueError(f'Invalid fee non-coverage share for PSA {grade}.')
        left = 0
        for share, color, inside_color in zip((below, 100 - below), colors,
                                              ('white', '#172731'), strict=True):
            ax.barh(position, share, left=left, height=.48, color=color,
                    edgecolor='white', linewidth=1.2)
            center = left + share / 2
            label = f'{share:.2f}%'
            if share < 9:
                ax.annotate(label, xy=(center, position + .24),
                            xytext=(6, 9), textcoords='offset points',
                            ha='center', va='bottom', fontsize=11, color='#172731',
                            arrowprops={'arrowstyle': '-', 'color': '#778892',
                                        'shrinkA': 2, 'shrinkB': 1})
            else:
                ax.text(center, position, label, ha='center', va='center',
                        fontsize=11, color=inside_color)
            left += share
    ax.set_yticks((0, 1), [f'PSA {grade}' for grade in grades], fontsize=11)
    ax.tick_params(axis='y', length=0, pad=10)
    ax.set_ylim(-.50, 1.55)
    ax.set_xlim(0, 100)
    ax.set_xticks((0, 25, 50, 75, 100))
    ax.xaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    ax.set_xlabel('Share of common card-months', fontsize=11, labelpad=8)
    ax.spines[['top', 'left', 'right']].set_visible(False)
    ax.spines['bottom'].set_color('#778892')
    fig.legend([Patch(facecolor=color) for color in colors], labels, ncols=2,
               frameon=False, loc='upper center', bbox_to_anchor=(.545, .94),
               fontsize=11)
    fig.savefig(out / 'figure_1_fee_coverage.png', dpi=240, facecolor='white')
    plt.close(fig)


def drawdown_figure(out):
    bins = ('stable', 'middle', 'large')
    labels = ('≤5%', '>5% and ≤15%', '>15%')
    colors = ('#DDE7ED', '#8CA8B9', '#24475E')
    rows = {row['grade']: row for row in read_results(DRAWDOWN) if row['scope'] == 'all'}
    fig, ax = plt.subplots(figsize=(9.4, 3.4), layout=None)
    fig.subplots_adjust(left=.17, right=.96, bottom=.23, top=.74)
    for position, grade in enumerate(('10', '9')):
        row = rows[grade]
        total = int(row['events'])
        counts = [int(row[key]) for key in bins]
        if sum(counts) != total:
            raise ValueError(f'Drawdown bin counts do not match the total for PSA {grade}.')
        left = 0
        for index, (color, count) in enumerate(zip(colors, counts, strict=True)):
            share = 100 * count / total
            ax.barh(position, share, left=left, height=.60, color=color, edgecolor='white', linewidth=1.2)
            ax.text(left + share / 2, position, f'{share:.1f}%\n({count} events)',
                    ha='center', va='center', fontsize=10.5, linespacing=1.25,
                    color='white' if index == 2 else '#172731')
            left += share
    ax.set_yticks((0, 1), [f'PSA {grade}\n(n = {rows[grade]["events"]})' for grade in ('10', '9')],
                  fontsize=11)
    ax.tick_params(axis='y', length=0, pad=10)
    ax.set_ylim(-.58, 1.58)
    ax.set_xlim(0, 100)
    ax.set_xticks((0, 25, 50, 75, 100))
    ax.xaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    ax.set_xlabel('Share of approach events within grade', fontsize=11, labelpad=8)
    ax.spines[['top', 'left', 'right']].set_visible(False)
    ax.spines['bottom'].set_color('#778892')
    fig.legend([Patch(facecolor=color) for color in colors], labels, ncols=3, frameon=False,
               title='Maximum additional drawdown within 28 days', title_fontsize=10.5, fontsize=10.5,
               loc='upper center', bbox_to_anchor=(.565, .974))
    fig.savefig(out / 'figure_2_drawdown_bins.png', dpi=240, facecolor='white')
    plt.close(fig)


def paired_figure(out):
    weights = (
        ('observation', 'Pair-month weights', '#173C56', 'o', .16),
        ('unit_equal', 'Equal pair weights', '#007F78', 's', -.16),
    )
    metrics = (
        ('diff_short_9', 'PSA 9 fee non-coverage'),
        ('diff_short_10', 'PSA 10 fee non-coverage'),
        ('diff_gap', 'Gap (PSA 9 minus PSA 10)'),
    )
    rows = {(row['weight'], row['metric']): row for row in read_results(PAIRED) if row['group'] == 'Paired'}
    fig, ax = plt.subplots(figsize=(10.8, 3.8), layout=None)
    fig.subplots_adjust(left=.26, right=.76, bottom=.19, top=.80)
    ax.grid(axis='x', color='#D8E1E6', linewidth=.8)
    ax.axvline(0, color='#889AA5', linewidth=1.2)
    ax.set_axisbelow(True)
    for index, (metric, label) in enumerate(metrics):
        center = len(metrics) - 1 - index
        for weight, _, color, marker, offset in weights:
            row = rows[weight, metric]
            estimate, low, high = [float(row[key]) for key in ('estimate', 'lower', 'upper')]
            y = center + offset
            face = color if marker == 'o' else 'white'
            ax.errorbar(estimate, y, xerr=[[estimate - low], [high - estimate]], fmt=marker,
                        color=color, markerfacecolor=face, markeredgewidth=1.35, markersize=6,
                        linewidth=1.25, capsize=4)
            interval = f'{estimate:.2f} [{low:.2f}, {high:.2f}]'.replace('-', '−')
            ax.text(1.04, y, interval, transform=ax.get_yaxis_transform(),
                    color=color, ha='left', va='center', fontsize=10, clip_on=False)
        ax.text(-.035, center, label, transform=ax.get_yaxis_transform(),
                ha='right', va='center', fontsize=10.5, color='#172731')
    ax.text(1.04, 1.035, 'Difference [95% interval]', transform=ax.transAxes,
            ha='left', va='bottom', fontsize=9.5)
    ax.set_xlim(-15, 15)
    ax.set_ylim(-.48, 2.48)
    ax.set_xticks(range(-15, 16, 5))
    ax.set_yticks([])
    ax.set_xlabel('English minus Japanese (percentage points)', fontsize=11, labelpad=7)
    ax.spines[:].set_visible(False)
    ax.tick_params(axis='x', length=0, pad=6)
    handles = [Line2D([], [], linestyle='none', marker=marker, color=color, markeredgewidth=1.3,
                      markerfacecolor=color if marker == 'o' else 'white', markersize=6, label=label)
               for _, label, color, marker, _ in weights]
    fig.legend(handles=handles, ncols=2, frameon=False, loc='upper left', bbox_to_anchor=(.04, .966),
               fontsize=10.5)
    fig.savefig(out / 'paired_grade_coverage_contrasts.png', dpi=240, facecolor='white')
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='New output directory for the three PNGs.')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    fee_coverage_figure(args.out)
    drawdown_figure(args.out)
    paired_figure(args.out)


if __name__ == '__main__':
    main()
