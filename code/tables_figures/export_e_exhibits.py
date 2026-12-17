"""Export saved SSRN v3 exhibits and optionally draw E plots from public inputs."""
from argparse import ArgumentParser
import csv
from pathlib import Path
import runpy
from shutil import copy2

ROOT=Path(__file__).resolve().parents[2]


def optional_render(out,args):
    # exhibits.py uses inputs adjacent to its own location, so stage only its three public CSVs.
    stage=out/'e1_render'
    stage.mkdir(exist_ok=True)
    copy2(ROOT/'code/follow_up_E/exhibits.py',stage)
    for name in ('E_All_Summaries.csv','E1_D_Experience_CDF.csv','E3_Fee_Events.csv'):
        copy2(ROOT/'results/follow_up_E'/name,stage)
    runpy.run_path(str(stage/'exhibits.py'),run_name='__main__')
    code=runpy.run_path(str(ROOT/'code/cost_sensitivity/analyze_sensitivity.py'))
    exhibit=code['exhibits']
    exhibit.__globals__['ROOT']=out
    if args.regular_font and args.bold_font:
        source=ROOT/'results/cost_sensitivity/E_Cost_Sensitivity_Summary.csv'
        with source.open(newline='') as file:
            rows={(r['panel'],int(r['selling_deduction_pct']),r['weighting'],r['state']):
                  dict(r,rows=int(r['rows']),share_pct=float(r['share_pct']),change_from_zero_pp=float(r['change_from_zero_pp']))
                  for r in csv.DictReader(file)}
        exhibit(rows,args.regular_font,args.bold_font)
    else:
        print('E1 rendered. Supply both local Times New Roman files to regenerate Figure S4.')


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--render',action='store_true')
    parser.add_argument('--regular-font',type=Path)
    parser.add_argument('--bold-font',type=Path)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    for folder in ('tables','figures'):
        dest=args.out/folder
        dest.mkdir(exist_ok=True)
        for f in (ROOT/'manuscript_exhibits'/folder).iterdir():
            copy2(f,dest)
    if args.render:
        optional_render(args.out,args)
    print('Exported public SSRN v3 exhibits (Figures S2 and S3 are excluded).')


if __name__=='__main__':
    main()
