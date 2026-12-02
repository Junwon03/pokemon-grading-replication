from pathlib import Path
import json, shutil, hashlib
import pandas as pd

O=Path('@DESKTOP@/Pokemon_Paper_Preparation_2026-11-15')
C=Path('@DESKTOP@/Pokemon_Cost_Floor_Analysis_2026-11-14')
S=Path('@DESKTOP@/PokeDATA_200_History_2026-11-13')
F=Path('@DESKTOP@/PSA_Historical_Grading_Fees_2022_2026')
def write(name,s):(O/name).write_text(s.strip()+'\n',encoding='utf-8')
def read(name):return pd.read_csv(O/'tables'/name)
def md(df):
 def cell(v):
  if pd.isna(v):return '—'
  if isinstance(v,float):return f'{v:.6g}'
  return str(v).replace('|','/').replace('\n',' ')
 return '| '+' | '.join(map(str,df.columns))+' |\n| '+' | '.join(['---']*len(df.columns))+' |\n'+'\n'.join('| '+' | '.join(cell(v) for v in row)+' |' for row in df.itertuples(index=False,name=None))
audit=json.loads((O/'audit/measurement_audit.json').read_text())
updates=read('price_update_summary.csv');study=updates[updates.period=='study_2022_2026'].copy()
for c in ['changed_fraction','unchanged_fraction','rows_in_30plus_run_fraction']:study[c]=study[c].map(lambda x:f'{100*x:.2f}%')
updatetable=md(study[['series','valid_adjacent_days','changed_days','changed_fraction','unchanged_fraction','rows_in_30plus_run_fraction','longest_constant_run_days']].rename(columns={'series':'시계열','valid_adjacent_days':'유효 전일 비교','changed_days':'값 변경일','changed_fraction':'변경 비중','unchanged_fraction':'동일값 비중','rows_in_30plus_run_fraction':'30일 이상 정체구간 소속 비중','longest_constant_run_days':'최장 동일값 관측일수'}))
provenance=pd.read_csv(O/'audit/capture_provenance_inventory.csv');missing=', '.join(provenance.loc[~provenance.has_capture_timestamp,'Sample_ID'])
overlap=read('same_card_month_grade_overlap.csv').query("benchmark=='Strict' and service=='Value Bulk'").iloc[0]
primary=read('primary_regression_results_unchanged.csv');t2=read('table2_complete_primary_and_trends.csv');rob=read('Robustness_Results_unchanged.csv')
prsig=primary[primary.p_holm.lt(.05)].iloc[0]
sigtrend=t2[(t2.panel=='card_trends')&(t2.service=='Super Express')&(t2.grade==9)&(t2.model=='CCR')&(t2.outcome=='return')&(t2.horizon_months==3)].iloc[0]
precision=read('value_bulk_precision_example_unchanged.csv')
sources=[
 ('L01','Jamal, K.; Sunder, S.','2011','Is mandated independence necessary for audit quality?','Accounting, Organizations and Society 36(4–5), 284–292','10.1016/j.aos.2011.03.001','https://spinup-000d1a-wp-offload-media.s3.amazonaws.com/faculty/wp-content/uploads/sites/53/2019/06/175.PublishedBaseballCardsAOSOct2011.pdf','published PDF full text and tables read; pp286/289/290 visually checked'),
 ('L02','Jin, G. Z.; Kato, A.','2006','Price, quality, and reputation: evidence from an online field experiment','RAND Journal of Economics 37(4), 983–1005','10.1111/j.1756-2171.2006.tb00067.x','https://onlinelibrary.wiley.com/doi/10.1111/j.1756-2171.2006.tb00067.x','publisher abstract and issue citation; full text not accessed'),
 ('L03','Dranove, D.; Jin, G. Z.','2010','Quality Disclosure and Certification: Theory and Practice','Journal of Economic Literature 48(4), 935–963','10.1257/jel.48.4.935','https://www.aeaweb.org/articles?id=10.1257/jel.48.4.935','publisher abstract and citation; full text requires access'),
 ('L04','Hayes, A. S.','2019','Bitcoin price and its marginal cost of production: support for a fundamental value','Applied Economics Letters 26(7), 554–560','10.1080/13504851.2018.1488040','https://adamhay.es/wp-content/uploads/2019/02/Hayes-AEL-2018.pdf','author-hosted published online-first PDF read; online 2018, issue 2019'),
 ('L05','Kristoufek, L.','2020','Bitcoin and its mining on the equilibrium path','Energy Economics 85, 104588','10.1016/j.eneco.2019.104588','https://www.sciencedirect.com/science/article/pii/S0140988319303834','publisher indexed abstract, highlights and method preview; direct HTML403, full text not accessed'),
 ('L06','Marthinsen, J. E.; Gordon, S. R.','2022','The price and cost of bitcoin','Quarterly Review of Economics and Finance 85, 280–288','10.1016/j.qref.2022.04.003','https://www.sciencedirect.com/science/article/abs/pii/S1062976922000473','publisher indexed abstract/highlights; author-submitted arXiv abstract confirms accepted journal and DOI; full text not accessed')]
pd.DataFrame(sources,columns=['source_id','authors','year','title','journal','doi','url','verified_access_level']).to_csv(O/'evidence/Literature_Sources.csv',index=False,encoding='utf-8-sig')

write('Literature_Comparison.md',r'''
# 선행연구 직접 비교

검토일: 2026-11-15. 직접 읽은 범위와 서지·초록만 확인한 범위를 아래에서 구별한다. 추가 논문은 동료심사 학술지 게재 5편이다. 이번 검토는 체계적 문헌고찰이나 전 문헌의 부재 증명이 아니다.

## Jamal & Sunder(2011): 본문·표 확인

[출판 PDF](https://spinup-000d1a-wp-offload-media.s3.amazonaws.com/faculty/wp-content/uploads/sites/53/2019/06/175.PublishedBaseballCardsAOSOct2011.pdf), *Accounting, Organizations and Society* 36(4–5):284–292, [DOI](https://doi.org/10.1016/j.aos.2011.03.001). 원문 9쪽을 확보하고 Table 1·4·5를 시각 확인했다. 아래 페이지는 인쇄 쪽수다.

| 비교축 | 원문에서 확인한 내용 | 우리 연구의 추가 범위 |
| --- | --- | --- |
| 질문 | 감사 독립성이 품질에 필수인지, 교차판매·엄격성의 역할(p284–285,291–292) | 공식 인증료 기준의 가격차·후속 관측패턴 |
| 표본 | 2004-08-19~09-03 eBay 신인 야구카드 12,290건 중 발행연대 층화 1,000건(Table4,p289) | 포켓몬 200종의 불균형 종단 패널 |
| 가격 | 감정품 판매가와 Beckett 2004-08 가이드 평균 비감정가를 카드종류별 매칭(p289) | Raw·9·10 제공업체 곡선. 동일 실물의 전후 매칭은 아님 |
| 수수료 | 게시된 최저 단품 감정료 사용, 속도·묶음 차이 인정(Table1,p286;주7,p289) | 역사적 서비스·가액·회원·수량·중단·행사 조건 |
| 비용 차감 | 순수익률=(감정품가−가이드가−최저감정료)/가이드가(Table4,p289) | 서비스별 CCR·관측 하회 빈도·지속 구간 |
| 구조 | 순수익률을 발행연도·등급·감정기관에 회귀(Table5,p290). 발행연도는 관측시점 추세가 아님 | 카드·월 FE, 카드 추세, 1·3·6개월 후속 결과 |
| 관찰 | PSA 전체 gross238%, net−2%; 2000년대 PSA10 net25%, PSA9 net−50%(Table4,p289). 엄격한 기관의 보상과 교차판매 우위 논의(p291–292) | 등급 간 비용 충당 차이 자체는 최초 발견으로 주장 불가 |
| 한계 | 감정기관·카드 자기선택 인정(p289). 같은 실물의 감정 전후 실험 아님 | 품질·자격 선택 한계 유지. POP·지속·후속 동학이 비교대상 논문과의 증분 |

Table3B(p288)의 212장 순환 감정 실험은 **Jin et al.(2008)의 결과를 가져온 것**이다. 논문 초록의 field experiment 표현을 근거로 자체 1,000건 표본 전체를 무작위 실험이라고 부르면 안 된다. Table4의 기관별 총괄 패널과 등급·발행연대 하위 패널은 서로 다른 집계다. 원문의 순수익률도 실제 개인의 완전한 실현 투자수익률로 받아들이지 않는다.

## 추가 게재 논문 5편

| 문헌·검증 범위 | 질문·자료 | 방법 | 핵심 발견 | 본 연구와의 차이 |
| --- | --- | --- | --- | --- |
| [Jin & Kato(2006)](https://onlinelibrary.wiley.com/doi/10.1111/j.1756-2171.2006.tb00067.x), RAND J Econ37(4):983–1005. 출판사 초록·서지 | 온라인 경매의 판매자 주장·평판·가격·품질. 실제 야구카드를 구입하고 전문가 감정 | 온라인 현장 실험과 품질 확인 | 높은 품질 주장이 더 좋은 품질을 보장하지 않음. 평판은 선의의 판매자 식별에 도움을 주지만 완료 거래의 품질 보장과 다름 | Raw 비교품의 잠재 품질을 현재 연구가 통제하지 못한다는 경고. 역사적 PSA 비용·POP 패널 연구는 아님 |
| [Dranove & Jin(2010)](https://www.aeaweb.org/articles?id=10.1257/jel.48.4.935), JEL48(4):935–963. 출판사 초록·서지 | 품질 공개·인증의 이론과 실증 문헌 | 공개 유인·인증기관·소비자와 판매자 반응을 검토 | 인증은 정보와 행동의 문제이며 정확성·편향과 측정이 중요 | 인증료를 물리적 생산원가와 동일시하는 근거가 아님. 본 연구는 제한된 시장에서의 응용 증거 |
| [Hayes(2019;온라인2018)](https://adamhay.es/wp-content/uploads/2019/02/Hayes-AEL-2018.pdf), AEL26(7):554–560. PDF 본문 | BTC 가격과 채굴 한계생산비 모형. 2013-06-29~2018-04-27 | 기술효율·난이도·전력비 가정을 사용한 비용모형, 회귀·VAR/Granger 분석 | 비용모형과 가격의 연결 및 기본가치 지지로 해석 | 가정한 운영비와 사적 인증요금은 다른 변수. 시계열 예측 검정이 구조적 인과효과는 아님 |
| [Kristoufek(2020)](https://www.sciencedirect.com/science/article/pii/S0140988319303834), Energy Econ85:104588. 출판사 초록·하이라이트·방법 미리보기 | BTC 가격과 추정 운영 채굴비의 장단기 연결 | 공적분·벡터오차수정 | 장기 관계가 있고 비용이 가격에 수개월~1년 걸쳐 조정. 역방향은 약함 | 비용과 가격의 동행을 비용이 가격을 떠받치는 인과증거로 읽을 수 없음을 보여 줌 |
| [Marthinsen & Gordon(2022)](https://www.sciencedirect.com/science/article/abs/pii/S1062976922000473), QREF85:280–288. 출판사 초록·하이라이트, [저자 제출본 서지](https://arxiv.org/abs/2204.13102) | BTC 비용과 가격의 방향 및 가격 하한 주장 | 경제이론에 따른 메커니즘 설명 | 저자들은 채굴비가 가격의 하한을 보장하지 않으며 비용이 가격을 따른다고 논의 | BTC 문헌 자체도 합의된 비용 하한을 제시하지 않음. BTC를 성공한 대조군으로 놓아서는 안 됨 |

Jin & Kato 출판사 화면의 온라인 등록일(2010)과 학술지 호의 출판연도(2006)를 혼동하지 않았다. Hayes도 온라인 선게재 연도와 최종 권·호 연도를 구별했다. 접근하지 못한 원문의 표 번호·표본 수·추정계수는 기재하지 않았다. 출판사 403을 우회하지 않았고 서지·초록의 공개 확인 범위만 사용했다.

## 우리 자료가 추가하는 것

역사적 공식 요금을 서비스 자격과 함께 보존하고, 같은 카드의 여러 날짜에서 가격차와 누적 인증 완료 상태를 연결했다. 비용 기준선 아래의 관측 빈도뿐 아니라 검열된 연속 월말 상태, 후속 가격·POP, 시간 추세와 명시적인 다중검정 결과를 함께 제시한다. 이러한 **자료 결합과 동학의 검증**이 위 비교대상보다 추가된 부분이다. 인증료를 차감한 프리미엄 계산이나 높은 등급의 더 큰 보상 자체를 새 이론·최초 증거로 주장하지 않는다.

다만 자료를 더 결합했다는 사실만으로 경제적 식별이 좋아지는 것은 아니다. 역사적 요금 공백, 곡선의 정의, 감정 전 잠재 품질과 등급확률이 미관측이라는 한계가 남는다. 5편과의 비교는 '세계 최초'를 증명하지 않는다.

보존: `evidence/literature/`의 원문·추출문·표 페이지 이미지, `evidence/Literature_Sources.csv`의 DOI·접근 수준. 원문 PDF 보존은 증거 확보이며 긴 원문 전재를 보고서에 포함하지 않았다.
''')

write('Novelty_Assessment.md',r'''
# 독창성과 주장 범위

## 독립적 판단

현재 연구는 **인증비용에 대한 새로운 일반이론이나 인과적 비용 하한 검정이 아니다.** 역사적 공식 인증료의 조건과 시장에서 표시되는 등급별 가격차를 연결한 종단 응용연구로서 기여할 여지는 있다. 데이터 구축의 수고와 학술적 독창성은 따로 평가해야 한다.

| 구분 | 주장할 수 있는 내용 | 피해야 할 표현 |
| --- | --- | --- |
| 이미 알려진 사실 | 인증품과 비인증품의 가격차, 높은 등급의 더 큰 보상, 감정료 차감 후 보상이 작거나 음수일 가능성 | 감정료를 처음으로 프리미엄에서 뺐다. PSA9와10 차이를 처음 발견했다 |
| 기존 이론의 시장 적용 | 사적 인증료와 사후 거래가격은 다르며, 인증 후 지출은 매몰될 수 있음. 기존 재고와 신규 인증 흐름을 구별 | 생산비용은 보편적으로 무관하다. 인증료가 실제 사회적 한계생산비다 |
| 비교대상 문헌 대비 증분 | 200종의 여러 시점 가격, 역사적 요금·가액 자격·중단·행사, POP의 누적 상태, 하회 관측의 지속 및 후속 결과를 결합 | 자료만 많아지면 비용효과가 독립적으로 식별된다 |
| 현재 실증에서 실제 제시할 발견 | 조건부 서비스 비교에서 PSA9의 미충당 관측이 빈번하고 PSA10은 서비스에 따라 크게 다름. 미래 가격·POP에서 안정적인 공통 지지 패턴은 확보하지 못함 | 실제 제출자의 손실률, 등급의 순수 인과효과, 인증료의 무효성 입증 |

주요 선행연구의 정확한 정의와 쪽수는 `Literature_Comparison.md`에 한 번 정리했다. 새로운 주장은 해당 비교 범위에 한정한다.

## 논문의 중심

가장 방어 가능한 본문 중심은 **'역사적 공식 인증료 대비 등급별 가격차의 조건부 분포와 그 기준선의 제한된 후속 설명력'**이다. 기술통계가 측정 대상에 가장 가깝다. 후속 가격·POP 분석은 비용 기준이 단순한 사후 비교를 넘어 동학과 연결되는지 살펴보는 제한적 검증으로 둔다. 비유의 계수 자체를 논문의 유일한 발견으로 내세우면 이론적 무효성·검정력·측정오차 비판을 견디기 어렵다.

Strict 주 검정 144개에서 Holm 유의는 1개이며, 비용 하방 완화 가설과 반대 부호이고 카드 추세에 민감하다. 이것은 '비용효과가 0'도 '반대 효과가 입증됐다'도 아니다. Sensitivity의 일부 양의 수익률 관계와 고립된 POP 유의도 모두 공개해야 한다. 유의한 계수만 본문으로 골라서는 안 된다.

## 이론적 연결의 정확한 위치

미인증 카드의 감정 결정에는 미관측 등급확률과 감정 완료 뒤 가격, 적격 Raw의 기회비용, 수수료·운송·대기·판매비가 함께 들어간다. 개별 실현 등급의 현재 가격차가 현재 요금 이상이어야 한다는 제약은 기대수익 조건에서 자동으로 나오지 않는다. 이 설명은 새 비용 시나리오를 계산한 것이 아니며, 현 자료의 추정 대상을 제한하는 논리다.

이미 인증된 재고의 재판매에서 현재 감정료는 과거 지출과 다르고, 인증은 실물의 신규 생산과도 다르다. 이 때문에 비용 기준선 하회 관측을 곧바로 일반 생산비용 하한의 반례로 부르면 안 된다. 공급 구조를 원인으로 식별한 시장 간 비교도 아니다.

BTC는 서론과 논의의 짧은 비교 문단에 두는 것이 적절하다. 비용 지지를 제시하는 문헌과 가격→비용 조정을 강조하는 문헌을 함께 소개하고, 본문과 제목의 중심을 포켓몬 자료에 둔다. 두 시장의 비용 지표·가격 측정·분석 설계가 다르므로 계수 크기나 유의성의 직접 우열을 비교하지 않는다.

## 게재 가능성

짧은 응용경제학 논문 초안으로 발전시킬 가치는 있다. 그러나 현재 상태에서 강한 가격 하한·인과 공급 반응을 주장하는 국제학술지 원고는 설득력이 부족하다. 노블티는 제한적이고 측정 정의도 아직 해결되지 않았다. AEL과 유사한 길이는 초점을 좁히는 데 도움이 되지만 게재 가능성을 보장하지 않는다. 가장 치명적인 심사 질문은 '평활화 여부도 모르는 사후 가격곡선과 미관측 등급 선택으로, 무엇을 비용효과라고 식별하는가?'이다.

추가 유의성 탐색을 권하지 않는다. 현 단계의 우선순위는 제공업체의 변수 정의·역사 수정 가능성 확인, 실제로 관측한 대상에 맞는 용어, 모든 기존 검정과 표본 구성을 투명하게 공개하는 것이다. 현 자료로 0효과·인과효과·당시 거래 가능한 수익률을 주장하려면 별도의 설계와 자료가 필요하며, 이번 논문의 범위에서 제외하는 편이 타당하다.
''')

write('PokeDATA_Measurement_Audit.md',f'''
# PokeDATA 측정 타당성 감사

검토일 2026-11-15. 최종 active 200종의 기존 원본을 읽었다. 새 가격·POP 수집, 거래량 분석, 새 회귀는 수행하지 않았다. 기존 파일의 내부 정합성과 시장 변수의 타당성을 구별한다.

## 1. 공식 설명에서 확인한 범위

[공식 PRO 페이지](https://www.pokedata.io/pro)는 역사 가격·PSA Population History와 별도 Sales Volume 기능을 소개하고, [공식 Postman API 문서](https://documenter.getpostman.com/view/16115980/2sA3JF9iWW)를 직접 연결한다. 공개 문서는 계정·검색·세트·가격·Population의 6개 기능을 설명하고, 가격 결과를 서비스·시장별 currency/value로 소개한다. **그 설명이 연구의 역사적 `ebay_avg` 생성 알고리즘을 정의하지는 않는다.**

[공식 Help Center](https://www.pokedata.io/help)는 현재 배송·반품·매매 정책 중심이다. 확인한 공개 문서에서 역사 가격의 평균 창, 가중치, 평활화, 이상치 기준, 무거래일 처리, 과거 수정 정책을 찾지 못했다. '문서에 없다'는 것은 '해당 처리가 없다'는 뜻이 아니다. 검색 과정의 FAQ 주소는 접근되지 않았고, 공급업체 외 다른 가격서비스 설명은 PokeDATA 정의로 사용하지 않았다.

Postman HTML은 일반 브라우저용 공개 문서다. 도구에서 시간초과가 난 뒤 공개 페이지가 자체 연결한 공개 문서 리소스를 읽어 설명만 보존했다. 인증·헤더·계정 값·예제 응답 본문은 추출하지 않았다. 개인 API나 로그인 세션에 요청하지 않았다. 현재 자동화 도구에는 ambient 정보에 나온 인앱 탭이 실제로 존재하지 않아 로그인 UI의 새 설명을 확인했다고 주장하지 않는다. 접속 제한을 우회하지 않았다.

공개 자료의 확인본은 `evidence/pokedata/`, 접속 성공·실패와 URL은 `evidence/retrieval_log.json`에 있다.

## 2. 확인 수준별 결론

| 항목 | 확인 수준 | 결론 |
| --- | --- | --- |
| 역사 가격·PSA POP 기능 존재 | 공식 설명 | 기능 제공 확인. 알고리즘 검증은 아님 |
| 연구 가격 필드 | 원본 JSON·변환 대조 | `ebay_avg[].sold_price`; `psa_grade=0/9/10`을 Raw/PSA9/PSA10으로 매핑 |
| 날짜 | 원본 JSON | `date_sold` GMT 문자열, 사용 가격 전부 UTC00:00. 거래 체결시각·종가의 의미는 미확인 |
| 거래별 데이터와 가격곡선 | 원본 JSON | 별도 `transactions` 배열과 `ebay_avg` 배열 존재. 사용값은 전자의 개별 체결 자료가 아님 |
| 평균의 의미·자료원 | 미확인 | 필드명은 eBay 관련 집계라는 단서. 완료 거래만인지, 호가/다른 시장 포함 여부, 기간·가중치 확정 불가 |
| 평활화·갱신 지연 | 패턴 관찰과 가능성 | 긴 동일값 구간 존재. 알고리즘이나 지연 원인을 특정하지 못함 |
| 무거래일 처리 | 미확인 | 동일값이 거래 없음·같은 평균·공급자 값 유지 중 무엇인지 구별 불가 |
| 과거 수정·실시간 이용 가능성 | 미확인 | 해당 200종 가격의 독립적인 과거 수집 빈티지 없음 |
| 거래량 필드 | 원본 JSON | 사용 배열에 `volume` 키가 있으나 일부 null. 정의 미확인, 분석 변수로 사용하지 않음 |
| POP | 원본·코드 | 등급별 누적 수준으로 해석되는 변경 기록을 as-of 복원. 원래 역사 로그가 완전하다는 외부 증명은 없음 |

## 3. 원본 전수 정합성

가격 응답 1,453개(종결 빈 페이지 200개 포함), POP 응답 200개, 합계 **1,653 JSON**을 읽었다. 원래 validation의 SHA-256과 모두 일치했다. `ebay_avg`에서 사용한 **1,133,054행**을 변환 가격 CSV와 카드·등급·UTC날짜·금액별로 전수 대조했고 불일치가 없었다. Raw327,889, PSA9 390,854, PSA10 414,311행이다. 이 검사는 수집·변환 보존만 확인하며 **역사적 시장가격의 정확성은 검증하지 않는다.**

모든 가격 응답의 최상위 키는 `ebay_avg`, `page`, `tcgplayer`, `transactions`였다. 사용 가격 레코드 키는 `date_sold`, `psa_grade`, `sold_price`, `volume`이었다. `tcgplayer`나 개별 `transactions`의 값을 역사 가격으로 섞지 않았다. 연구 단위는 USD이며 이는 보존된 변환의 단위다. 배송·세금·판매수수료와 원통화 환산 포함 여부는 공급업체 확인이 필요하다.

PSA10 가격 55행의 비양수값은 원본에 남아 있다. 기존 분석은 양수만 로그에 사용한다. 임의 삭제·0 대체로 원본을 고치지 않았다. 모든 빈도를 비양수 제외 여부와 함께 구별했다.

### 거래량은 필드 존재 여부만 확인

`volume` 키는 사용 레코드 전부에 있다. non-null은 Raw196,756/327,889, PSA9 175,386/390,854, PSA10 205,733/414,311이다. null을 거래량0으로 바꾸거나 판매일로 분류하지 않았다. 단위·집계창·0의 의미는 미확인이다. 이는 거래량의 경제적 분석이 아니라 응답 구조 감사이며, 새 거래량 시계열을 만들지 않았다.

## 4. 가격값 변경 빈도와 정체

2022-01-01~2026-10-31의 저장된 일별 가격을 사용했다. 같은 카드·등급에서 양쪽 가격이 양수이고 날짜 차이가 정확히 하루일 때만 전일 비교가 유효하다. 변경은 기존 코드와 동일하게 `abs(Pt−Pt−1)>1e−10×max(1,abs(Pt−1))`다. 이는 **가격곡선 값의 변경일**이며 공급업체의 처리 작업일이나 실제 거래일이 아니다.

{updatetable}

30일 구간은 연속한 실제 원본 날짜에서 같은 값인 최소30개 관측일로 정의했다. 결측·날짜 공백·비양수는 끊는다. 비중의 분모는 양수 가격 관측행이다. 가장 긴 구간도 연구기간 경계에서 잘린 관측 길이이며 확정된 무거래 기간이 아니다. 전체 원본 기간 및 2025~2026 구간의 같은 정의 통계는 `tables/price_update_summary.csv`, 카드별 수치·기간은 상세 CSV에 있다.

연속한 날짜의 곡선이 매일 존재해도 가격 정보를 매일 새 거래로 식별한 것은 아니다. 정체는 낮은 거래빈도·계산창·가격 유지·기타 정책과 모두 양립한다. 평활화·조작·사후 재산정을 단정하지 않는다.

## 5. 보존과 과거 빈티지

200종 모두 capture.json·validation.json·원본 JSON이 있다. **195종만 capture.json에 명시적 `captured_at`을 갖고**, UTC2026-11-13 15:06:02.131~16:46:37.704다. 나머지5종({missing})은 수동 페이지 대조 기록이 있으나 그 파일 자체에 명시적인 캡처시각이 없다. README의 '각 capture.json에 수집 시각'이라는 설명은 이5종에 대해서는 정확하지 않다. 파일 mtime을 캡처시각으로 소급 대체하지 않았다.

로컬 수집 작업본·교체 작업본과 active 원본을 비교한 1,674개 대응 파일은 모두 동일 바이트였다. 별도 폴더에 같은 응답을 복사한 것은 독립적인 과거 빈티지가 아니다. 2026-10의 초기 Jolteon 실험은 현200종 가격의 과거 빈티지가 아니므로 사후 가격 수정 검증에 쓸 수 없다. 이번 확인 범위는 지정 원자료와 현재 작업 디렉터리의 보존 자료다. 공급업체 서버나 모든 개인 백업에 빈티지가 없다고 단정하지 않는다.

해시가 일치해도 2022년의 그 가격이 2022년에 실제로 표시됐는지, 나중에 과거 날짜로 계산됐는지는 알 수 없다. 따라서 이 패널은 현재 보존본의 **회고적 역사 곡선**이며 실시간 투자전략 백테스트 자료로 인증하지 않았다.

## 6. POP 상태 복원

원본 `pop_data` 199,715행에는 `date`, `grade`, `pop`이 있다. 등급은 1,1.5,…,9,10의 18개 수치 등급이다. 199,713행은 UTC자정 이외의 시각이다. 등급별 최초 관측은 큰 누적 수준으로 시작하고 최신값은 현재 표시 POP과 대조되어, 변경분 자체보다는 **해당 시점 누적 수준**이라는 해석과 일치한다. 하지만 완전한 등급 정의·수정 정책은 공식 API 설명만으로 확정되지 않았다.

기존 비용 분석 코드는 등급별 과거 관측을 앞으로 유지하여 누적 상태를 복원하고, 전체18등급 초기화 뒤에만 합산한다. 첫 관측 이전을 추정하지 않는다. 분석 가격의 UTC시각보다 늦지 않은 POP 이벤트만 backward as-of로 연결하며 마지막 원본 이벤트 이후로 연장하지 않는다. 이월은 POP 상태 복원에만 적용하고 가격은 보간·이월하지 않는다. 수집 누락을 이 방식으로 채웠다고 주장하지 않는다.

등급별 감소 수정 581건을 그대로 유지했다. POP은 인증 완료 기록이며 제출량·고유 실물 재고·즉시 거래가능 재고가 아니다. 재감정·등급 변경·삭제·중복 제거 정책과 처리 대기기간은 미관측이다. 계산 Total은 제공된18수치등급의 합이며, 외부 PSA의 모든 자격표시·기타 분류까지 완전히 포함한 유일한 Total임을 검증한 것은 아니다. 현재9/10 페이지 대조와 합산 정합성이 역사 로그의 무누락성을 보장하지 않는다.

월말 패널의 POP/9/10 공통 관측은7,252건이며 전체표본 기준 최대2022-03-31~2026-09-30이다. 가격은2026-10-31까지 있으므로 POP을10월까지 임의 연장하지 않았다. 월말 가격은 **그 날짜 UTC00:00 원본값**이며 당일 종료시각의 종가를 뜻하지 않는다.

## 7. 측정이 결과에 미치는 영향

| 결과 | 가능한 측정 영향 | 현재 허용하는 해석 |
| --- | --- | --- |
| CCR=(등급가격−Raw)/요금 | 두 가격곡선의 창·지연·품질 차이가 가격차와 가액 자격을 바꿈. 방향은 확정 불가 | 공식 요금과 제공업체 표시 가격차의 조건부 비교 |
| 기준선 하회 빈도·교차 | 정체가 기준선의 한쪽에 관측을 오래 남기거나 교차를 늦춤. 요금 변경만으로도 상태가 바뀜 | 기록된 관측 비율, 실제 판매자의 손실률 아님 |
| 미충당 지속 | 월말 표본화·정체·서비스 공백·검열이 길이를 좌우 | 연속 월말 관측 횟수. 일별 지속기간·실제 무거래기간 아님 |
| 이후 수익률 | 평활화·지연이 단기 반응을 약화/지연시키고 사후 재산정은 당시 예측가능성을 훼손할 수 있음 | 회고적 곡선 변화의 조건부 관계 |
| 하락 확률·하락폭 | 유지된 가격은 0수익률을 늘려 변동·하락을 낮게 보일 수 있음. 값 변경일 제한도 선택 편의 | 곡선상 하락이며 실제 체결 위험·경제적 손실의 추정 아님 |
| POP·가격의 선후 | 가격 날짜의 의미, POP 감정완료·보고 지연과 대기 물량이 시차를 바꿈 | as-of 연결은 보장하되 제출 의사결정의 인과 시차는 미확인 |

가능성을 실제 편향의 확인으로 바꾸지 않았다. 편향이 항상 0 쪽으로 작용한다고도 주장하지 않는다. 제공업체 정의와 빈티지 확인 없이 진짜 가격 하방의 강도·0효과·거래가능 수익을 확정하는 것은 부적절하다.

감사 근거: `audit/measurement_audit.json`, 카드별 원본 대조, 캡처/복사본 목록, `tables/price_update_*.csv`, `tables/population_response_audit.csv`, 기존 `prepare.py`와 검증 로그. 기존 회귀는 실행하지 않았다.
''')

write('PokeDATA_Unresolved_Questions.md',r'''
# 제공업체에 남겨둘 질문

## 투고에서 우선 해결할 측정 문제

1. **가격의 정의:** `ebay_avg[].sold_price`는 어떤 거래/시장의 어떤 기간 평균인가? 완료·결제된 eBay 거래만인지, 미결제·취소·재등록·호가·다른 시장을 포함하는지. Raw의 상태 기준과 등급·판본 판별법은 무엇인가?
2. **시간 정보:** `date_sold`의 UTC00:00는 실제 날짜, 집계 기준일, 창의 종료일, 데이터 입력일 중 무엇인가? 판매 반영까지의 지연과 역사 API의 날짜 의미는 무엇인가?
3. **알고리즘:** 창 길이, 가중치, 최소 거래 수, 이상치·묶음·위조·오분류 처리, 통화·배송·세금 포함 여부, 무거래일 처리와 가격 유효기간은 무엇인가? 규칙이 과거에 바뀌었는가?
4. **과거 수정·빈티지:** 새 거래나 알고리즘 변경 때 과거 곡선을 재계산하는가? 2022~2026 당시 제공값의 시점별 스냅샷·버전·수정 로그 또는 데이터가 처음 이용 가능했던 날짜를 받을 수 있는가?
5. **POP 정의:** `date`는 PSA 관측시각/수집시각/변경 적용일 중 무엇인가? `pop`은 누적 상태인가? 같은 등급의 변경 기록이 빠짐없이 제공되는가? 숫자18등급에 포함되지 않는 분류가 있는가? 재감정·삭제·자격표시·중복과 감소 수정은 어떻게 처리하는가?

## 구조상 확인되지만 의미가 불명확한 항목

`volume`은 키가 있으나 일부 null이다. 집계창·0/null 의미와 historical price와의 관계를 문의한다. 이번에는 별도 거래량 자료 요청·수집·분석을 하지 않았다. 개인 수집 권한은 사용자가 이미 받았다고 설명했으므로 다시 승인 절차를 요구하지 않는다. 원자료의 학술 인용·재현 설명에 사용할 정의를 요청하는 것이다.

## 답을 얻기 전의 원고 처리

| 항목 | 답이 없을 때의 처리 |
| --- | --- |
| 거래가격/시장가격이라는 표현 | 'PokeDATA가 제공한 역사적 가격곡선'으로 제한 |
| 실시간 미래 예측·투자성과 | 주장하지 않음. 회고적 관계로 표시 |
| 가격 안정성·하방 위험 | 곡선의 정체·지연에 민감한 보조 결과로 제한 |
| POP의 제출 반응·인과 공급 | 주장하지 않음. 누적 인증 완료 기록의 변화로 표시 |
| 독립 비용효과·효과 없음 | 미식별·불정밀의 한계를 명시. 새 회귀로 우회하지 않음 |

답이 없는 상태에서도 데이터 구축·조건부 기술통계 중심의 초안은 작성할 수 있다. 그러나 동학을 논문의 가장 강한 경제적 발견으로 내세우는 투고는 미뤄야 한다. 공급자가 설명을 제공해도 역사적 시장가격 정확성과 당시 이용 가능성이 자동 검증되는 것은 아니며 제공 범위를 구분해 기록한다.
''')

write('PokeDATA_Provider_Inquiry_Draft.md',r'''
# PokeDATA 문의 초안 — 발송하지 않음

수신 경로: [공식 문의 페이지](https://www.pokedata.io/contact). 검증되지 않은 이메일 주소는 만들지 않았다. 계정 키·쿠키·인증 토큰은 포함하지 않는다.

Subject: Clarification of historical price curves and PSA population records for academic research

Hello PokeDATA team,

We are preparing academic research using a preserved November 2026 extract of historical prices and PSA populations for 200 Pokémon card types. We have previously obtained permission for the collection and research use. We would appreciate clarification of the measurement definitions so we can describe your data accurately. We are not asking for account credentials or proprietary source code.

Our saved price responses contain `ebay_avg` records with `date_sold`, `psa_grade`, `sold_price`, and `volume`, alongside separate `transactions` and `tcgplayer` arrays. We use `psa_grade` 0, 9 and 10. The selected dates are reported at midnight GMT. Our saved population responses contain `pop_data` records with `date`, `grade` and `pop`.

Could you please clarify:

1. Does `ebay_avg.sold_price` summarize completed sales only? Does it include asking prices, other markets, unpaid/cancelled sales or accepted best-offer prices? What condition definition applies to raw cards, and how are grade, language, edition and multi-card listings matched?
2. What averaging window, weighting, minimum-sales threshold, outlier filtering or smoothing is used? Does the price include shipping and tax, and how are currencies converted? Have these methods changed over 2022–2026?
3. What does `date_sold` represent for an average-price record: trade date, window end, processing date, or a daily reference date? What is the typical reporting delay? What happens on days without qualifying sales, and does an unchanged curve value imply no new sale?
4. Can later sales, corrections or algorithm updates revise previously dated historical values? Are vintage snapshots, revision logs, methodology versions, or first-availability dates available? This is important for distinguishing retrospective associations from information actually available at the time.
5. Without requesting a new volume dataset, could you define the existing `volume` field and the meanings of zero and null, including its time window and relationship to the price curve?
6. For PSA population history, is `pop` the cumulative count at the event time? Does `date` represent an observation or an effective change date? Is the event log complete between the first and last records? How are decreases, regrades, resubmissions, qualifiers and deleted certificates handled? Does summing the 18 numeric grade categories cover the intended total?
7. Is there a public methodology document or a written explanation we may cite? If you can provide a response for research documentation, please indicate which statements may be quoted or attributed publicly.

We intend to describe these as provider-supplied historical curves unless stronger definitions are established, and will not interpret every daily value as an individual trade. We can provide a small non-sensitive example if useful.

Thank you for your help.

[Researcher name / affiliation to be supplied by the researcher]

---

이번 작업에서는 이 문의를 발송하지 않았다. 연구자가 이름·소속을 채운 뒤 직접 검토할 수 있는 초안이다.
''')

# Reuse all existing service statistics, including the rows with no usable observations.
t1=read('table1_all_standard_services.csv');service_rows=[]
for service,g in t1.groupby('service',sort=False):
 a=g[g.grade==9].iloc[0];b=g[g.grade==10].iloc[0]
 def fmt(r):return '미확인/관측불가' if r.n_card_months==0 else f'{100*r.fraction_CCR_le1:.1f}% / {int(r.n_card_months):,} / {int(r.cards)}'
 service_rows.append({'공식 정규 서비스':service,'PSA9: 미충당비율 / N / 카드':fmt(a),'PSA10: 미충당비율 / N / 카드':fmt(b),'관측구간':('—' if pd.isna(a.first_date) else a.first_date+'~'+a.last_date)})
table1=md(pd.DataFrame(service_rows))
example=precision[['outcome','coefficient','ci95_low','ci95_high','p_value','p_holm','n','cards','months']].copy()
example.columns=['결과','β','95%하한','95%상한','원p','Holm p','N','카드','월']
sole_rows=rob[(rob.service=='Super Express')&(rob.grade==9)&(rob.horizon_months==3)&(rob.model=='CCR')&(rob.outcome=='return')&rob.variant.isin(['card_trends','card_equal','past_price_updates','past_and_endpoint_updates','day15_anchor'])]
sole_rows=pd.concat([primary.loc[[prsig.name]],sole_rows],ignore_index=True)
sole=md(sole_rows[['benchmark','variant','coefficient','ci95_low','ci95_high','p_value','p_holm','n','cards','months']])
sens=rob[(rob.benchmark=='Sensitivity')&(rob.variant=='base')&(rob.service=='Value')&(rob.grade==10)&(rob.model=='AdjustedState')&(rob.outcome=='return')]
senstable=md(sens[['horizon_months','coefficient','ci95_low','ci95_high','p_value','p_holm','n','cards','months']])
poptrend=rob[(rob.benchmark=='Strict')&(rob.variant=='card_trends')&(rob.service=='Value Bulk')&(rob.grade==10)&(rob.horizon_months==3)&(rob.model=='CCR')&(rob.outcome=='total_growth')]

write('Manuscript_Results_Summary.md',f'''
# 논문 본문용 결과 요약

권장 제목: **역사적 인증료와 등급별 가격차: 포켓몬 카드의 조건부 비용 충당과 후속 가격·인증 수량**

작성 기준일2026-11-15. 아래 계수·CI·p값은 기존 결과 파일에서 그대로 가져왔다. 새 회귀·표본 교체·추가 보정·계수 재계산을 하지 않았다. 이번에 새로 계산한 것은 요청한 가격곡선 진단과 같은 카드·월의 등급 중첩 기술통계다.

## 핵심 문장

최종200종을 대상으로 역사적 공식 PSA 서비스 요금과 PokeDATA의 Raw 대비 등급 가격차를 비교했다. 조건부 비교에서 PSA9의 미충당 관측은 빈번하고 PSA10은 서비스에 따라 비율이 달랐다. 그러나 공식 요금이 엄격하게 확인되는 기간의 후속 가격·POP에서는 비용 기준선의 일관된 하방 지지나 인증 완료 수량 둔화가 확인되지 않았다. 이 결과는 인증료의 인과효과나 0효과를 식별한 것이 아니며, 가격곡선의 생성 방식과 역사적 수정 가능성도 미확인이다.

## 1. 표본과 측정

EN100·JP100, 일반170종(85개 대응쌍), 프로모30종이다. 목적표본이며 시장 전체의 확률표본이 아니다. POP 가용성 때문에 기존3종이 교체된 이력도 공개한다. 200장은 카드종류 수이며 실물200장을 반복 측정한 것이 아니다. 기존 기간·불균형을 보존하고 가격을 보간하거나 다른 날짜로 당기지 않았다.

월말 Raw9,919, PSA9 9,879, PSA10 10,206관측이며 각각200종을 포함한다. Total·9·10 POP 상태는 각각7,252관측이다. 기간은 가격2022-01-31~2026-10-31, POP2022-03-31~2026-09-30이라는 전체표본의 최대 범위다. 개별 카드·등급·서비스·모형의 실제 기간과 N은 다르다. 가격은 월말 날짜 UTC00:00의 원본 곡선값이며 거래종가가 아니다.

PSA 공식 기록567행·출처146개를 기반으로 요금과 가액·회원·최소수량·중단·행사를 보존한 기존 자료를 재사용했다. Strict는 유효 시작·종료와 조건이 확인되는 구간, Sensitivity는 마지막 공식 게시 요금이 유지된다는 가정을 추가한 구간이다. 둘의 차이는 상당 부분 기간·표본 추가다. 2023~2024의 근거 공백을 일반 요금으로 임의 복원하지 않았다. 실제 회원·주문 규모·사후 가액·실제 서비스 선택과 오버차지는 관측되지 않아 모든 서비스 비교는 조건부다. 현재 등급가격을 가액 상한의 대용으로 써 자격 선택이 생길 수 있다.

`Premium=Pgrade−Praw`, `CCR=Premium/F`, `Margin=Premium−F`. 미충당은 기존 프로토콜의 `Margin≤1e−8 USD` 판정이다. 기술표의 CCR≤1은 같은 기존 허용오차 판정을 가리킨다. 음수 가격차를 유지했다. 공식 게시료는 실제 지출이나 PSA의 자원 한계비용 추정이 아니다.

## 2. Table1: 모든 정규 서비스의 조건부 기술통계

관측치 가중, Strict, 실제 월말 가격. N은 카드×월×등급×서비스 비교 수다. 서비스를 합산하여 독립 관측 수로 쓰지 않는다. 같은 행의 두 등급도 자격·기간이 다를 수 있다.

{table1}

유효 관측이 없는 서비스는0%로 쓰지 않았다. 모든 서비스의 Strict/Sensitivity·카드 동일 가중·행사 결과는 기존 표를 수정하지 않고 함께 보존했다. 고가 서비스일수록 비율이 커지는 것은 비용 분모의 산술과 자격·표본 차이도 반영한다. 이 표만으로 경제적 메커니즘을 구별할 수 없다.

### 같은 카드·월 비교 가능성

Value Bulk 기존 PSA9 표본은2,380건/189종, PSA10은1,982건/170종이다. 공통은**1,982건/170종**,2025-01-31~2026-04-30이다. 공통표본에서 기존 `under_fee`를 집계하면 PSA9 **{100*overlap.common_PSA9_under_fraction:.2f}%**, PSA10 **{100*overlap.common_PSA10_under_fraction:.2f}%**다. PSA9에만398건이 있고 PSA10에만 있는 관측은0건이다. 따라서 기존72.1%대5.1%는 완전히 같은 관측의 등급 비교가 아니며, 같은 카드·월로 한정해도 격차는 관측된다.

이 공통표본 집계는 새 회귀가 아니며 기존 메인 표본·계수를 대체하지 않는다. 동일 카드종류·월이더라도 동일 실물·잠재 상태·감정확률을 통제하지 않으므로 순수 등급 효과나 실제 감정 손실률은 아니다. 모든 정규 서비스의 중첩 수와 비율은 `tables/same_card_month_grade_overlap.csv`에 있다.

### 미충당 상태의 관측 지속

기존 Strict Value Bulk PSA9은380구간, 연속 월말 관측 중위5개월·최대8개월, 시작/끝 검열69.7%/64.7%다. PSA10은65구간, 중위1개월·최대8개월, 검열30.8%/15.4%다. 이는 원본에 관측된 연속 월말 횟수다. 월중 내내 상태가 지속됐다는 뜻이나 일별 지속시간의 생존분석 추정치가 아니다.

## 3. 모형과 검정군

기존 식은 `Y_i,t+h = β X_i,t + Z_i,t θ + 카드FE + 달력월FE + ε`, h=1,3,6개월이다. 추세 검증에는 카드별 선형 시간 추세를 더했다. X는 미충당 지표 또는 CCR이며 별도 모형이다. Z는 현재 등급·Raw 로그가격, 과거1·3개월 등급·Raw 로그수익률, 현재 log Total POP, 과거1·3개월 POP 증가율이다. 날짜는 정확한 목표 달로 연결하며 결측을 건너뛴 행 시차가 아니다.

수익률은100×로그 가격변화, Total 증가율은100×(미래/현재−1), 하락확률은0/1 선형확률모형, 하락폭은 `max(−단순수익률%,0)`이다. POP 증가량은 기록 수 차이다. 카드·월 이중 군집과 유한표본 보정, 자유도min(카드수,월수)−1을 사용했다. 모든 CI는 개별95% 구간이며 Holm 동시구간은 아니다.

Strict 기본 주 검정은 6서비스×2등급×3시차×2모형×2결과=**144개**, 한 가족으로 Holm 보정했다. 6서비스는 Express·Regular·Super Express·Value·Value Bulk·Value Plus다. 나머지 서비스의 미추정도 기간·최소표본·고정요금 부재·자격 사유로 모두 보존했다. 보조 검정군 유효 p8,154개, 강건성2,288개는 각각 기존 보정을 유지한다. Margin 중복984건은 독립 보조 검정에서 제외됐고, 음의 군집분산26건은 SE·CI·p 결측으로 유지했다. 과거 계획의 동결은 내부 분석계획이며 외부 사전등록이라고 쓰지 않는다.

| 주 결과 | 설명변수 | 검정 수 | 원p<.05 | Holm<.05 | 부호 +/− |
| --- | --- | --- | --- | --- | --- |
| 미래 수익률 | 미충당 | 36 | 16 | 0 | 19/17 |
| 미래 수익률 | CCR | 36 | 26 | 1 | 36/0 |
| 미래 Total 증가율 | 미충당 | 36 | 4 | 0 | 18/18 |
| 미래 Total 증가율 | CCR | 36 | 8 | 0 | 1/35 |

원p 유의54개 중 Holm 유의1개다. 부호 수는 독립 반복 실험 수가 아니다. 주 모형 N1,837~3,867, 카드170~199, 월 군집12~20이며 실제 설명변수 기간은2025~2026에 집중된다. 가격 자료의 전체 2022~2026기간을 회귀가 모두 사용했다고 쓰지 않는다.

## 4. Table2: 후속 가격·POP와 추세 비교

Excel `Table2_3개월`은 사후 결과를 보고 유의한 것만 고르지 않도록 **모든6서비스·2등급·두 주 모형·두 결과의 3개월 결과와 추세**,96행을 동일하게 싣는다. 3개월은 본문 공간을 위한 표시 기준이며 새로운 주 검정 정의가 아니다. `전체주검정`에는1·3·6개월의144주 결과와 대응144추세, 총288행을 둔다. 계수·개별CI·원p·원래 검정군의 Holm p·N·카드·월·시작/끝·모형ID를 모두 제시한다.

### 주 검정에서 유일한 Holm 유의 결과와 사전 강건성

Super Express·PSA9·3개월 수익률·CCR 결과다. 단일 요금$299 구간이라 CCR1단위는 프리미엄$299차와 대응한다. 가격 하방 지지에 기대한 방향과 반대지만 반대 인과효과를 입증하지 않는다.

{sole}

기본 β6.637이 추세 포함0.764로 줄고 CI는−1.618~3.147이 된다. 15일 앵커는 보정 유의하지만 동일표본 추세 결과와 함께 읽어야 한다. 원래 검정군이 달라 같은 계수라도 Holm p가 다를 수 있다. 가격 변경 표본은 실제 체결일 표본이 아니며 후속 종점 변경 제한은 결과변수로 표본을 고르는 선택 문제를 가진다. 다른 일반/프로모·언어·요금 수준 결과도 보조 색인과 원본 CSV에 모두 남겼다.

### 통계적 정밀도와 하락 위험

다음은 비용 근접성·정밀도를 설명하기 위한 기존 Value Bulk·PSA10·3개월 미충당 모형의 **8결과 전체**다. 유의한 것만 고르지 않았다. 같은N1,975/170종/13월, 설명변수 기간2025-01-31~2026-04-30이다. 이 사례가 전체 서비스 결과를 대표한다는 주장은 하지 않는다.

{md(example)}

하락확률 CI는 약−14.31~+8.29퍼센트포인트를 허용하고, 하락폭은−2.27~+2.24포인트다. POP 총 증가량도 약−152~+128, PSA10 증가량은−95~+66을 허용한다. 작은 효과를 배제한 검정이 아니다. 수익률의 개별CI가 양수여도 주144가족 Holm p=1이다. 개별CI와 보정 유의성의 차이를 감추지 않는다. 기존 자료로 동등성 범위나 최소 검출효과를 새로 정하지 않았으며, 비유의성을0효과로 읽을 검정력 근거가 충분하다고 평가하지 않는다.

Strict의 통제된 미충당·분절 모형에서 하락 여부·하락폭의 보정 유의 관계는 없었다. 전체 보조군에는 다른 유의 결과도 있으므로 '모든 분석이 비유의'라고 요약하지 않는다.

## 5. 후속 POP 결과

주72개 POP 증가율 검정은 모두 Holm 비유의다. 1·3·6개월의 증가율·증가량, 등급9·10 증가량이 공통적으로 인증 둔화를 지지했다고 할 수 없다. Strict 카드 추세에서 고립된 예외는 다음과 같다.

{md(poptrend[['service','grade','horizon_months','coefficient','ci95_low','ci95_high','p_value','p_holm','n','cards','months']])}

이 Value Bulk·PSA10·3개월 CCR→Total 증가율 β0.269는 추세 보정에서만 남는 예외이며 기본 주 POP 결론의 안정적 재현은 아니다. Sensitivity 보조군의 등급별 수량 예외도 숨기지 않는다: Premium1·PSA9·1개월 Threshold의 미충당→PSA9 증가량 β20.997[15.641,26.353], 원p2.60e−10/Holm2.09e−6,N6,378/200종/51월; ValueMax·PSA9·6개월 ΔCCR→PSA9 증가량 β11.735[11.061,12.408], 원p7.17e−14/Holm5.79e−10,N2,442/193종/13월. 두 건 모두 Sensitivity 의존이며, 보정 후 유의한 PSA10·Total 증가량은 없다. 전체 예외·비유의 결과를 원본과 보조 색인에 보존했다.

POP은 인증 완료 기록이고 제출량이 아니다. 제출에서 완료까지의 서비스 지연·대기 물량과 재감정·정정이 있으므로 후속 POP의 무반응을 제출 결정의 무반응으로 해석하지 않는다.

## 6. Sensitivity는 별도 해석

마지막 공식 요금의 유지 가정 아래 Value·PSA10·미충당의 후속 수익률 관계는 다음과 같다. Strict에서 일부러 감춘 결과가 아니라 더 긴 가정 구간의 결과다.

{senstable}

해당 관계는1·3·6개월에 걸쳐 나타나므로 '아무 관련성도 없다'고 말할 수 없다. 그러나 요금 근거·분석기간·표본이 달라 Strict의 인과적 재현도 아니다. 동일한 서비스·카드·월의 Strict/Sensitivity CCR가 같은 기존 검증을 고려하면 전체차이를 요금 수준 자체의 순수 효과로 읽을 수 없다.

## 7. 독립 비용효과를 구별할 수 없는 이유

서비스별 월 공통요금 F에 대해 Margin=Premium−F이고 월FE가 F를 흡수한다. 기존984쌍 적합값 대조가 이를 수치적으로 확인했지만 대수적 항등식 자체가 새 경제적 발견은 아니다. 단일 요금이면 CCR도 Premium의 고정 배율이므로 프리미엄과 독립된 비용정보가 아니다. 여러 요금이라도 월별 프리미엄 기울기의 변화와 구별하기 어렵다. 기존768개 Joint/Premium 비교의 추가Within R²중위0.000572는 표본 내 설명력이고 인과 비용효과·표본 밖 예측력이 아니다.

현재 가격을 통제해도 미관측 Raw품질·등급확률·서비스 선택·평균회귀·곡선 측정 문제를 없애지 못한다. 수수료도 수요와 적체에 반응할 수 있다. 따라서 본 연구의 검증 대상은 **공식 요금 대비 표시 가격차의 조건부 분포·동학**이다.

## 8. 본문과 논의의 결론 문구

> 본 표본의 제공업체 역사 가격곡선에서는 공식 서비스료를 밑도는 등급별 가격차가 관측된다. 그러나 조건·기간이 명확히 확인되는 구간의 후속 가격과 인증 완료 수량에서 해당 비용 기준의 일관된 지지 패턴은 확보하지 못했다. 측정과 식별의 제약 때문에 이를 실제 감정 손익, 비용의 인과효과 또는 효과 부재로 일반화할 수 없다.

논문은 기술통계와 서비스 조건을 중심에 두고 후속 동학을 제한적 검증으로 둔다. BTC는 비용과 가격의 방향이 문헌에서도 일치하지 않는다는 짧은 비교에만 사용한다. 공급 구조가 두 시장의 차이를 인과적으로 설명했다거나 보편적 비용 하한이 반박됐다고 주장하지 않는다.

재현 위치·표 전체·모형 미추정 사유는 `Supplementary_Results_Index.md`를 참조한다. 기존 분석 파일은 변경하지 않았다.
''')

write('Figure_Selection.md',r'''
# 본문 그림 선택

## Figure1 권고

`figures/coverage_by_service.png`는 기존 그림을 바이트 그대로 복사했다. 모든 정규 서비스의 두 등급에 대한 조건부 미충당 비율을 비교한다. 기존 서비스 목록·누락 상태를 유지한다. 본문 Table1의 서비스별 N·기간·자격이 함께 있어야 한다. 현재 요금이 높은 서비스의 미충당이 큰 사실은 비용효과의 추정이 아니다. 두 등급의 표본이 다르다는 주석도 필수다.

권장 캡션: '역사적 공식 서비스 요금 대비 등급 가격차의 조건부 미충당 비율. 왼쪽은 Strict, 오른쪽은 마지막 공식 요금의 지속을 가정한 Sensitivity. 월말 원본 가격, 관측치 가중. 가액·회원·최소수량 조건에 따른 비교이며 실제 제출자의 손실률이 아니다. 서비스와 등급별 관측기간·표본이 다르고 관측불가는0이 아니다.'

## Figure2는 선택

`figures/primary_state_results.png`도 기존 그림을 변경 없이 복사했다. Strict의 미충당 지표와 미래 가격수익률·POP 증가율을1·3·6개월, 가능한 서비스·등급 전체에서 표시한다. 본문 공간이 부족하면 보조자료로 둔다. 축의 결과 단위가 다르므로 한 경제적 효과의 직접 크기 비교로 읽지 않는다.

이 그림은 **AdjustedState만 표시**하므로 주144검정 전체가 아니다. CCR에서 유일한 Holm 유의1건이 있었다는 사실을 본문과 Table2에 반드시 별도로 밝힌다. 개별95%CI는 Holm 보정 동시구간이 아니다. 유의한 서비스만 확대하거나 추세 결과를 빼서 일관된 효과처럼 보이지 않게 한다.

권장 캡션: '미충당 상태와 후속 가격·Total POP의 조건부 관계. 카드·월 고정효과와 기존 통제를 포함한 미충당 지표 모형. 선은 개별95%신뢰구간이며 다중검정의 판단은 원래 검정군의 Holm p를 따른다. CCR 결과와 카드 추세 결과는 Table2 및 보조자료에 전부 제공한다.'

## 그림을 새로 만들지 않은 이유

이번에는 기존 추정치만 재구성하라는 범위에 맞춰 기존 그림 두 개를 재사용했다. 분포를 유리하게 절단하거나 새 하방 임계값을 고르지 않았다. 복사본과 원본 SHA-256 동일 여부는 최종 산출물 검증에 기록한다. 그림은 별도로 시각 검토하고 표와 일치하는 범위 안에서 사용한다.
''')

write('Supplementary_Results_Index.md',f'''
# 보조 결과·원본 색인

기존 분석 루트: `{C}`. 이번 결과 폴더는 기존 폴더를 대체하지 않는다. 본문에서 생략해도 아래 결과와 미추정 사유를 전부 보존한다. 행을 선택한 표는 선정 규칙을 명시하고 원래 모형ID와 원래 p/CI를 유지한다.

| 범위 | 기존 위치 | 이번 폴더의 접근 경로/설명 |
| --- | --- | --- |
| 내부 동결 분석계획·정의·검정군 | Analysis_Protocol.md | 기존 파일 유지. 외부 사전등록 아님 |
| 전체 원본 가격/POP | `{S}/01_cards`,02_combined | 1,653 active JSON 전수 대조; 교체 이전 자료는03_revisions |
| 공식 수수료·서비스·오버차지·공백·출처 | `{F}` | 원본567행/146출처, 보존 확인 |
| 모든 비용 상태·자격 | PSA_Service_Cost_Panel.csv | 두 앵커·Strict/Sensitivity·정규/한시 옵션과 미확인/중단 구분 |
| 카드별 모든 조건부 가격차 | Price_Cost_Coverage.csv | eligibility=false도 유지. 두 앵커를 섞지 않음 |
| 모든 정규 서비스·가중·모드 | tables/all_standard_service_comparison.csv | tables/all_standard_service_comparison_unchanged.csv 바이트 복사 |
| 모든 행사 포함 분포 | tables/coverage_service_summary.csv | tables/all_services_and_promotions_unchanged.csv 바이트 복사 |
| 집단·월·요금 수준·자격 | tables/coverage_group_comparison.csv,coverage_by_month.csv,coverage_by_fee_level.csv,eligibility_status_counts.csv | 기존 파일 유지. 본문 서비스만 남기지 않음 |
| 연속 관측구간·검열 | tables/undercoverage_observed_spells.csv,undercoverage_spell_summary.csv | 후자는 tables/에 그대로 복사. 서비스ID로 정규/행사 구별 |
| 전체144 주 계수 | tables/primary_regression_results.csv | tables/primary_regression_results_unchanged.csv, 원본 바이트 복사 |
| 주 결과와 카드 추세 전체 | tables/primary_regression_results.csv,Robustness_Results.csv | tables/table2_complete_primary_and_trends.csv 288행. 기존 두 파일의 key join |
| 본문3개월 표 | 위와 동일 | tables/table2_h3_all_services_grades_models.csv 96행. 모든 주 서비스·등급·모형·결과 포함 |
| 전체 보조·통제변수·계수 | tables/regression_all_coefficients.csv,regression_focal_coefficients.csv | 기존89,944계수·11,596핵심계수 유지. 새 표는 추정 재실행 아님 |
| 하락확률·폭·개별 POP수량의 전체 시차 | tables/regression_focal_coefficients.csv | tables/supplement_strict_downside_pop_counts_all_horizons.csv는 Strict기본 AdjustedState의 해당5결과 전체1/3/6개월 |
| 전체 강건성 | Robustness_Results.csv | tables/Robustness_Results_unchanged.csv 바이트 복사. 집단·추세·가중·갱신·15일·요금구간·Sensitivity 전부 |
| 모든 보정 유의 예외 | regression_focal_coefficients.csv | tables/all_corrected_significant_focal_results.csv. 탐색 도구용 색인이며 비유의 결과를 대체하지 않음 |
| 미추정·최소표본·공선성 | tables/model_samples_and_status.csv,service_model_availability.csv | tables/에 원본 복사. 미추정은0효과가 아님 |
| 모형별 실제 카드 참여 | Data_Coverage.csv,tables/model_card_participation.csv | 기존 파일 유지. Data_Coverage는 Excel 행 한도 초과라 원CSV로 조회 |
| 항등식·추가 설명력 | tables/margin_premium_identity_checks.csv,cost_incremental_fit.csv | tables/에 바이트 복사. 독립 인과 비용효과로 해석하지 않음 |
| 추론 불가26건 | tables/regression_focal_coefficients.csv,reproducibility/model_warnings.json | 음의 이중군집 분산의 SE/CI/p 결측과 플래그 유지 |
| 기존 검증·환경·코드 | reproducibility/,README_Reproduce.md | 실행하지 않고 확인. 원본/출력 해시 불변 확인 |
| 이전 POP·가격 실증 | 현재 작업폴더 outputs/pokemon_empirical_2026-11-14 | 이전 원본 모형과 표 유지 |
| 이전 시간추세·갱신·주간 검증 | 현재 작업폴더 outputs/pokemon_robustness_2026-11-14 | 이전49모형·모든 계수 및 weekly actual-price panel 유지. 비용 연구의 Holm 가족과 합치지 않음 |

전체 시도11,277모형, 추정9,628모형이라는 기존 로그를 유지한다. 독립된9,628개의 검증으로 해석하지 않는다. 주144/보조유효8,154/강건성유효2,288 검정군을 그대로 유지했다. Margin의 중복 검정984건 제외와 유효 p 없는 행도 원본에 남아 있다.

가격 갱신·정체, 캡처시각 누락, 공통 등급 표본 통계는 이번의 읽기 전용 기술 감사다. 기존 회귀의 관측치·카드·기간을 바꾸지 않았다. 소수 예시를 보여 줄 때에도 전체표에 도달할 수 있도록 이 색인을 둔다.
''')

write('Final_Academic_Assessment.md',f'''
# 최종 학술 판단

**판단: 범위를 좁힌 논문 초안 작성은 가치가 있다. 현재 상태에서 실제 인증원가의 가격 하한이나 인과적 공급 반응을 입증한 논문으로 투고하는 것은 권하지 않는다.** 이는 새 회귀 없이 원본·코드·전체 결과·선행연구를 검토한 판단이다.

## 1. 실제 검증 대상

역사적 공식 서비스료 대비 **제공업체가 표시한 등급별 가격차**의 조건부 충당 여부·지속과, 이후 가격곡선·누적 인증 완료 기록 변화 사이의 관계다. 실제 감정손익·투자자의 기대수익·PSA의 자원 한계비용·고유 실물 공급을 측정한 것이 아니다. 불균형 패널과 가능한 관측치를 사용한 점은 적절하지만 목적표본200종을 시장 전체로 일반화할 근거는 없다.

## 2. 기존 감정 연구와 실질적인 차이

감정료를 차감한 가격차나 높은 등급의 더 큰 보상은 새 발견으로 내세울 수 없다. 이번 연구의 증분은 역사적 서비스 조건과 종단 가격·POP·관측 지속·후속 검정을 함께 제시하는 데 있다. 국제학술지에서 강한 노블티로 자동 인정될 수준은 아니며, 검토한 문헌 범위를 넘는 '최초' 주장은 하지 않는다.

## 3. 가격곡선으로 가능한 주장과 불가능한 주장

원본1,653 JSON과 변환1,133,054가격행은 일치한다. 연구기간 가격값의 전일 동일 비중은 Raw42.83%, PSA9 79.00%, PSA10 72.19%다. 공식 문서로 `ebay_avg`의 정확한 평균·평활화·무거래일 처리·역사 수정 정책은 확인되지 않았다. 따라서 표시 곡선의 기술통계·회고적 관계는 보고할 수 있지만, 모든 날짜의 실제 체결가·당시 거래가능 수익·실제 하방 위험이 검증됐다고 말할 수 없다. 해시 보존은 이 문제의 해답이 아니다.

## 4. 논문의 중심

**조건을 붙인 비용 충당 기술통계가 중심**, 후속 가격·POP는 그 기준선의 동학적 의미를 살피는 제한적 검증이어야 한다. Value Bulk의 기존72.1%대5.1%는 표본이 다르다. 같은1,982카드·월에서는 PSA9 {100*overlap.common_PSA9_under_fraction:.2f}%대PSA10 {100*overlap.common_PSA10_under_fraction:.2f}%로 격차가 남지만 실제 손실률·등급의 순수 효과는 아니다.

주144검정 중 Holm 유의1개, SuperExpress PSA9의3개월 CCR→수익률 β6.637[3.959,9.316],p=.0000923/Holm=.0133이며 추세 포함 β.764[−1.618,3.147],p=.505/Holm=1이다. 일부 Sensitivity와 POP 예외는 남으므로 '모든 관계가 없다'고 쓰지 않는다. 비유의성과 유의성 모두 독립 비용효과의 증거로 바로 연결되지 않는다.

## 5. 보편적인 가격 하한 논쟁과의 연결

인증료는 기존 카드에 선택적으로 부가하는 서비스의 사적 요금이며, 이미 인증된 재고의 재판매에는 과거 지출이 매몰될 수 있다. 개별 실현 등급의 가격차가 당시 요금 이상이어야 한다는 법칙은 기대 감정 결정에서 자동 도출되지 않는다. 본 자료가 보여 주는 기준선의 제한은 보편적 비용 하한이라는 직관을 조심해서 사용할 이유가 되지만, 모든 생산비용 하한을 실증적으로 반박하거나 공급 구조가 차이를 만들었다고 식별한 것은 아니다.

## 6. BTC 문헌의 적절한 분량

본문은 포켓몬 연구로 독립해서 읽혀야 한다. BTC는 서론의 동기와 논의의 짧은 비교에 한정하고, 비용 지지를 제시하는 연구와 가격이 비용을 이끈다는 연구를 함께 인용한다. BTC를 하한이 성립하는 확정적 대조군으로 두지 않는다. 새 BTC 시계열 회귀를 붙이면 측정·식별 문제가 두 시장으로 늘고 현재 핵심 문제를 해결하지 못한다.

## 7. 원고 착수 여부와 전략 비교

| 전략 | 실증 완결성·질문 일치 | 독창성·방어 가능성 | 기존 자료 활용·추가 작업 |
| --- | --- | --- | --- |
| A 포켓몬 단독 | 측정 대상을 좁히면 현재 자료와 가장 직접 연결 | 증분은 제한적이나 초점 명확. 실제 원가 하한 주장에는 부적합 | 활용 높고 작업 적음. 방법·측정 확인과 원고 압축 필요 |
| B 포켓몬 중심+BTC 이론 비교 | A의 실증을 유지하고 큰 질문을 제한적으로 논의 | **가장 권고**. 양 시장의 인과 차이를 주장하지 않으면 방어 가능. 억지 병렬 장 구성은 피함 | 활용 높고 추가 작업은 균형 잡힌 짧은 문헌 논의 |
| C BTC 추가 실증 | 서로 다른 비용·가격의 동일한 검증이라는 전제가 취약 | 표면상 범위만 커지고 식별 문제·선택 비판 증가 | 추가 자료·설계 부담 큼. 현재 단계에서 불필요 |

권고는 A의 실증 본문에 B의 짧은 논의를 더한 형태다. 초안을 작성하며 현재 확인 수준을 명시하는 것은 가능하다. 그러나 현재 결과가 이미 AEL 게재에 충분하다고 판단하지 않는다. 데이터 구축은 충실하나 노블티는 제한적, 비용효과 식별과 가격 측정은 약하고, Strict 회귀는2025~2026의12~20월 군집에 집중된다.

## 8. 투고 전 최소한 해결할 문제

1. **측정 정의:** 제공업체 문의 초안의 가격·날짜·과거 수정·POP 정의에 답을 받거나, 확인되지 않는 한계를 원고의 주장과 제목에 실제로 반영한다. 특히 동학이 중심이면 이 문제는 치명적이다. 새 회귀로 해결할 수 없다.
2. **추정 대상과 이론:** 실제 손익·기대 감정이익·비용 인과효과·보편 가격 하한 대신 공식료 대비 표시 가격차라는 대상을 고정한다. 왜 이것이 경제적으로 유용한 비교인지 설명하되 개별 등급에 필수 비용회수 법칙을 가정하지 않는다.
3. **표본·비교 분모:** 목적표본과 가용성에 따른3종 교체, 등급별 자격·기간 차이, 공통1,982관측의 기술 비교, 실제 개별 모형의170~199종을 공개한다. 표본은 다시 교체하지 않는다.
4. **불확실성과 전체 결과:** 개별CI·원p·Holm p를 함께 두고 144주검정과 전체 보조 결과의 색인을 제공한다. 넓은 CI가 허용하는 효과를 설명하고0효과·충분한 검정력 주장을 하지 않는다. 검정력이 부족하다는 것을 단지 N200만으로 확정하는 것도 피한다.

이 네 가지는 추가 유의성을 찾는 작업이 아니다. 기존 결과의 투명한 보고와 연구 질문 조정이다. 거래별 자료나 역사 빈티지가 끝내 확보되지 않으면, 제공업체 곡선 연구로 범위를 제한할지 결정해야 한다. 실제 거래 위험·실시간 예측·비용의 인과적 하방이라는 강한 주장을 유지하려면 별도 자료·설계가 필요하므로 **현재 원고의 결론으로는 방어할 수 없다.**

## 결과를 해석할 문장

발견한 것은 공식료와 표시 가격차의 조건부 불일치 및 그 정도의 서비스·등급별 차이, 그리고 여러 사전 명세의 후속 검정에서 안정적인 공통 지지가 부족하다는 사실이다. 발견하지 못한 것은 인증비용의0효과, 실제 개인의 손실률, 제출량의 인과 반응, 공급 구조의 시장 간 인과 차이, 보편적인 생산비용 하한의 진위다.

최종 권고: **조건부 기술통계 중심의 초안 작성에 착수하되, 가격 정의가 불명확한 상태를 숨긴 투고는 하지 않는다.**
''')

write('README.md',r'''
# 논문 준비 최종 검증 산출물

시작점은 `Final_Academic_Assessment.md`, 본문용 결과는 `Manuscript_Results_Summary.md`, 수치표는 `Main_Tables.xlsx`다. 문헌비교2개, 측정감사·미확인질문·미발송문의초안3개, 그림선택·보조색인이 함께 있다.

새 회귀를 실행하지 않았다. 가격 정체·원본 대조·등급 공통표본은 요청한 기술 감사다. 모든 회귀계수·CI·원p·Holm p는 기존 CSV를 재사용했고, 새 검정군이나 비용 시나리오를 만들지 않았다. Excel p값은 과학적 표기이며 매우 작은 값을0으로 반올림해 저장하지 않았다. 빈칸은 미확인/관측불가이며0이 아니다.

`tables/`에는 본문 추출과 기존 파일의 바이트 복사본이 있다. `audit/`는 원자료 보존·전수 대조·캡처시각·복사본 비교·워크북 검증, `evidence/`는 공개 원문·문서와 접근 수준, `figures/`는 기존 그림의 변경 없는 복사본이다. 새 조립·감사 코드만 `audit/code/`에 보존한다. 기존 회귀를 재실행하는 코드는 포함하지 않는다.

이 폴더의 Excel은 결과를 읽기 위한 정적 연구 표다. 원래 회귀를 Excel에서 다시 추정하는 모델이나 자동 갱신 원장으로 제공한 것이 아니다. 전체 보조 분석은 원본 위치까지 추적할 수 있다. provider 문의는 발송하지 않았다.
''')
print('Wrote all requested Markdown reports and source registry')
