from pathlib import Path
import json
import pandas as pd

D=Path(__file__).parent
E=pd.read_csv(D/"Event_Feature_Support.csv")
T=pd.read_csv(D/"Transaction_Coverage_By_Grade.csv")
C=pd.read_csv(D/"Exploratory_Descriptive_Comparisons.csv")
S=pd.read_csv(D/"Stable_Event_Quality.csv")
M=pd.read_csv(D/"Model_Support_and_Status.csv")
Z=pd.read_csv(D/"Notable_Card_Events.csv")
R=pd.read_csv(D/"Official_Card_Metadata_Audit.csv")
V=json.loads((D/"Validation.json").read_text())

def table(header, rows):
    def line(x):
        return "| "+" | ".join(str(v).replace("|"," / ") for v in x)+" |"
    return "\n".join([line(header),line(["---"]*len(header)),*(line(row) for row in rows)])

def info(name,text):
    (D/name).write_text(text.strip()+"\n",encoding="utf-8")

def num(v,d=0):
    return "—" if pd.isna(v) else f"{float(v):,.{d}f}"
def quantile(v):
    return "—" if pd.isna(v) else f"{float(v):,.2f}".rstrip("0").rstrip(".")
def pct(a,b):
    return "—" if not b else f"{a/b:.2%}"
def span(s,d=0):
    a,b=s.min(),s.max()
    return num(a,d) if a==b else num(a,d)+"–"+num(b,d)
def grade(g):
    return f"PSA {g}" if g else "Raw"

support_table=table(
    ["등급","가격 일자","숫자 volume / 가격 일자","null","명시 0","양수"],
    [[grade(r.grade),num(r.price_dates),num(r.volume_numeric_dates)+" / "+pct(r.volume_numeric_dates,r.price_dates),
      num(r.volume_null_dates),num(r.volume_zero_dates),num(r.volume_positive_dates)] for r in T.itertuples()])
reconcile_table=table(
    ["등급","숫자 volume과 전체 마켓 동일일","숫자 volume과 eBay 동일일","양수 volume과 전체 마켓 동일일","양수 volume과 eBay 동일일","양수 volume과 eBay 7일 합"],
    [[grade(r.grade),pct(r.vol_eq_all_records,r.volume_numeric_dates),pct(r.vol_eq_ebay_records,r.volume_numeric_dates),
      pct(r.vol_positive_equals_all,r.volume_positive_dates),pct(r.vol_positive_equals_ebay,r.volume_positive_dates),
      pct(r.vol_positive_equals_7d_ebay,r.volume_positive_dates)] for r in T.itertuples()])
coverage=table(
    ["등급","저장 ID / eBay ID","eBay 기록 일자","저장 eBay 비기록 최장","유효 인접 표시가격 중 동일","표시가격 연속 불변 최장"],
    [[grade(r.grade),f"{num(r.all_saved_provider_ids)} / {num(r.ebay_saved_provider_ids)}",num(r.ebay_saved_trade_days),
      num(r.max_no_saved_ebay_between_trade_days)+"일",pct(r.price_unchanged_pairs,r.price_adjacent_valid_pairs),
      num(r.longest_unchanged_price_calendar_values)+"개"] for r in T.itertuples()])
info("Data_Feasibility_Audit.md",f"""
# 데이터 가용성과 거래량 필드 감사

**보존한 숫자 volume은 같은 카드·등급·UTC 일자의 PokeDATA 전체 저장 거래 건수와 거의 일치한다.** PSA 9·10에서 eBay 기록에만 대조하면 일치율이 낮았다. 이 차이를 일주일 후행 eBay 합계로도 설명하기 어렵다. 결과는 이 보존 시점과 제공업체의 거래 레코드에 대한 내부 검증이다. 공식 문서는 별도의 가격 API를 설명하며 해당 역사 필드의 생성·정정 규칙은 명시하지 않는다. [PokeDATA PRO](https://www.pokedata.io/pro) · [공식 API 설명](https://documenter.getpostman.com/view/16115980/2sA3JF9iWW)

## 전수 자료 범위

최종 200장의 가격 JSON 1,453개를 다시 읽었다. 배열 구분은 ebay_avg(표시가격 및 volume), transactions(저장 판매기록), tcgplayer(이번 대조의 대상에서 제외)다. 거래 활동을 계량지표로 사용하기 전에 날짜, 등급, 공급자 내부 거래 ID 및 공개된 마켓 라벨로 대조했다.

{support_table}

200장·세 등급의 명시 null을 그대로 두었다. 누락 키와 비정상 수치는 없었다. 보존 레코드가 없는 날 표의 0은 해당 배열에 저장된 행 수다. 전 시장 거래 0이나 volume 결측값의 대체를 뜻하지 않는다.

{reconcile_table}

양수 volume의 전체 저장 마켓 상대 불일치는 Raw 486/181,031, PSA 9 492/68,075, PSA 10 656/91,228일이다. 보존된 마켓 구성이 다르다. 포함 범위의 예로 PSA 9·10 합계에는 eBay와 Fanatics Collect·Goldin 등의 레코드가 섞여 있다. Raw의 두 동일일 일치율은 이 스냅샷에서 확인한 거래 행이 모두 eBay로 분류돼 같다. 등급별 전체 마켓과의 높은 일치 근거는 공통 날짜별 집계와 양립하지만, 동일한 알고리즘이나 시장 전체 커버리지를 공식적으로 입증하지 않는다. 판매 레코드가 일부 있는데도 volume이 null인 날이 각 등급에 있다. 7일 후행 eBay 합계의 일치율은 비교 진단이며 다른 이동창이나 가격 산식에 관한 검정을 수행한 것은 아니다.

{coverage}

위 최장 공백은 개별 카드·등급의 두 저장 eBay 거래일 **사이**만 센 뒤 등급별 최댓값을 표시했다. 가격 불변은 유효 가격이 연속해서 관측된 기간의 값 수다. 하루도 기록이 없거나 조회 기간이 다른 카드의 시작 전·종료 후는 이 숫자로 추정하지 않는다. 가격 불변 비율은 보존 전기간의 양수 인접 표시값이며 연구기간 한정 비율과 분모가 다를 수 있다.

## 중복과 판매 확정의 범위

카드·등급 안에서 날짜·공급자 ID가 빠지거나 공급자 ID가 중복된 행은 없었다. 확인 가능한 eBay 상품 ID에서 동일 ID의 추가·다일자 레코드는 발견되지 않았다. 상품 ID 미제공 eBay 행은 Raw 1, PSA 9 1,252, PSA 10 1,696행이다. 서로 다른 ID를 부여한 재게시와 다수 수량 판매, 결제·취소·구매자 반품, 플랫폼 전수 누락은 이 구조로 확인할 수 없다. 기록의 날짜와 sold_price는 보존 응답에서 관측했으며 가격 결제와 판매 완료 상태는 별도 검증할 수 없다. 연구용 USD 표시가격과 원천 판매 레코드의 가격 숫자는 분리했다. 후자의 개별 통화·정산·비용 포함 여부는 미확인이다.

## 파일

[200장 넓은 표](Transaction_Coverage_By_Card.csv)는 최초·최종 날짜, 숫자 volume 비율, 저장 eBay 수·일치율, 최장 격차와 가격 정체, 사전 28일 사건별 지원 집계를 담는다. [카드×등급 600행](Transaction_Coverage_By_Card_Grade.csv), [등급 총계](Transaction_Coverage_By_Grade.csv), [사건 276행](Event_Feature_Support.csv)을 함께 참조한다.
""")

qualities={"C1_multiple_saved_trade_days_and_updates":"C1 저장 거래 ≥2일 및 갱신 ≥2회",
           "C2_limited_saved_trades_and_updates":"C2 기록 제한 및 갱신 ≥2회",
           "C3_sparse_display_updates":"C3 갱신 ≤1회",
           "C4_no_trade_or_numeric_volume_evidence":"C4 갱신 ≥2회, eBay·숫자 volume 둘 다 없음"}
qualities_table=table(["분류","PSA 9 안정 31건","PSA 10 안정 99건","합계"],
    [[lab,*[int(S.loc[S.grade.eq(g)&S.post_data_quality_class.eq(k),"events"].sum()) for g in (9,10)],
      int(S.loc[S.post_data_quality_class.eq(k),"events"].sum())] for k,lab in qualities.items()])
pre_table=table(["등급","사건","숫자 volume이 전혀 없는 사건","숫자 volume 관측 일수 중앙값 / 28",
                 "eBay 기록 ≥1일","28일 전체 저장 마켓 일치","eBay 28일 전체 일치"],
    [[grade(int(g)),len(z),int(z.pre_volume_numeric_days.eq(0).sum()),num(z.pre_volume_numeric_days.median(),1),
      int(z.pre_saved_ebay_trade_days.gt(0).sum()),int(z.pre_volume_and_all_market_count_exact_days.eq(28).sum()),
      int(z.pre_reconciled_28d_saved_ebay_records.notna().sum())] for g,z in E.groupby("grade")])
info("Liquidity_and_Price_Updating.md",f"""
# 거래 기록과 표시가격 갱신

안정 사건 130건 중 **106건(81.54%)**에는 사후에 여러 날짜의 보존 eBay 기록과 여러 번의 가격지표 변경이 함께 있었다. 이 사실은 안정 사건 상당수에 거래기록이 동반됐음을 보여준다. 시장 거래가 활발했는지와 회복력이 얼마나 있었는지는 체결 완전성·매물·호가 없이 판단할 수 없다.

{qualities_table}

갱신 0~1회 23건(17.69%)에는 **0회 12건**, 사후 eBay 기록·숫자 volume이 둘 다 없었던 **11건**이 포함된다. 이 11건은 모두 C3에 속한다. C4가 0건이라는 사실은 거래가 모두 검증됐다는 뜻이 아니다. 일부 안정은 표시가격의 낮은 갱신과 동시에 발생했고, 그 원인이 실제 거래 부족인지는 판정할 수 없다. C3의 나머지 12건에는 eBay 기록이 있어 기록 출현과 가격지표 변경 자체도 별개의 현상이다.

{pre_table}

사전 거래 기간은 사건일을 제외한 t−28~t−1이다. 기존 사전 갱신 비교는 t−28~t의 28개 변화쌍을 사용해 사건일의 가격 변화가 포함된다. 원 방식대로 재계산해 일치 여부를 확인했다. 사후 t+1~t+28의 갱신은 전일 표시가격과 직접 비교했다. 전체 저장 마켓으로 비교한 9/4건은 범위 진단이다. 기존 eBay 조건이나 회귀 기준을 대체하지 않는다.

저장 기록 수 사분위에서 PSA 9의 D28 중앙값은 하단 12.99%, 상단 7.24%이고, PSA 10은 하단 0.00%, 상단 5.21%다. 저장 수가 많은 쪽에서 15% 초과 낙폭 비중은 두 등급 모두 작았으나, 중앙값은 등급마다 방향이 달랐다. PSA 10 하단에는 평탄한 표시값 사례가 많으며, 몰림과 비교집단 구성의 영향을 배제할 수 없다. 사후 갱신으로 표본을 거르지 않았고, 저장 판매 빈도와 시장 유동성을 같은 변수로 사용하지 않았다.

[품질 분류](Stable_Event_Quality.csv) · [사건별 지원](Event_Feature_Support.csv) · [기술 비교](Exploratory_Descriptive_Comparisons.csv)
""")

labels={"pre_saved_ebay_records":"사전 보존 eBay 기록 수","focal_pop_at_t":"해당 등급 POP 수준",
        "total_pop_at_t":"Total POP 수준","focal_pop_pre_delta":"해당 등급 사전 POP 증가 장수",
        "focal_pop_pre_growth_pct":"해당 등급 사전 POP 증가율","total_pop_pre_growth_pct":"사전 Total POP 증가율",
        "grade_r28":"사전 28일 등급 로그수익률","raw_volatility":"사전 28일 Raw 변동성"}
floors=[]
for key,name in labels.items():
    for r in C[C.feature.eq(key)].itertuples():
        floors.append([grade(r.grade),name,quantile(r.feature_q1)+" / "+quantile(r.feature_q3),
                       f"{r.low_n}/{r.low_cards} · {r.high_n}/{r.high_cards}",
                       num(r.low_median_drawdown,2)+"% / "+num(r.high_median_drawdown,2)+"%",
                       f"{r.low_large_share:.1%} / {r.high_large_share:.1%}"])
floor_table=table(["등급","지표","Q1 / Q3","하 / 상 사건·카드","D28 중앙값 하 / 상","큰 하락 비율 하 / 상"],floors)
control_path=D.parent/"Pokemon_Heterogeneity_Analysis/Adjusted_Exploratory_Results.csv"
P=pd.read_csv(control_path)
foci={"raw_volatility":"Raw 변동성","grade_log_pop":"등급 POP 수준", "grade_pop_growth":"사전 등급 POP 로그 성장"}
prior_table=table(["등급","기존 변수","계수 %p/표준편차","95% CI","원 p / Holm p","N / 월"],
   [[grade(r.grade),foci[r.variable],num(r.coefficient_pp_per_sd,2),
     f"[{num(r.ci_low,2)}, {num(r.ci_high,2)}]",f"{r.p:.3f} / {r.p_holm:.3f}",f"{r.n} / {r.months}"]
    for r in P[P.focal].itertuples()])
new_table=table(["등급","완전 사건 / 전체","카드","월","양수 volume eBay 일치","판정"],
   [[grade(r.grade),f"{r.joint_complete}/{r.all_events} ({r.share_complete:.2%})",r.cards,r.months,
     f"{r.positive_volume_same_utc_count_agreement:.2%}","미추정"] for r in M.itertuples()])
info("Exploratory_Results.md",f"""
# 탐색적 기술 비교와 모형 실행 가능성

최종 200장에 속한 103장의 기존 접근 사건 276건에 자료를 연결했다. 가격경로의 D28 분류, 분석 기간, 비용 지원 여부와 원래 D를 그대로 사용했다. 아래 비교는 사건별 기술통계이며 반복 카드·월 관측이 포함된다. 각 등급의 하단은 Q1 이하, 상단은 Q3 이상이다. 동점은 포함하며 순위 절단 비교에 p값을 부여하지 않았다.

{floor_table}

높은 누적 POP 그룹에서 큰 하락 사건 비율은 두 등급 모두 낮았다. 반면 PSA 10은 높은 수준 그룹의 D28 중앙값이 커서 순서가 바뀐다. 수준이 더 큰 카드의 하방이 일관되게 작다는 근거는 부족하다. 사전 성장률과 수준 및 장수 증가는 다르다. PSA 10에서는 높은 등급·Total 성장률 그룹의 중앙값이 높았다. PSA 9에서 등급 성장률은 큰 차이가 없고 Total 성장률의 중앙값은 상단에서 소폭 높다. 사전 등급 수익률이 높았던 상단에서 D28이 큰 방향은 두 등급에서 나타난다. 이는 평균회귀나 직전 상승 조정과 양립하는 기술 패턴이며 사후 원인을 식별하지 않는다.

## 기존 통제 모형과 대조

가격 수준, 직전 가격 경로 및 달력 월을 통제하고 카드·월 이중 군집을 적용했던 기존 이질성 결과를 그대로 인용한다. 같은 표에서 월 군집은 양쪽 모두 12개다. 조사 결과를 추가 분석과 혼합하지 않았다.

{prior_table}

사전 성장의 계수는 양수지만 Holm 보정 후 5%를 충족하지 않는다. POP 수준 및 사전 Raw 변동성에도 보정 후 근거가 없다. 범위가 관측된 접근 사건 내부이므로 인과적 인증 공급효과가 아니다.

## 새 모형과 비용선 대비

{new_table}

두 등급 모두 사전 고정한 공동 관측 지원과 거래정합 기준을 충족하지 못했다. 5건은 한 카드(EN-083)에 집중됐다. 28일을 전체 저장 마켓 수와 대조하면 PSA 9 9건, PSA 10 4건이며, 이 대체 정의도 관측 지원이 작다. 기존 임계값 변경, 거래수 결측의 대체, 모형의 새 유의성 탐색을 하지 않았다. 객관적인 개별 카드의 수요·시장 유동성·전수 공식 희귀도 자료가 없어 해당 수준·상호작용도 추정하지 않았다.

기존 원가선의 매칭은 PSA 9 6/86(6.98%), PSA 10 66/190(34.74%)이며 최대 절대 표준화 차이는 각각 1.098과 .473이었다. 규칙의 성공률 ≥50%, 균형 ≤.25를 충족하지 않아 D를 유지한다. 낮은 변수 지원·비유의성·비교군 부재는 서로 다른 사유이며, 새 관측 비교는 비용선 고유의 관계를 보여주지 않는다.

[기술 비교 원표](Exploratory_Descriptive_Comparisons.csv) · [새 모형 지원](Model_Support_and_Status.csv) · [연구 규칙](Analysis_Protocol.md)
""")

names={"JP-099","JP-076","JP-092","JP-043","EN-043","JP-034","JP-064","EN-090","JP-045","EN-083","EN-022","EN-069"}
assert names==set(Z.Sample_ID)
summary=[]
for (sid,g), x in Z.groupby(["Sample_ID","grade"],sort=False):
    a=x.iloc[0]
    summary.append([sid,a.Card_Title,grade(g),len(x),span(x.drawdown,2)+"%",span(x.pre_saved_ebay_records),
                    span(x.pre_volume_numeric_days),span(x.post_saved_ebay_records),span(x.follow_updates)])
cases_header=["표본","카드","등급","사건","D28 범위","사전 eBay 기록","사전 숫자 volume 일수","사후 eBay 기록","사후 갱신"]
detail=table(["카드와 등급","UTC 접근일","원가선 / PSA 표시가 USD","D28 / 종점 %","직전 POP 수준 / +장수 / 증가율","사전 eBay 기록 / volume 일수","사후 eBay 기록 / 갱신"],
 [[f"{r.Sample_ID} · {int(r.grade)}",r.date,f"{num(r.cost_line_at_event,2)} / {num(r.grade_price,2)}",
   f"{num(r.drawdown,2)} / {num(r.return28,2)}",f"{num(r.focal_pop_at_t)} / {num(r.focal_pop_pre_delta)} / {num(r.focal_pop_pre_growth_pct,2)}%",
   f"{r.pre_saved_ebay_records} / {r.pre_volume_numeric_days}",f"{r.post_saved_ebay_records} / {r.follow_updates}"]
  for r in Z.sort_values(["Sample_ID","date"]).itertuples()])
info("Notable_Card_Market_Structure.md",f"""
# 지정 카드 12장의 거래 기록과 하방 경로

전체 276건의 D28 중앙값은 PSA 9 10.36%, PSA 10 4.33%다. 지정 카드 12장의 해당 등급 사건 44건을 모두 싣는다. 저장 거래 수는 eBay 레코드로, 시장 전체의 거래·매물은 알 수 없다. 전수표에 있는 데이터가 비교 대상이며 지정 카드들은 추론용 표본을 새로 구성하기 위해 고른 카드가 아니다.

{table(cases_header,summary)}

Umbreon 067과 Entei V 213은 세 사건 모두 D28이 5% 이하였다. 두 카드 모두 사후 보존 eBay 기록과 표시가격 변경이 반복됐다. Red's Pikachu 270도 세 사건에서 D28이 0%였고 후속 가격이 7~12회 갱신됐다. EN-083 Charizard ex 199의 PSA 9는 사후 기록 167~216건과 28회 갱신이 있었지만 낙폭이 13.44%인 사건도 있었다. 활발한 저장기록만으로 모든 사건이 안정적인 것은 아니다.

반대로 Sylveon GX 92의 유일한 PSA 9 안정 사건은 사전 eBay 기록 1건, 사후 0건, 사후 표시가격 갱신 0회였다. 이 사건의 평탄함은 거래와 갱신이 충분한 시장의 안정성으로 판정할 수 없다. Dusknoir TG06의 PSA 10 네 사건은 D28이 모두 0%였지만 후속 기록 1~6건, 갱신 1~3회였다. 사례당 표시가격의 작은 변화와 낮은 관측 빈도를 구별해 읽는다.

JP-043 Blastoise ex 009는 PSA 10의 세 사건 모두 20.02~51.88% 하락했다. EN-043 PSA 9는 64.75% 하락했고 후속 eBay 8건·갱신 7회가 있었다. 두 판본·등급은 직접 대조군이 아니며 같은 이름의 포켓몬이 비슷한 하방을 보장하지 않음을 보여준다. JP-034 Pikachu V 030도 PSA 10 사건 내 0~39.66%가 공존했다. 같은 카드·등급의 Flareon 188, Detective Pikachu SM190, Mew ex 151에는 안정과 큰 하락이 함께 있었다. 사전 가격, POP, 보존 거래 차이가 후보 설명이지만 거래원인·발매 재고·시장 시점을 통제한 효과는 확인할 수 없다.

## 사건별 경로

사전 거래와 volume 범위는 사건일을 빼고 28일이다. 직전 POP 수준은 접근일 UTC 자정 기준 마지막 확인 상태이며, 변화는 28일 전 기준과의 차이다. 사후 거래 및 갱신은 품질 설명에만 사용한다.

{detail}

세트·번호·Spec, 사전·사후 거래 날짜 수 및 원 응답의 가격 중앙값은 [44개 사건 CSV](Notable_Card_Events.csv)를 참조한다. 12장의 공식 번호·상품·판본 근거와 미확인은 [공식 메타데이터 감사](Official_Card_Metadata_Audit.csv)에 있다.
""")
