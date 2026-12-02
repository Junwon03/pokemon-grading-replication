"""Export table and figure inputs from saved aggregate results."""
import argparse
from pathlib import Path
import csv
import shutil

ROOT = Path(__file__).resolve().parents[2]

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',required=True,type=Path)
    args = cli.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    src = ROOT/'results/heterogeneity/c_final/manuscript_table.csv'
    shutil.copyfile(src,args.out/'table_s26.csv')
    source = ROOT/'results/approach_events/event_heterogeneity/drawdown_distribution.csv'
    with source.open(encoding='utf-8-sig',newline='') as f:
        rows = [(r['grade'],r['events'],r['stable'],r['middle'],r['large'])
                for r in csv.DictReader(f) if r['scope']=='all']
    assert len(rows)==2
    with (args.out/'figure1_bins.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f)
        writer.writerow(['grade','events','at_most_5_pct','over_5_through_15_pct','over_15_pct'])
        writer.writerows(rows)
    print('Exported saved Table S26 and Figure 1 inputs.')

if __name__=='__main__':
    main()
