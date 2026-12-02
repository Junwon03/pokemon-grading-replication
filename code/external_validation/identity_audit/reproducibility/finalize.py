"""Finalize the fixed-protocol identity/POP audit. No prices or regressions."""
from prepare import *
import re


def mdtable(df):
    def cell(x):
        if pd.isna(x): return '미확인'
        if isinstance(x, (float, np.floating)): return f'{x:.4f}'
        return str(x).replace('|', '/').replace('\n', ' ')
    return '| ' + ' | '.join(df.columns) + ' |\n| ' + ' | '.join(['---']*len(df.columns)) + ' |\n' + '\n'.join('| ' + ' | '.join(cell(x) for x in row) + ' |' for row in df.itertuples(index=False, name=None))


if __name__ == '__main__':
    assert (O/'reproducibility/preparation_validation.json').exists()
    assert sha(W/'work/identity_pop_audit/PROTOCOL.md') == json.loads((O/'reproducibility/protocol_freeze.json').read_text())['sha256']
    # Preserve the baseline as a byte-identical copy of the original prior
    # intersection, including across repeat runs of this finalizer.
    shutil.copy2(E/'Matched_Cards.csv',O/'Baseline_182_Cards.csv')
    baseline=pd.read_csv(O/'Baseline_182_Cards.csv',dtype={'PSA_Spec_ID':str,'psa_spec_id':str})
    assert sha(E/'Matched_Cards.csv')==sha(O/'Baseline_182_Cards.csv')
    metric=pd.read_csv(O/'Card_Grade_POP_Metrics.csv')
    priority=pd.read_csv(O/'Review_Priority.csv',dtype={'PSA_Spec_ID':str})
    metadata=pd.read_csv(O/'Card_Source_Metadata.csv',dtype={'PSA_Spec_ID':str})
    timing=pd.read_csv(O/'Card_Timing_Summary.csv')
    evidence=pd.read_csv(O/'Official_and_Provider_Evidence.csv',dtype={'spec_id_shown':str})
    comp=pd.read_csv(O/'data/POP_Comparison_All_182.csv',dtype={'PSA_Spec_ID':str,'psa_spec_id':str})
    valid=comp[comp.pd_within_window].copy()
    focus=pd.read_csv(L/'psa_spec_focus_review.csv',dtype=str)
    assert baseline.PSA_Spec_ID.eq(baseline.psa_spec_id).all()
    assert len(baseline)==182 and len(valid)==29185

    # A residual metadata-only uncertainty was checked against a public official
    # certificate using web.run. The numeric POP of the cached page is NOT used.
    web_evidence=[dict(evidence_id='WEB-001',Sample_ID='EN-013',kind='O',
        url='https://www.psacard.com/cert/41255225/psa',
        official_spec_url='https://www.psacard.com/spec/psa/745575',spec_id_shown='745575',
        checked_at='2026-11-17',source_status='OFFICIAL_WEB_RENDER_CACHED_LABEL_AND_OBSERVED_SPEC_LINK',
        official_label='1999 POKEMON GAME #58 PIKACHU 1ST EDITION-YELLOW CHEEKS',
        evidence_detail='Certificate item heading and item-information variety; its Pikachu #58 link resolves to /spec/psa/745575. Spec/POP table redirects to sign-in. Label only; cached numeric POP not used.',
        population_period='NO_POP_VALUE_USED',historical_population_verified=False)]
    save(pd.DataFrame(web_evidence),'evidence/Additional_Official_Metadata.csv')
    save(pd.concat([evidence,pd.DataFrame(web_evidence)],ignore_index=True),'Evidence_Register.csv')
    fp=json.loads((O/'reproducibility/browser_transfer_fingerprint.json').read_text())
    assert fp==dict(rows=39,fnv1a32='75728507',utf8_bytes=5077)
    dump(dict(browser_observation_fingerprint=fp,independent_browser_fingerprint=fp,
        result='MATCH',scope='39 public observations: id, card, kind, spec, grade9, grade10, UTC, URL',
        verified_before_pause=True,no_credentials_recorded=True),'reproducibility/evidence_transfer_validation.json')

    audit=baseline.copy()
    audit=audit.merge(priority[['Sample_ID','persistent_large_flag','transient_large_flag','official_review_required','specified_six']],on='Sample_ID',validate='one_to_one')
    audit=audit.merge(timing,on='Sample_ID',validate='one_to_one')
    # No provider-exposed linkage identifier proves a different PSA Spec in the
    # retained evidence. Numbers, including exact matches to another variant,
    # never set B.
    audit['direct_wrong_edition_link_proven']=False
    audit['classification']=np.where(audit.persistent_large_flag|audit.transient_large_flag,'C','A')
    dmask=audit.timing_evidence_rule_met & ~audit.persistent_large_flag & audit.classification.eq('A')
    audit.loc[dmask,'classification']='D'
    audit['classification_detail']=np.select([audit.persistent_large_flag,audit.transient_large_flag],
        ['C_PERSISTENT_LARGE_UNRESOLVED','C_INTERMITTENT_LARGE_UNRESOLVED'],default='A_METADATA_COMPATIBLE_NO_LARGE_FLAG')
    audit.loc[dmask,'classification_detail']='D_DOCUMENTED_JOINT_STATE_TIMING'
    audit['manifest_spec_id']=audit.PSA_Spec_ID
    audit['CollectHolo_spec_id_in_original']=audit.psa_spec_id
    audit['PokeDATA_actual_spec_id_returned']=''
    audit['PokeDATA_spec_disclosure']='NOT_EXPOSED; manifest ID is not an API-returned identifier'
    audit['primary_include']=~audit.classification.eq('B')
    audit['conservative_include']=audit.primary_include & ~audit.persistent_large_flag
    audit['strict_include']=audit.primary_include & ~audit.classification.eq('C')
    audit['decision_reason']=np.select([audit.persistent_large_flag,audit.transient_large_flag],
        ['큰 차이가 같은 방향으로 지속. 판본 연결 오류/수집 차이 원인 미확인(C). 주표본 유지, 지속 불일치 제외 표본과 엄격 표본에서는 보류.',
         '일부 기간 큰 차이. 전기간 판본 오류나 단기 갱신 지연만으로 설명하는 근거 부족(C). 주표본과 지속 불일치 제외 표본 유지, 엄격 표본 보류.'],
        default='출처 메타데이터 및 기존 카드 대응과 충돌하는 새 증거 없음. 고정된 큰 차이 기준 미충족(A). 내부 POP Spec 일치의 독립 인증은 아님.')
    audit['identity_evidence_scope']='INHERITED_CARD_METADATA_REVIEW_NOT_NEW_OFFICIAL_SPEC_AUDIT'
    audit['resolved_identity_evidence_file']=audit.identity_evidence_file.map(lambda x: str(R/Path(x).relative_to('@DESKTOP@')) if isinstance(x,str) and x.startswith('@DESKTOP@/') else x)
    assert audit.resolved_identity_evidence_file.map(lambda x: Path(x).is_file()).all()
    audit['legacy_official_checked_at']=audit.PSA_Spec_ID.map(focus.drop_duplicates('psa_spec_id').set_index('psa_spec_id').official_psa_checked_at)
    audit['current_official_label']='';audit['current_official_spec_url']='';audit['current_official_cert_url']=''
    audit['current_official_PSA9']=np.nan;audit['current_official_PSA10']=np.nan
    audit['current_official_checked_at']='';audit['evidence_ids']='';audit['evidence_urls']=''
    audit['historical_truth_from_current_official']=False
    audit['alternate_candidate_spec_ids']='';audit['alternate_candidate_status']=''
    for idx,row in audit.iterrows():
        sid=row.Sample_ID;ev=evidence[evidence.Sample_ID.eq(sid)]
        target=ev[ev.kind.eq('O') & ev.spec_id_shown.eq(row.PSA_Spec_ID)]
        urls=[row.PokeDATA_URL]
        for col in ['official_psa_cert_url','official_psa_spec_url']:
            if pd.notna(row[col]): urls.append(row[col])
        if len(ev):
            audit.at[idx,'evidence_ids']=';'.join(ev.evidence_id)
            urls.extend(ev.url.tolist())
        if len(target):
            v=target.iloc[-1]
            for dest,src in [('current_official_label','official_label'),('current_official_spec_url','official_spec_url'),('current_official_cert_url','url'),('current_official_PSA9','PSA9'),('current_official_PSA10','PSA10'),('current_official_checked_at','checked_at')]:
                audit.at[idx,dest]=v[src]
            audit.at[idx,'identity_evidence_scope']='CURRENT_OFFICIAL_CERT_LABEL_AND_LINK_PLUS_PROVIDER_METADATA; INTERNAL_PD_POP_SPEC_NOT_EXPOSED'
        if sid=='EN-013':
            v=web_evidence[0];audit.at[idx,'evidence_ids']='WEB-001'
            audit.at[idx,'current_official_label']=v['official_label'];audit.at[idx,'current_official_spec_url']=v['official_spec_url'];audit.at[idx,'current_official_cert_url']=v['url'];audit.at[idx,'current_official_checked_at']=v['checked_at']
            audit.at[idx,'identity_evidence_scope']='OFFICIAL_CACHED_CERT_LABEL_AND_SPEC_LINK_PLUS_LIST_METADATA; NO_CURRENT_POP_USED'
            urls.extend([v['url'],v['official_spec_url']])
        candidates=ev[ev.purpose.str.startswith('candidate',na=False) & ev.spec_id_shown.notna()]
        if len(candidates):
            audit.at[idx,'alternate_candidate_spec_ids']=';'.join(candidates.spec_id_shown.drop_duplicates())
            audit.at[idx,'alternate_candidate_status']='NUMERICAL/VARIANT CANDIDATES ONLY; NOT ASSIGNED TO POKEDATA'
        audit.at[idx,'evidence_urls']=';'.join(dict.fromkeys(urls))
    for g in [9,10]:
        z=metric[metric.grade.eq(g)].drop(columns='grade').rename(columns={c:f'PSA{g}_{c}' for c in metric.columns if c not in ['Sample_ID','grade']})
        audit=audit.merge(z,on='Sample_ID',validate='one_to_one')
    meta_cols=['Sample_ID','ch_first','ch_last','pd_first','pd_last','pd_original_json','ch_original_csv']
    meta_cols += [k for k in metadata if k.startswith(('ch_first_grade','ch_last_grade','pd_first_grade','pd_last_grade'))]
    audit=audit.merge(metadata[meta_cols].rename(columns={'ch_first':'CH_history_first_UTC','ch_last':'CH_history_last_UTC','pd_first':'PD_initialized_state_first_UTC','pd_last':'PD_last_any_grade_event_UTC'}),on='Sample_ID',validate='one_to_one')
    audit=audit.sort_values('Sample_ID');save(audit,'Card_Identity_POP_Audit.csv')
    save(audit[audit.classification.eq('B')],'Confirmed_Exclusions_B.csv')
    save(audit[audit.classification.eq('C')],'Unresolved_Cards_C.csv')
    save(audit[audit.persistent_large_flag],'Held_Persistent_9.csv')
    save(audit[audit.transient_large_flag & ~audit.persistent_large_flag],'Held_Intermittent_7.csv')
    samples={'Baseline_182':set(audit.Sample_ID),'Primary_182':set(audit.loc[audit.primary_include,'Sample_ID']),
        'Conservative_173':set(audit.loc[audit.conservative_include,'Sample_ID']),
        'Strict_166':set(audit.loc[audit.strict_include,'Sample_ID'])}
    for name,ids in samples.items():
        if name!='Baseline_182':save(audit[audit.Sample_ID.isin(ids)],f'{name}_Cards.csv')
    columns=['Sample_ID','PSA_Spec_ID','recorded_at_utc','date','pd_time','pd_within_window','pd_window_first','pd_window_last','pd_event_age_hours','psa_9','psa_10','pd_9','pd_10','gap_9','gap_10','relative_symmetric_9','relative_symmetric_10','psa_total','ch_total_numeric18','pd_total']
    columns += [k for k in comp if re.match(r'^(ch_delta|pd_delta|delta\d|interval_hours_)',k)]
    long=comp[columns].merge(audit[['Sample_ID','classification','classification_detail','primary_include','conservative_include','strict_include']],on='Sample_ID',validate='many_to_one')
    save(long,'data/Comparison_With_Sample_Flags.csv')
    # One actual-observation panel with flags avoids manufacturing missing dates
    # or unnecessary copies of the original historical data.
    summaries=[];growth=[];totals=[];counts=[]
    for name,ids in samples.items():
        c=valid[valid.Sample_ID.isin(ids)].copy();a=audit[audit.Sample_ID.isin(ids)]
        counts.append(dict(sample=name,cards=len(ids),EN=int(a.Language.eq('EN').sum()),JP=int(a.Language.eq('JP').sum()),A=int(a.classification.eq('A').sum()),B=int(a.classification.eq('B').sum()),C=int(a.classification.eq('C').sum()),D=int(a.classification.eq('D').sum()),CH_rows_all=int(comp.Sample_ID.isin(ids).sum()),comparable_rows=len(c),first_CH_comparable=c.ch_time.min(),last_CH_comparable=c.ch_time.max()))
        for g in [9,10]:
            d=c[f'gap_{g}'];rel=c[f'relative_symmetric_{g}'];cm=metric[metric.Sample_ID.isin(ids)&metric.grade.eq(g)]
            summaries.append(dict(sample=name,grade=g,cards=len(ids),n=len(c),exact_match_rate=d.eq(0).mean(),mean_absolute_gap=abs(d).mean(),median_absolute_gap=abs(d).median(),p95_absolute_gap=abs(d).quantile(.95),mean_signed_gap=d.mean(),mean_relative_symmetric=rel.mean(),median_relative_symmetric=rel.median(),p95_relative_symmetric=rel.quantile(.95),within_1pct=rel.le(.01).mean(),within_5pct=rel.le(.05).mean(),within_10pct=rel.le(.10).mean(),card_balanced_exact_match_rate=cm.exact_match_rate.mean(),median_card_MAE=cm.mean_absolute_gap.median(),card_balanced_MAE=cm.mean_absolute_gap.mean(),cards_median_relative_within_1pct=int(cm.median_relative_symmetric.le(.01).sum()),cards_median_relative_within_5pct=int(cm.median_relative_symmetric.le(.05).sum())))
            for days in [1,7]:
                z=c.dropna(subset=[f'ch_delta{days}_{g}',f'pd_delta{days}_{g}']);cc=z[f'ch_delta{days}_{g}'];pp=z[f'pd_delta{days}_{g}'];dd=cc-pp
                growth.append(dict(sample=name,grade=g,interval_days=days,cards=z.Sample_ID.nunique(),n=len(z),exact_match_rate=dd.eq(0).mean(),mean_absolute_gap=abs(dd).mean(),median_absolute_gap=abs(dd).median(),p95_absolute_gap=abs(dd).quantile(.95),mean_signed_gap=dd.mean(),correlation=cc.corr(pp),CH_decreases=int(cc.lt(0).sum()),PD_decreases=int(pp.lt(0).sum()),median_actual_interval_hours=z[f'interval_hours_{days}'].median(),minimum_actual_interval_hours=z[f'interval_hours_{days}'].min(),maximum_actual_interval_hours=z[f'interval_hours_{days}'].max()))
        for ccol in ['ch_total_numeric18','psa_total']:
            d=c[ccol]-c.pd_total
            totals.append(dict(sample=name,CH_definition=ccol,n=len(c),exact_match_rate=d.eq(0).mean(),mean_absolute_gap=abs(d).mean(),median_absolute_gap=abs(d).median(),reason='Matched numeric18 grade sum' if ccol=='ch_total_numeric18' else 'Native CH total additionally includes Auth and Qualified; not identical coverage'))
    summary=pd.DataFrame(summaries);increment=pd.DataFrame(growth);count=pd.DataFrame(counts)
    save(summary,'Sample_Level_Comparison.csv');save(increment,'Sample_Increment_Comparison.csv');save(count,'Sample_Counts.csv');save(pd.DataFrame(totals),'Total_POP_Definition_Check.csv')
    # Candidate evidence and contemporary numbers remain distinct from the
    # historical source comparison. All candidate labels are qualified.
    cand=evidence[evidence.purpose.str.startswith('candidate',na=False) | evidence.purpose.eq('separate_2022_special_deck_set')].copy()
    cand['assigned_to_PokeDATA']=False;cand['proves_historical_PD_link']=False
    cand=cand.merge(audit[['Sample_ID','manifest_spec_id','current_official_PSA9','current_official_PSA10']],on='Sample_ID',validate='many_to_one')
    save(cand,'Alternate_Variant_Candidates.csv')
    # Explicit historical examples: first and last genuinely comparable CH row.
    ends=[]
    for sid,c in valid.groupby('Sample_ID'):
        for label,v in [('first',c.sort_values('ch_time').iloc[0]),('last',c.sort_values('ch_time').iloc[-1])]:
            ends.append(dict(Sample_ID=sid,endpoint=label,CH_time=v.ch_time,PD_last_state_event_time=v.pd_time,CH9=v.psa_9,CH10=v.psa_10,PD9=v.pd_9,PD10=v.pd_10,CH_minus_PD9=v.gap_9,CH_minus_PD10=v.gap_10))
    endpoint=pd.DataFrame(ends);save(endpoint,'Historical_Comparable_Endpoints.csv')
    # Validate the fixed selection rules with no economic results involved.
    assert audit.classification.value_counts().to_dict()=={'A':166,'C':16}
    assert len(samples['Primary_182'])==182 and len(samples['Conservative_173'])==173 and len(samples['Strict_166'])==166
    assert samples['Strict_166']<=samples['Conservative_173']<=samples['Primary_182']
    assert audit.primary_include.all() and not audit.direct_wrong_edition_link_proven.any()
    assert set(audit.loc[audit.persistent_large_flag,'Sample_ID'])=={'JP-001','JP-002','JP-003','JP-004','JP-005','JP-006','JP-007','JP-008','JP-033'}
    assert len(evidence[evidence.kind.eq('O')].Sample_ID.unique())==16
    checks=[]
    # Independently recalculate selected card-grade metrics using stdlib csv
    # values instead of the pandas aggregations in prepare.py.
    import csv,statistics
    cases=[('JP-033',10),('JP-008',10),('JP-006',9),('EN-094',10),('EN-001',9)]
    with (O/'data/POP_Comparison_All_182.csv').open(encoding='utf-8-sig',newline='') as f:
        rawrows=list(csv.DictReader(f))
    for sid,g in cases:
        rr=[r for r in rawrows if r['Sample_ID']==sid and r['pd_within_window']=='True']
        diffs=[float(r[f'psa_{g}'])-float(r[f'pd_{g}']) for r in rr]
        vals=dict(n=len(rr),exact_match_rate=sum(v==0 for v in diffs)/len(rr),mean_absolute_gap=statistics.mean(abs(v) for v in diffs),median_absolute_gap=statistics.median(abs(v) for v in diffs))
        old=metric[metric.Sample_ID.eq(sid)&metric.grade.eq(g)].iloc[0]
        for k,v in vals.items():assert np.isclose(v,old[k],atol=1e-10,rtol=1e-10)
        checks.append(dict(Sample_ID=sid,grade=g,independent_stdlib_check='PASS',**vals))
    save(pd.DataFrame(checks),'reproducibility/independent_metric_checks.csv')
    before=pd.read_csv(O/'reproducibility/input_hashes_before.csv');after=snapshot();save(after,'reproducibility/input_hashes_after.csv')
    hv=before.merge(after,on='path',how='outer',suffixes=('_before','_after'),indicator=True)
    hv['unchanged']=hv._merge.eq('both') & hv.sha256_before.eq(hv.sha256_after) & hv.bytes_before.eq(hv.bytes_after)
    save(hv,'reproducibility/input_integrity_check.csv');changed=hv[~hv.unchanged]
    assert len(changed)==0, f'Original/source files changed or appeared: {len(changed)}'
    for file in ['prepare.py','evidence.py','finalize.py','PROTOCOL.md']:
        shutil.copy2(W/'work/identity_pop_audit'/file,O/'reproducibility'/file)
    validation=dict(completed_UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),cards=182,classifications=audit.classification.value_counts().to_dict(),confirmed_B=0,primary_cards=182,conservative_cards=173,strict_cards=166,comparable_rows=len(valid),all_CH_rows=len(comp),official_public_browser_rows=len(evidence),additional_official_metadata_rows=1,source_files_hash_checked=len(hv),source_files_changed=len(changed),baseline_numeric_reconstruction=True,independent_metric_checks=len(checks),protocol_hash_unchanged=True,no_regressions=True,no_prices_modified=True,no_spec_reassignment=True)
    dump(validation,'reproducibility/final_validation.json')
    # Korean report, generated from the saved numerical results.
    s=summary.set_index(['sample','grade']);inc=increment.set_index(['sample','grade','interval_days'])
    per=audit[audit.persistent_large_flag][['Sample_ID','Card_Title','PSA_Spec_ID','PSA9_mean_absolute_gap','PSA10_mean_absolute_gap','PSA9_median_relative_symmetric','PSA10_median_relative_symmetric']].copy()
    per.columns=['ID','카드','명부 Spec','PSA9 평균절대차','PSA10 평균절대차','PSA9 중앙상대차','PSA10 중앙상대차']
    trans=audit[audit.transient_large_flag & ~audit.persistent_large_flag][['Sample_ID','Card_Title','PSA9_max_absolute_gap','PSA10_max_absolute_gap','PSA9_max_relative_symmetric','PSA10_max_relative_symmetric']].copy()
    trans[['PSA9_max_relative_symmetric','PSA10_max_relative_symmetric']]*=100
    trans.columns=['ID','카드','PSA9 최대차','PSA10 최대차','PSA9 최대상대차 %','PSA10 최대상대차 %']
    short=summary[['sample','grade','cards','n','exact_match_rate','mean_absolute_gap','median_card_MAE','within_5pct']].copy()
    short['exact_match_rate']*=100;short['within_5pct']*=100
    short.columns=['표본','등급','카드 수','비교 행','정확일치 %','평균절대차','카드별 MAE 중앙값','상대차5%이내 %']
    ig=increment[['sample','grade','interval_days','n','exact_match_rate','mean_absolute_gap','correlation']].copy();ig['exact_match_rate']*=100
    ig.columns=['표본','등급','간격 일','관측쌍','증가량정확일치 %','증가량평균절대차','증가량상관']
    jp=endpoint[endpoint.Sample_ID.eq('JP-033')]
    report=f'''# CollectHolo × PokeDATA 카드·판본·PSA POP 검증 보고서

확인일: 2026-11-17(한국시간). 연구 회귀·가격·수수료·200장 명부를 수정하지 않았다. 원래 교집합 182장을 출발점으로 카드 식별과 POP 정합성만 검토했다.

## 판정과 권장 사용 범위

- 직접 입증된 판본 연결 불일치 B: **0장**. PokeDATA 원본 182개 응답에는 `page`, `pop_data`와 `date`, `grade`, `pop`만 있고 실제 PSA Spec ID가 없다. 따라서 이 0은 오류 부재의 확인이 아니라 **직접 연결 증거의 부족**이다.
- A: **166장**. 기존 명부·출처 카드 메타데이터에 새 충돌 증거가 없고 고정된 큰 차이 기준을 충족하지 않았다. 전166장의 내부 POP Spec을 독립적으로 인증했다는 의미는 아니다.
- C: **16장**. 큰 차이가 지속되는 9장, 일부 기간 큰 차이가 있는 추가 7장. 원인을 미확인으로 보존했다.
- D: **0장**. 불일치 관측 10,916행 중 5,450행에는 ±72시간 내 동일 PSA9·10 결합상태의 대응 근거가 있으나, 카드 전체 불일치의 80% 이상을 설명하는 등의 사전 고정 규칙을 충족한 카드는 없었다. 갱신시차가 없다는 뜻은 아니다.
- 사용자 규칙에 따른 **주 비교 명부 182장**은 C를 포함한다. B로 입증된 카드가 없으므로 자동 제외하지 않았다. 이를 ‘완전히 검증된 182장’으로 표현하면 안 된다.
- **지속 불일치 제외 표본 173장**, **모든 큰 미해결 차이 제외 표본 166장**을 별도 저장했다. 173장을 보수적 수준 비교의 기준으로,166장을 일시적인 절대차까지 제외한 추가 민감도 비교로 제시하는 것이 적절하다. 추가7장은 최대 상대차가 두 등급 모두3% 미만이므로166장만 유일하게 신뢰할 수 있는 표본으로 간주하지 않는다. 이는 새 경제학적 결과에 따른 표본 선택이 아니다. 173장은 EN90/JP83,166장은 EN88/JP78이며 짝 카드의 자동 동반 제외는 하지 않았다.

## 1. 범위와 재현 검증

CollectHolo 실제 원본 관측은 2026-04-06~2026-10-17, 30,525행이다. PokeDATA 원본의 전체18등급 초기화와 마지막 이벤트 사이로 제한하면 비교 가능 구간은 2026-04-06~2026-10-08, 29,185행이며 카드별 134~162행이다. 모든182장의 비교 가능 행이 존재한다. 마지막 변화 이후의 POP을 수집 종료일까지 무제한 연장하지 않았으므로 원본 관측일이 남아 있어도 비교 값은 결측일 수 있다.

PokeDATA 원본 변경기록을 상태로 복원해 CollectHolo 실제 UTC 관측시각 이전의 마지막 값을 조회했다. 원본 날짜를 임의로 이동하지 않았다. 실제 조회시각이 밝혀지지 않은 PokeDATA 이벤트 날짜를 감정 완료시각 또는 실제 수집시각으로 단정하지 않았다. 없는 CollectHolo 날짜를 생성하지 않았다. 최초18등급 초기화 전은 비교하지 않았다.

새 복원 수치는 기존 외부 검증 비교표의 PSA9·10·Total과 행별로 정확히 재현된다. 독립 stdlib 계산으로5개 카드·등급 핵심 지표를 점검했다. 입력 및 기존 연구 산출물 **{len(hv):,}개 파일 SHA-256 전후 비교에서 변경0개**다.

분포를 계산하기 전에 고정한 내부 QA 명세(`reproducibility/PROTOCOL.md`)를 유지했다. 이미 지정6장의 문제를 알고 있었으므로 외부 사전등록으로 주장하지 않는다. 큰 차이 플래그는 판본 오류의 증거가 아니며 보편적 허용오차도 아니다.

## 2. 전체 및 비교 표본의 POP 정합성

차이는 CollectHolo−PokeDATA, 상대차는 `abs(CH−PD)/max(CH,PD)`다. 양쪽0이면0, 별도 CH/PD 분모 상대차는 분모0을 결측으로 보존했다. 다음 표는 실제 비교 행에 가중한 값이며 카드별 MAE 중앙값은 카드 동일 가중 분포의 대표값이다.

{mdtable(short)}

182장 중 카드별 중앙 상대차가5% 이내인 수는 PSA9 {int(s.loc[('Baseline_182',9),'cards_median_relative_within_5pct'])}장, PSA10 {int(s.loc[('Baseline_182',10),'cards_median_relative_within_5pct'])}장이다. 이는 대부분 카드의 전형적인 POP 수준이 가깝다는 제한적 근거다. 매일 정확히 같거나 증가량까지 같다는 뜻은 아니다. 전체182장의 정확 일치율은 PSA9 {s.loc[('Baseline_182',9),'exact_match_rate']:.2%}, PSA10 {s.loc[('Baseline_182',10),'exact_match_rate']:.2%}다. 큰 지속 차이 몇 장이 특히 평균절대차를 크게 높인다.

## 3. 큰 차이가 지속되는 9장

{mdtable(per)}

중앙 상대차는 비율 단위다(0.20=20%). 첫8장은 모두 최종 명부 및 공식 라벨상 일본어 First Edition이다. JP-033은 2020년 Charizard VMAX Starter Set 원판이다. PSA 공식 공개 인증서에서16개 검토 대상의 명부 Spec 링크와 카드·연도·번호·판본 라벨을 확인했다. EN-013의 기존 메타데이터 미검증 표시도 공식 인증서 라벨과 Spec 링크로 보충했다(캐시된 POP 수치 사용 안 함). 나머지는 기존 식별 검토의 근거 범위를 유지했다.

### JP-033

공식상 다음 세 항목은 별개다.

| 구분 | 연도 | Spec | 공식 근거 | 2026-11-17 확인 당시 PSA9 / 10 |
| --- | --- | --- | --- | --- |
| Charizard VMAX Starter Set 원판 #001 | 2020 | 3253982 | [공식 인증서46739406](https://www.psacard.com/cert/46739406/psa) | 864 / 7,661 |
| Charizard VMAX Starter Set 2 #001 | 2020 | 4302255 | [공식 인증서121431379](https://www.psacard.com/cert/121431379/psa) | 미확인 / 822 |
| Charizard VSTAR vs Rayquaza VMAX Special Deck Set #001 | 2022 | 7888512 | [공식 인증서149221984](https://www.psacard.com/cert/149221984/psa) | 188 / 1,364 |

현재 공식 POP은 확인 시점의 보조 증거이며 4~10월 값으로 대체하지 않았다. 과거 실제 비교 양끝은 다음과 같다.

{mdtable(jp[['endpoint','CH_time','PD_last_state_event_time','CH9','CH10','PD9','PD10']])}

PSA10 평균절대차는 {s.loc[('Baseline_182',10),'mean_absolute_gap']:.4f}장(전체182장)이고, JP-033 한 카드의 PSA10 평균절대차는 {float(audit.loc[audit.Sample_ID.eq('JP-033'),'PSA10_mean_absolute_gap'].iloc[0]):,.4f}장이다. 이 카드의 CollectHolo 원본은 Spec3253982로 제공됐다. PokeDATA 페이지는 원판 제목이지만 실제 POP Spec은 노출하지 않는다.

CollectHolo 공개 variant 선택에서 Set2 Spec4302255의 2026-11-16 표시값은178/821, 원판3253982는864/7,658이었다. PokeDATA 확인값175/803은 Set2와 가깝다. 공식 라벨로 Set2와 원판이 다른 사실까지 확인했지만, **PokeDATA가 실제로4302255를 연결했다는 직접 증거는 확보하지 못했다.** 혼용 가능성이 강한 C로 보존하고 보수적 표본에서는 보류한다. 2022년 판본을 원인으로 확정하지 않는다.

### 나머지 First Edition 의심 카드

PokeDATA의 현재 PSA9/10은 JP-00743/35, JP-0084/7, JP-00171/77, JP-004203/160, JP-00599/80이었다. CollectHolo의 다른 variant 후보는 각각 Spec2347537(43/35),4890644(4/7),2258428(74/77),2126089(214/161),2258429(103/80)로 나타났다. JP-008 후보는 제공업체가 Unlimited Holofoil로 명시했다. 나머지4개 후보는 제공업체 UI의 ‘Variant’일 뿐 공식 Unlimited 라벨을 확인한 것으로 기록하지 않았다.

명부 First Edition의 공식 현재 값과 CollectHolo First Edition 값이 대체로 가까운 한편, PokeDATA는 다른 variant 후보와 더 가까워 판본 연결 혼동을 의심할 근거가 있다. 그러나 숫자 일치만으로 동일 판본을 확정하지 않는다. 후보 Spec은 원본 명부나 가격·POP 자료에 대입하지 않았다. JP-002·003·006은 공식 First Edition Spec은 확인했지만 대안 판본의 직접 연결 근거가 없어 동일하게 C다. 각 링크·시각·현재값과 역사적 원본 경로는 카드별 판정표와 Evidence_Register에 구분했다.

## 4. 일부 기간의 큰 차이 7장

{mdtable(trans)}

이들은 지속9장과 달리 중앙 상대차가 거의0이고, 최대 상대차도 모두3% 미만이다. 수백~천 장의 절대차가 있지만 규모 대비 지속9장과 같은 심각도로 볼 수 없다. 일부 PokeDATA 이벤트 간 공백 동안 차이가 커진 뒤 같은 수준으로 되돌아가는 양상과 ±72시간 상태 대응이 보인다. 하지만 그 공백이 실제 POP 무변화인지, 제공업체 기록/갱신/수집 누락인지는 판별할 수 없다. 따라서 같은 판본 오류로 묶거나 짧은 시차만으로 단정하지 않고 C의 일시 큰 절대차 하위유형으로 보존했다.173장 표본에는 유지,166장 표본에서는 추가 민감도 점검을 위해 보류한다.

## 5. 일별·주별 변화와 시차

실제 CollectHolo 달력 날짜가 정확히1일·7일 차이인 관측쌍만 사용했다. UTC 실제 경과시간도 별도 보존했으므로 정확히24·168시간이라고 단정하지 않는다. 감소값은 삭제하지 않았다. 상관은 기술통계이며 수치 일치나 인과관계를 보증하지 않는다.

{mdtable(ig)}

카드별 일치율·상대차·우세부호 지속일수는 Card_Grade_POP_Metrics, 증가량은 Card_Grade_Increment_Metrics에 있다. 부분적인 시차 대응5,450행은 Observed_State_Timing_Evidence에 관측값과 대응시각을 보존했다. 이 중 가장 좋은 카드별 대응비율100%의 경우도 불일치가3행/1행뿐이어서 D의 최소5행 조건을 충족하지 않았다. D기준을 사후 완화하지 않았다.

Total은 숫자18등급 합계를 양쪽에서 맞춘 값과 원래 CollectHolo Total을 구별했다. CollectHolo 원래 Total에는 Auth·Qualified가 추가돼 있어 PokeDATA 숫자등급 합계와 범위가 다르다. Total의 비일치 전부를 판본 오류로 해석하면 안 된다. Total_POP_Definition_Check에 두 정의를 모두 보존했다.

## 6. 요청한 여섯 질문에 대한 결론

1. **판본 연결 오류 직접 확인 수는0장**이다. 다만 지속9장, 특히JP-033·JP-008·JP-007 등은 판본 혼용이 강하게 의심되며 직접 매핑이 불투명해 C다.0을 문제없음으로 해석하면 안 된다.
2. 나머지176장 자동 점검에서 추가 지속3장(JP-002·003·006)과 일시 큰 차이7장이 발견됐다. 총 지속9/182(4.95%), 모든 큰 미해결16/182(8.79%)다.
3. **대부분 카드의 전형적인 POP 수준은 가깝다.** 다만 전체 행 정확일치는 약68~69%이고, 일별 증가량까지 충분히 일치한다고 단정할 근거는 약하다.
4. **원인을 하나로 확정할 수 없다.** 지속9장에는 판본 문제를 의심할 구체적 후보가 일부 있다. 다른 카드들에는 갱신시점 차이와 양립하는 기록이 있다. 제공업체 내부 Spec 또는 동일 과거 시점의 공식 POP이 없어 둘을 완전히 분리하지 못했다.
5. 입증된 B만 제외하는 주 비교 명부는182장이다. 지속9장을 보류한 비교는173장, 큰 미해결16장을 모두 보류한 엄격 비교는166장이다. 명부200장은 그대로다.
6. **182장 모두가 같은 판본의 POP을 비교한다는 강한 주장은 아직 방어할 수 없다.** 그러나 지속9장을 보류한173장 수준 비교와182·166장 기술통계를 함께 공개하는 제한적 외부 검증은 가능하다. 정확한 일별 공급 반응, 미확인 판본9장의 POP, 공식 과거 진실값 검증까지 해결됐다고 쓰면 안 된다.

## 7. 원고와 수정 필요 여부

Methods에는 출처별 식별자 공개 수준, 공식 현재/과거 값 구분, 실제 관측시각, 숫자18등급 Total 정의, 고정 QA 기준,182/173/166장 명부를 명시할 수 있다. Results에는 카드별 분포와 지속/일시 불일치 수를 기술통계로 추가할 수 있다. Robustness에는 ‘POP 수준의 대체 출처 대조는 대다수 카드에서 가깝지만 일부 판본 연결과 고빈도 증가량에 불확실성이 남는다’는 제한적 증거를 추가한다.

기존 회귀를 이번에 재추정하지 않았으므로 **정제166장에서도 경제학적 계수가 유지됐다고 주장할 수 없다.** 기존182장 외부 POP 회귀가 전체를 확정 동일판본으로 전제했다면 그 설명은 보완해야 한다. 본 작업은 과거 파일을 고치지 않았고, 교정 Spec을 추측해 대체하지 않았다. 후속 수정은 PokeDATA가 해당 카드의 실제 PSA 매핑을 확인해 주거나 같은 판본의 역사 원본을 확보한 뒤에만 가능하다. 가격곡선 자체에 다른 판본 거래가 섞였다는 새 확정 증거는 이번 검증 범위에서 확보하지 않았으므로 가격을 오염으로 단정하거나 수정하지 않았다.

## 파일 안내

- Card_Identity_POP_Audit.csv: 전182장 판정, 원본값·관측기간·Spec 출처 구분·근거 URL·유지/보류 사유·전체 지표.
- Primary_182_Cards.csv / Conservative_173_Cards.csv / Strict_166_Cards.csv: 동일 기본 명부에서 정의한 비교 표본.
- Confirmed_Exclusions_B.csv: 현재0행인 직접 입증 오류 명부. Unresolved_Cards_C.csv: 미해결16장.
- Historical_Comparable_Endpoints.csv, Priority_Six_Original_POP_Records.csv, data/: 원본 관측과 비교 수치 추적. 추가 관측/가격을 만들지 않았다.
- Evidence_Register.csv, Alternate_Variant_Candidates.csv, evidence/: 공식/업체 근거와 대안 후보. 현재 POP과 과거 POP을 분리.
- Sample_Level_Comparison.csv, Sample_Increment_Comparison.csv, Total_POP_Definition_Check.csv: 회귀 없는 기술통계.
- reproducibility/: 실행 코드·고정 명세·독립 점검·원본 전후SHA·최종 검증 로그.

공식 전체 POP/Spec 표는 로그인으로 연결돼 공개 인증서·링크 범위만 사용했고 접근제한을 우회하지 않았다. API키·쿠키·인증토큰을 기록하지 않았다.
'''
    (O/'Identity_POP_Validation_Report.md').write_text(report,encoding='utf-8')
    (O/'README.md').write_text('''# 카드·판본·POP 검증 결과

먼저 Identity_POP_Validation_Report.md를 읽으세요. 직접 입증된 오류0장이라는 수치는 오류 부재의 증명이 아닙니다. C16장이 미해결이며 주 명부182장은 이를 포함합니다.

비교 명부: Primary_182_Cards.csv(182), Conservative_173_Cards.csv(지속9장 보류), Strict_166_Cards.csv(큰 미해결16장 보류). 엄격 표본도 내부 PokeDATA Spec 연결을 전부 독립 인증한 표본은 아닙니다.

수치 비율은 0~1 단위이며 빈 숫자 셀은 결측입니다. 차이는 CollectHolo−PokeDATA, 상대차는 절대차/max(양쪽 POP)입니다. 모든 CH 관측은 data/Comparison_With_Sample_Flags.csv에 보존돼 있고 pd_within_window=False 행의 PD는 결측입니다. 가격은 포함하지 않습니다.

재현: 번들 Python(pandas/numpy)으로 reproducibility/prepare.py, evidence.py, finalize.py 순서로 실행합니다. prepare.py의 W/R/O 경로가 현재 환경 기준이며 코드3개와 PROTOCOL.md를 같은 디렉터리에 두고 W/work/identity_pop_audit에 해당 소스가 있도록 하세요. 파일을 이동했다면 경로만 설정하고 명세의 수치 기준을 바꾸지 마세요. 새 실행에는 새 출력 디렉터리를 사용하세요. 과거 웹 관측은 실시간 재조회하는 코드가 아니라 검증 당시 공개 관측을 보존한 기록입니다. JSON 원본의 전체18등급 ffill은 변경기록의 상태 복원이며 최초 상태 전/마지막 전체 이벤트 후를 채우지 않습니다.

기존 원본과 과거 연구 산출물은 수정하지 않았으며 경제학적 회귀는 실행하지 않았습니다. input_integrity_check.csv와 final_validation.json을 참조하세요.
''',encoding='utf-8')
    manifest=[dict(relative_path=str(p.relative_to(O)),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(O.rglob('*')) if p.is_file() and p.name!='output_manifest.csv']
    save(pd.DataFrame(manifest),'reproducibility/output_manifest.csv')
    print(json.dumps(validation,ensure_ascii=False,indent=2))
    print(short.to_string(index=False))
