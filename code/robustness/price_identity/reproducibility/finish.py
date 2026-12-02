from prepare import *
import shutil

def mdtable(d):
 def clean(x):return ('' if pd.isna(x) else str(x)).replace('|','/').replace('\n',' ')
 return '| '+' | '.join(d.columns)+' |\n| '+' | '.join(['---']*len(d.columns))+' |\n'+'\n'.join('| '+' | '.join(clean(x) for x in row)+' |' for row in d.itertuples(index=False,name=None))

if __name__=='__main__':
 m=pd.read_csv(O/'evidence/Target9_Manifest.csv',dtype=str)
 ss=pd.read_csv(O/'evidence/Original_Target9_Sales_Whitelist.csv',dtype={'listing_id':str,'record_id':str,'cert_number_candidates':str}).fillna({'cert_number_candidates':''})
 # Only the three requested price grades enter the warning counts below.
 ss=ss[ss.grade.isin([0,9,10])].copy();ss['sale_time']=pd.to_datetime(ss.date_sold,utc=True)
 cov=pd.read_csv(O/'evidence/Original_Price_Coverage.csv');comparison=pd.read_csv(O/'evidence/Live_Alternate_Price_Comparison.csv')
 pages=pd.read_csv(O/'evidence/Live_Page_Observations.csv',dtype={'pokedata_card_id':str});certs=pd.read_csv(O/'evidence/Official_Transaction_Identity_Evidence.csv',dtype=str)
 # One official similar-item row was observed when binding an already-open
 # certificate tab; the exact observation second was not captured. Preserve
 # the observed date rather than inventing a timestamp.
 certs.loc[certs.evidence_id.eq('OFFICIAL-SALE-LINK'),'checked_at_UTC']=''
 certs['checked_on_KST']='2026-11-18';save(certs,'evidence/Official_Transaction_Identity_Evidence.csv')
 # The direct chain uses an exact public listing/date/price/grade match, not
 # just similar price levels or similar POP numbers.
 sale=ss[ss.listing_url.eq('https://www.ebay.com/itm/128165021805')]
 assert len(sale)==1
 s=sale.iloc[0];assert s.Sample_ID=='JP-033' and s.grade==10 and s.sold_price==44 and str(s.sale_time.date())=='2026-11-05'
 correct=ss[ss.cert_number_candidates.str.split(';').map(lambda a:'59160793' in a)]
 assert len(correct)==1 and correct.iloc[0].Sample_ID=='JP-033' and correct.iloc[0].grade==10
 evidence=[]
 for kind,z,cert,spec,lim in [('MATCHING_ORIGINAL',correct.iloc[0],'59160793','3253982','One matching original transaction does not certify all curve inputs'),('DIFFERENT_EDITION_TRANSACTION_LINK',s,'61753863','4302255','Other-edition transaction attached to original response; curve inclusion/weight not established')]:
  evidence.append(dict(evidence_type=kind,Sample_ID='JP-033',assigned_spec_id='3253982',observed_official_spec_id=spec,cert=cert,official_cert_url=f'https://www.psacard.com/cert/{cert}/psa',listing_id=z.listing_id,listing_url=z.listing_url,date=z.sale_time,grade=z.grade,sold_price=z.sold_price,title=z.title,record_id=z.record_id,original_source=z.source_file,inside_cost_research_through_2026_10_31=bool(z.sale_time<=pd.Timestamp('2026-10-31',tz='UTC')),aggregate_curve_contamination_proven=False,scope=lim))
 save(pd.DataFrame(evidence),'evidence/Verified_Transaction_Chains.csv')
 summaries=[]
 for row in m.to_dict('records'):
  sid=row['Sample_ID'];z=ss[ss.Sample_ID.eq(sid)];cv=cov[cov.Sample_ID.eq(sid)];cm=comparison[comparison.Sample_ID.eq(sid)]
  pp=pages[pages.Sample_ID.eq(sid)];tp=pp[pp.kind.eq('target')].iloc[0];ap=pp[pp.kind.eq('alternate')].iloc[0]
  warning=z[z.explicit_unlimited_title];charwarn=z[z.other_charizard_title]
  intervals=[]
  for series in ['Raw','PSA9','PSA10']:
   q=cv[cv.series.eq(series)].iloc[0];intervals.append(f'{series}: {q["first"][:10]}~{q["last"][:10]}, N={q.n}')
  duplicate='; '.join(f'{ {0:"Raw",9:"PSA9",10:"PSA10"}[int(q.grade)]} {int(q.exact_n)}/{int(q.overlap_n)} 동일' if q.overlap_n else f'{ {0:"Raw",9:"PSA9",10:"PSA10"}[int(q.grade)]} 비교불가' for q in cm.itertuples())
  if sid=='JP-033':
   verdict='B';reason='원판 응답 거래128165021805(2026-11-05,$44,PSA10)가 공식 판매 링크 및 인증서61753863상 Set2 Spec4302255로 확인됨. 원판 일치 인증서59160793도 있음.'
   scope='다른 판본 판매기록 연결 확인. 시장가 전체곡선 산입/비중은 미확인.'
   impact='확인된 혼용거래는2026-10-31 연구종료 이후. 연구기간내 제목혼용 의심은 남지만 이미 사용한 시장가·CCR·비용계수 오염은 확정하지 않음.'
   txurls='https://www.psacard.com/cert/59160793/psa;https://www.psacard.com/cert/121431379/psa;https://www.psacard.com/cert/61753863/psa'
  elif len(warning):
   verdict='C';reason=f'대상 원본의 Raw/9/10 판매목록에 Unlimited 표기 {len(warning)}건. 판매자 제목/분류가 잘못됐을 수도 있어 실제 판본 오류는 미확정. 거래 인증번호를 확보하지 못함.'
   scope='제목과 페이지 판본 사이의 충돌 확인; 실제 거래품·시장가곡선 구성 검증 부족.'
   impact='Raw 또는 PSA가격 혼용이면 프리미엄·CCR·변동성에 영향 가능. 방향·크기·발생 여부 미확인. 원본 유지하고 표시만 함.';txurls=''
  else:
   verdict='D';reason='대상 페이지/메타데이터는1st Edition이며 반대판본 확정거래는 찾지 못했으나 공식 인증번호로 거래품을 검증할 자료 부족.'
   if sid=='JP-006':reason+=' Unlimited 대체페이지는 No Recent Sales 및 가격응답0행.'
   if sid=='JP-008':reason+=' Unlimited 대체페이지 PSA9 없음; 그쪽 Raw 판매제목1건은1st Edition으로 표기돼 있으나 대상 곡선의 오류 근거로 전이하지 않음.'
   scope='자료 부족. 가격 판본 일치 또는 오류 부재를 인증하지 않음.'
   impact='가격·프리미엄·CCR에 확인된 오염을 제시할 수 없지만 전체 곡선 판본 정확성도 미검증. 자동 제외/대체하지 않음.';txurls=''
  summaries.append(row|dict(PokeDATA_displayed_card=Path(row['PokeDATA_URL']).name.replace('+',' '),PokeDATA_card_id=tp.pokedata_card_id,PokeDATA_page_checked_at_UTC=tp.checked_at_UTC,PokeDATA_metadata_release_date=tp.release_date_from_public_provider_metadata,alternate_url=ap.url,alternate_card_id=ap.pokedata_card_id,original_price_confirmation_scope='; '.join(intervals),actual_curve_transaction_composition_verified=False,alternate_comparison_scope='Naturally loaded page0 only; exact overlapping dates; no interpolation; not full alternative history',duplicate_summary=duplicate,any_entire_overlapping_series_identical=bool(cm.full_overlap_identical.any()),same_transaction_listing_in_current_page0=0,original_selected_grade_sales_rows=len(z),unlimited_title_warnings=len(warning),unlimited_title_warnings_by_grade=json.dumps(warning.groupby('grade').size().to_dict()),other_charizard_title_warnings=len(charwarn),verdict=verdict,verdict_scope=scope,reason=reason,official_transaction_cert_urls=txurls,prior_official_metadata_cert_url=row['official_cert_prior_audit'],official_metadata_proves_curve_composition=False,impact_on_existing_analysis=impact,keep_original_files=True,automatically_excluded=False,new_regression=False))
 a=pd.DataFrame(summaries);save(a,'PokeDATA_Price_Identity_Audit_Cards.csv')
 assert set(a.Sample_ID)==set(IDS) and a.verdict.value_counts().to_dict()=={'C':6,'D':2,'B':1}
 # Existing warning counts are not error rates or unique-card counts.
 warns=ss[ss.explicit_unlimited_title|ss.other_charizard_title].copy()
 warns['warning_is_not_confirmed_edition_error']=True;save(warns,'evidence/Title_Warnings_Requested_Grades.csv')
 browselimit=[dict(url='https://www.ebay.com/itm/376910983832',status='Browser Error Page; no certificate/image available',Sample_ID='JP-004'),dict(url='https://www.ebay.com/itm/267023444073',status='Web read unavailable; not further pursued in bounded audit',Sample_ID='JP-007')]
 save(pd.DataFrame(browselimit),'evidence/Access_Limitations.csv')
 before=pd.read_csv(O/'reproducibility/input_hashes_before.csv');after=snapshot();save(after,'reproducibility/input_hashes_after.csv')
 hv=before.merge(after,on='path',how='outer',suffixes=('_before','_after'),indicator=True);hv['unchanged']=hv._merge.eq('both')&hv.sha256_before.eq(hv.sha256_after)&hv.bytes_before.eq(hv.bytes_after)
 save(hv,'reproducibility/input_integrity_check.csv');assert hv.unchanged.all()
 table_rows=[]
 for r in a.to_dict('records'):
  table_rows.append({'Sample_ID / Spec':r['Sample_ID']+' / '+r['PSA_Spec_ID'],'지정 카드·연도·세트·번호·판본':r['Card_Title']+'; '+r['release_year_from_official_label']+'; '+r['Set']+'; '+r['Card_Number']+'; '+r['designated_edition'],'실제 확인 범위':r['original_price_confirmation_scope'],'다른 판본 중복':r['duplicate_summary'],'판정·근거':r['verdict']+': '+r['reason'],'확인 URL':'[대상]('+r['PokeDATA_URL']+') [대체]('+r['alternate_url']+') [공식 메타데이터]('+r['prior_official_metadata_cert_url']+')'+(' [원판 거래 인증서](https://www.psacard.com/cert/59160793/psa) [Set2 거래 인증서](https://www.psacard.com/cert/61753863/psa)' if r['Sample_ID']=='JP-033' else ''),'기존 분석 영향':r['impact_on_existing_analysis']})
 cc=comparison[comparison.overlap_n.gt(0)]
 report=f'''# PokeDATA 가격 데이터 카드 판본 정합성 간이 검증

확인일:2026-11-18(한국시간). JP-001~008과JP-033의9장만 조사했다. 새 회귀, 가격·POP·수수료·명부 수정, 카드 제외/대체는 하지 않았다.

## 답변 요약

**9장 전체에 대해 가격 오류가 확인된 것은 아니다. JP-033에서는 다른 판본 판매기록의 연결이1건 직접 확인됐다.** 다만 B판정의 범위는 원판 가격응답에 Set2 거래가 붙어 있다는 사실이며, 그 거래가 시장가곡선 산식에 실제 들어갔는지·얼마나 영향을 줬는지까지 입증한 것은 아니다. 확인 사례는2026-11-05로 기존 비용연구 종료일2026-10-31 이후다. 따라서 기존 연구기간 가격 전체 또는 비용 결과가 오염됐다고 확정하지 않는다.

나머지는 **C6장(JP-001~005,JP-007), D2장(JP-006,JP-008)**이다. A0은 정상 카드가0이라는 뜻이 아니라 이번 제한된 확인만으로 실제 곡선 거래구성의 판본 일치를 적극 인증하지 않았다는 뜻이다. D는 오류 확인이 아니라 자료 부족이다.

## 확인 방식과 제한

최종200장 명부의 지정9장과 기존 카드별 원본JSON의 `ebay_avg` Raw(grade0)·PSA9·PSA10 전 관측을 읽었다. 기존 연구에서 쓰는 이 가격곡선과 판매목록 `transactions`를 구별했다. 가격곡선 관측수는 개별 거래수나 서로 독립적인 관측수가 아니다. 업체가 전달한 변하지 않는 값도 그대로 보존했고 새 값을 채우지 않았다. 원 명부에는 별도의 연도 열이 없어 표의 연도는 앞선 공식 PSA라벨 검증에서 확인한 값을 명시해 사용했다.

현재 PokeDATA18개 대상/대체 페이지를 정상 브라우저 탐색으로 확인하고, 각 페이지가 자연스럽게 요청한 가격응답 page0의 eBay곡선만 비교했다. 대상은 각365개/등급, 대체판본은0~365개/등급이다. 같은 실제 응답 날짜끼리만 비교했고 대체판본 전체 과거기간을 새로 수집하지 않았다. 반대판본 카드는 이름·세트·번호·언어를 사이트가 반환한 메타데이터로 구별했다. PokeDATA card_id와 명부 PSA Spec ID는 서로 다른 식별자다.

비교 가능한 {len(cc)}개 카드·등급 구간 중 **구간 전체가 정확히 같은 가격곡선은0개**다. JP-003PSA10의4일,JP-005PSA10의11일,JP-008Raw의1일은 일부 날짜 값만 같았다. 이런 일부 일치는 판본 혼용의 증거로 쓰지 않았다. 반대로 곡선이 다르다는 사실도 각 곡선의 모든 거래가 올바른 판본임을 보증하지 않는다. 현재 page0 거래목록 사이에서 같은 listing ID가 양쪽에 동시에 나온 사례도 없었으나, 전체 판매이력의 중복 부재로 확대하지 않았다.

공식 PSA 인증서로 명부의 카드를 확인한 근거와 실제 판매물의 인증서를 확인한 근거를 분리했다.8장 일본판1st Edition의 공식 링크는 앞선 메타데이터 검증 근거를 재사용했으며 그 인증서가 이번 판매목록의 실제 거래품이라는 뜻은 아니다. 개별 거래 인증서의 직접 대조는JP-033에서2건 확보했다. 다른 카드의 원본 제목에는 인증번호가 없었고, 시험한 eBay 과거 판매페이지도 접근 오류가 있어 거래품 사진/번호를 더 확인하지 못했다. 이를 억지로 채우거나 조사 범위를200장으로 넓히지 않았다.

## 카드별 결과

아래의 중복 표기는 `같은 가격 날짜 수/비교 가능한 날짜 수`다. 비교불가는 대체판본 응답에 해당 등급이 없다는 뜻이며0가격으로 처리하지 않았다. 카드별CSV에는 별도 열로 확인범위·시각·URL·판정범위·영향을 모두 저장했다.

{mdtable(pd.DataFrame(table_rows))}

## JP-033의 직접 확인된 연결 사슬

1. 보존 원본의 원판 card_id44890 가격응답에 record_id38217032, eBay listing128165021805,2026-11-05,PSA10,$44가 있다. 제목도 ‘CHARIZARD VMAX STARTER SET 2’다. 원본 경로와 실제 레코드는 Verified_Transaction_Chains.csv에 보존했다.
2. [공식 Set2 인증서121431379](https://www.psacard.com/cert/121431379/psa)의 공개 ‘Sales of Similar Items’에 같은 listing128165021805,11/05/26,$44,PSA10이 있으며 인증번호61753863으로 연결됐다. 날짜·가격·등급·listing ID가 모두 일치한다.
3. [공식 인증서61753863](https://www.psacard.com/cert/61753863/psa)은2020 Charizard VMAX Starter Set **2**,#001,PSA10이며 [Spec4302255](https://www.psacard.com/spec/psa/4302255)로 연결된다. 지정 원판 [Spec3253982](https://www.psacard.com/spec/psa/3253982)와 다르다. 단순히 가격이 비슷하거나 판매제목만 다른 것에 의존한 판정이 아니다.
4. 반면 원본의2024-01-01,$36,PSA10 거래 제목에 적힌 [인증서59160793](https://www.psacard.com/cert/59160793/psa)은 지정 원판 Spec3253982와 일치했다. 그러므로 모든 거래가 Set2라고 단정하지 않는다.

이는 **판매기록 연결의 B**이며 전체 가격곡선의 오염 비중·방향·기간에 대한 B가 아니다. `transactions`에 포함됐다는 사실과 `ebay_avg` 산식에 포함됐다는 사실을 동일시하지 않는다. 특히 명확한 불일치 사례는 기존 분석 종료일 이후이므로 연구기간 내 시장가·CCR·가격하방 결과의 오류가 이1건으로 입증됐다고 말하지 않는다. 연구기간 안에도 Set2/다른 번호를 시사하는 제목들이 있지만, 그 제목만으로 실제 물품이나 곡선산입을 확정하지 않았다.

## 기존 200장 연구에서 이9장의 가격 데이터를 계속 사용하는 데 확인된 문제가 있는가?

**JP-033의 판매기록 연결에는 확인된 문제가 있다. 그러나 이번 점검만으로 기존 분석기간의9장 가격곡선이 잘못됐다고 확정하거나 모두 정상이라고 보증할 수는 없다.**6장은 판본과 충돌하는 판매자 제목 때문에 C,2장은 거래식별 자료 부족으로 D다. 그 경고건수는 잘못된 판본의 비율·고유 카드수·시장가 산입비중이 아니다.

따라서 기존200장 명부·원본·결과는 유지하고 이번 품질표시를 함께 남긴다. 이미 수행한191장 POP 민감도는 이9장을 보류했을 때의 결과 비교이며 실제 가격 판본을 독립적으로 인증하는 절차는 아니다. Raw 또는 PSA가격에 혼용이 있으면 프리미엄·CCR·변동성·비용연구에 영향을 줄 수 있지만, 이번에는 계수 영향이나 방향을 새로 추정하지 않았다. 확정된 판매기록 문제의 원본을 고치거나 원인 미확인 카드를 임의 제외/대체하지 않았다.

## 보존과 파일

기존 입력·가격·POP·수수료·명부·회귀결과 {len(hv):,}개 파일을 전후SHA-256으로 확인했고 변경0개다. 원본가격 관측·원본판매목록의 필요한 필드, 대체판본 비교범위/지표, 공식 증거사슬은evidence/에 있다. 현재 대체페이지 전체JSON을 추가 수집·보존한 것은 아니며, 비교값과 기간 및 FNV 전송검증을 남겼다.27개 카드·등급 지표는 브라우저 계산값과 로컬 기록의 checksum이 일치했다. API키·쿠키·인증토큰·계정정보는 출력/저장하지 않았다. PSA 보안확인은 정상 완료를 기다렸고 CAPTCHA를 풀거나 제한을 우회하지 않았다.

- PokeDATA_Price_Identity_Audit_Cards.csv:9장 판정·범위·식별정보·가격기간·URL·영향.
- evidence/Original_Price_Coverage.csv:Raw/PSA9/PSA10별27행 원본 관측범위.
- evidence/Live_Alternate_Price_Comparison.csv:현재 page0에서 확인한27개 제한 구간 비교.
- evidence/Verified_Transaction_Chains.csv:일치 원판거래와 다른판본 연결거래의 구분.
- reproducibility/:원본해시·비교 검증·생성 코드. 새 회귀 없음.
'''
 (O/'PokeDATA_Price_Identity_Audit.md').write_text(report,encoding='utf-8')
 for p in Path(__file__).parent.glob('*.py'):shutil.copy2(p,O/'reproducibility'/p.name)
 val=dict(date_KST='2026-11-18',targets=9,verdicts=a.verdict.value_counts().to_dict(),B_scope='One different-edition transaction association; not whole curve',confirmed_different_edition_sale_date='2026-11-05',confirmed_sale_inside_original_cost_window=False,comparable_card_grade_segments=len(cc),fully_identical_segments=int(cc.full_overlap_identical.sum()),new_regressions=0,automatic_card_exclusions=0,source_files_checked=len(hv),source_files_changed=int((~hv.unchanged).sum()),browser_metrics_transfer_verified=True)
 (O/'reproducibility/validation.json').write_text(json.dumps(val,ensure_ascii=False,indent=2))
 manifest=pd.DataFrame([dict(path=str(p.relative_to(O)),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(O.rglob('*')) if p.is_file() and p.name!='output_manifest.csv']);save(manifest,'reproducibility/output_manifest.csv')
 print(json.dumps(val,ensure_ascii=False,indent=2));print(a[['Sample_ID','verdict','unlimited_title_warnings','other_charizard_title_warnings','duplicate_summary']].to_string(index=False))
