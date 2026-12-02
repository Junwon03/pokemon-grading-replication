from common import *

if __name__=='__main__':
 for p in Path(__file__).parent.glob('*.py'):shutil.copy2(p,O/'reproducibility'/p.name)
 assert sha(Path(__file__).with_name('PROTOCOL.md'))==json.loads((O/'reproducibility/protocol_freeze.json').read_text())['sha256']
 dump(dict(initial_validation_guard_repaired='An initial hard-coded expected count of22 reproduced long scientific coefficients was corrected to the actual complete reference set of20 (15 baseline +5 trend coefficients). Estimator, sample, variables, protocol and estimates were unchanged; saved completed fits were reused and the full reference set passed numerical reproduction.',price_precision_check='The initial exact binary equality check exposed only existing CSV float serialization differences (maximum about1.82e-12 USD). Original panel retained; missingness and16 float64 epsilon relative precision bound verified and logged.',sample_rules_changed=False,model_specifications_changed=False,previous_results_edited=False),'reproducibility/execution_notes.json')
 ex=pd.read_csv(O/'182_vs_173_Regression_Comparison.csv');lo=pd.read_csv(O/'200_vs_191_Long_Panel_Comparison.csv')
 assert len(ex)==18 and len(lo)==8 and ex.same_direction.all() and lo.same_direction.all()
 assert ex[['coefficient_182','coefficient_173','ci95_low_182','ci95_high_182','ci95_low_173','ci95_high_173','p_value_182','p_value_173','p_holm_182','p_holm_173']].notna().all().all()
 assert lo[['coefficient_200','coefficient_191','ci95_low_200','ci95_high_200','ci95_low_191','ci95_high_191','p_value_200','p_value_191','p_holm_200','p_holm_191']].notna().all().all()
 for name in ['POP_Identity_Sensitivity_Report.md','Original_Results_Impact_Assessment.md']:
  assert (O/name).stat().st_size>1000
 val=json.loads((O/'reproducibility/final_validation.json').read_text());assert val['original_files_changed']==0
 log('Final reports, comparison row counts and unchanged protocols verified; output sealed')
 files=[dict(relative_path=str(p.relative_to(O)),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(O.rglob('*')) if p.is_file() and p.name!='output_manifest.csv']
 save(pd.DataFrame(files),'reproducibility/output_manifest.csv')
 print(json.dumps(dict(output_files=len(files)+1,external_requested_comparisons=len(ex),long_requested_comparisons=len(lo),all_requested_directions_preserved=True,source_files_changed=val['original_files_changed']),ensure_ascii=False,indent=2))
