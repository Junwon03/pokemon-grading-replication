from pathlib import Path
import json,csv,hashlib,shutil,collections
from capture import OUT
D=json.loads((OUT/'reproducibility/workbook_data.json').read_text());s=D['stats']
def u(sid):return next(r['requested_url'] for r in D['sources'] if r['source_id']==sid)
report=f'''# PSA 역사적 감정 수수료 조사

조사 대상: **미국 PSA 직접 제출, 카드 자체의 인증·감정**, 2022-01-01~2026-10-31. 조사·파일 작성일: 2026-11-14(한국 시간). 금액은 USD/장이다. 다른 국가 통화, 대행·딜러·GameStop 요금, 현장 즉시 감정, 사인 인증·Dual·재홀더·팩·티켓·Funko·코믹스는 기본 수수료에서 제외했다. 스포츠 카드 전용 할인도 역사 이력에는 포함하되 자격을 그대로 남겼으므로 포켓몬에 자동 적용할 수 없다.

**확인된 근거를 모은 이력이며, 전 기간의 완전한 일별 요금 시계열은 아니다.** 확인하지 못한 금액·적용 날짜·수량은 공란과 상태 코드로 표시했다. 카드별 실제 비용, Raw 가격과의 합산 및 회귀분석은 수행하지 않았다. 기존 PokeDATA 원본과 분석 결과를 수정하지 않았다.

## 확보 범위와 검증

| 항목 | 결과 |
|---|---:|
| 전체 수수료 이력 행 | {s['fee_records']} |
| 공식 과거 일반 요금 관측 행 | {s['archive_regular_observations']} |
| 서비스 페이지 월별 보존본 확보 | {s['archive_main_success']} / {s['archive_main_attempted']}개 시도 |
| 별도 과거 전체 pricing 페이지 확보 | {s['archive_pricing_success']}개 |
| specials 페이지 보존본 확보 | {s['archive_specials_success']}개 |
| 보존본의 카드 감정 할인 관측 | {s['promotion_observations']}행 |
| 추가 공식 할인 공지 | 2행 |
| 공식 시행 사건 | 46행 |
| 보조 출처로만 확인된 가격 관측 | 30행 |
| 연구 시작 직전 Regular 기준선 | 1행 |
| 출처·접근 시도 등록 | {s['sources']}건 |
| 일반 금액 변경: 정확한 시행 날짜 | **{s['exact_fee_change_dates']}개** |
| 같은 기준의 서비스별 금액 변경 | **{s['exact_fee_change_tier_events']}건** |
| 금액 변화는 확인하나 시행일 미확인 | {s['interval_fee_transitions']}개 서비스 전환 |
| 보조 자료의 동일 날짜·서비스 금액 대조 | {s['crosscheck_matches']}건 일치 / {s['crosscheck_mismatches']}건 불일치 |

할인 관측 행에는 같은 행사가 여러 보존일에 확인된 경우가 포함된다. 이를 서로 다른 캠페인 수로 해석하면 안 된다. 일반 요금의 날짜 수는 같은 날짜 여러 등급의 변경을 한 번으로 세었다. 신규 서비스, 재개만 확인된 사건, 명칭 변경, 수량 변경, 중단, 할인은 금액 변경 횟수와 구분했다. 확인이 불완전하므로 9개는 전체 역사에서 발생한 총 변경 횟수의 확정치가 아니다.

원본 HTML·이미지·CDX 목록과 SHA-256을 보존했다. 압축 응답은 받은 바이트를 원본으로 남기고, 압축 해제 및 텍스트 추출 결과를 별도로 두었다. HTTP 200이라도 빈 본문·다른 페이지로 리다이렉트한 자료는 미검증 상태로 구분했다. Cardboard Journal의 192개 중 같은 날짜·서비스의 공식 금액을 직접 대조할 수 있었던 162개는 모두 일치했다. 대조되지 않은 자료를 확정 시행일로 승격하지 않았다. [보조 자료]({u('S003')})

## 실제 시행일을 확인한 일반 금액 변경

| 시행일 | 대표 변경 | 근거 |
|---|---|---|
| 2022-10-07 | Bulk $22 → $18. CC, 최소 25장, DV $199. 별도 TCG $15 한시 행사도 공지. | [PSA 공지]({u('S018')}) |
| 2023-01-04 | Value $30 → $25, Regular $100 → $75. Value Bulk $19·Value Plus $40 및 자격 개편도 별도 기록. | [PSA 공지]({u('S018')}) |
| 2025-01-17 | TCG Bulk $14.99 → $16.99; Value Bulk $18.99 → $19.99; Express $129 → $149; Super Express $249 → $299; Walk-Through $499 → $599; Premium 개별 요금도 인상. | [1/16 공지]({u('S007')}), [1/17 요금표]({u('A033')}) |
| 2025-04-08 | TCG Bulk $16.99 → $18.99. TAT 변경일 4/7과 구분. 최초 발표일은 미확인. | [당시 공식 공지 보존본]({u('F001')}) |
| 2025-09-25 | Value Bulk $19.99 → $21.99; Value $24.99 → $27.99; Value Plus $39.99 → $44.99. TCG Bulk는 변경 없음. 최초 발표일은 미확인. | [당시 공식 공지 보존본]({u('E001')}) |
| 2026-02-10 | Value Bulk $24.99; Value $32.99; Value Plus $49.99; Value Max $64.99; Regular $79.99. TCG Bulk를 CC 전용 Value Bulk로 통합. | [PSA 공지]({u('S004')}) |
| 2026-05-14 | Super Express $299 → $349. Value Bulk 최소 50장 조건은 별도 5/18 시행. | [PSA 공지]({u('S010')}) |
| 2026-09-09 | Express $149 → $199. Regular→Priority, Walk-Through→Premier 개명은 금액 인상과 구분. | [PSA 공지]({u('S009')}) |
| 2026-10-29 | Value 신규 접수 $39.99로 재개, MIV $500. 중단 전 마지막 게시 요금은 $32.99. | [10/28 발표]({u('S005')}) |

각 등급의 개별 변경액과 출처는 `PSA_Fee_Changes.csv`에 있다. 2025-01-17 Premium 개별 금액은 공식 공지의 시행일과 같은 날의 공식 전체 요금표를 함께 근거로 삼았다. 2023-01-04 공지의 “현재 시행”을 사용했으며 확인되지 않은 1월 1일로 소급하지 않았다.

## 접수 중단·재개와 할인

- 2022-05-10 Economy $50의 전체 CC 회원 접수 재개, 6/9 Value $30 재개(CC·최소 20장·DV $499·1996~2022 카드)를 확인했다. 6/16에는 최소수량 제한이 없어졌다. 6/16 공지는 금액을 다시 쓰지 않았으므로 해당 사건 행의 금액은 공란이다. [PSA 공지]({u('S018')})
- 2026-06-02부터 Value Bulk·Value·Value Plus·Value Max의 **신규 접수**가 중단됐다. 기존 주문은 계속 처리한다. 중단 행의 fee는 공란이며 과거 게시 금액을 제출 가능한 선택지로 취급하지 않았다. [5/28 발표]({u('S008')})
- Standard는 9/14 $59.99, MIV $1,000으로 새로 열렸다. 기존 Value 계열 전체의 재개가 아니다. Value는 10/29 오전 8시 PT에 $39.99로 열렸다. Standard·Priority TAT 개선은 10/28 오전 8시 PT이며 가격 변경과 구분했다. [9/9 공지]({u('S009')}), [10/28 공지]({u('S005')})
- 2022년 July National $18 행사는 온라인 직접 제출도 대상이었다. CC·최소 20장·DV $199·표준 크기 조건 및 7/31 종료를 확인했다. 본문 보도자료일 7/7과 웹 게시일 7/8을 구분하고 정확한 시작일은 공란으로 두었다. [PSA 발표]({u('S014')})
- 포켓몬에 직접 관련된 사례로 2024년 7/15 보존본의 Pokémon $13.99 행사(CC·최소 15장·DV $200·1990년 이후·7/15 마감)와 11/22 보존본의 Pokémon $13.99 행사(CC·최소 20장·MIV $200·11/30 마감)를 확인했다. 같은 가격이어도 자격이 달라 별도 기록했다. 이는 관측 당시 게시 조건이며 조기 철회 여부까지 입증한 것은 아니다. [7월 보존본]({u('B021')}), [11월 보존본]({u('B025')})

## 오버차지·상위 서비스 규정

1. **과거 일반 원칙:** 2022-04-21과 2023-01-21 약관 보존본은 PSA가 신고가액을 받아들이지 않고 적정 서비스 요금 지급을 감정 완료 조건으로 요구할 수 있다고 명시한다. 각 조항의 최초 도입일은 확인하지 못했다. [2022 약관]({u('D001')}), [2023 약관]({u('D002')})
2. **2023년 특별 예외:** Value $25·Value Bulk $19 카드의 감정 후 가액이 $500~999이면 해당 카드에는 $75 대신 $40을 청구한다는 요금표 문구가 존재한다. 일반적인 “무조건 Regular 업그레이드”로 코딩하면 이 시기 비용 규칙을 잘못 기록하게 된다. 도입·폐지일은 미확인이다. [2023-03-15 보존본]({u('A013')}), [2023-07-19 보존본]({u('A016')})
3. **2026년 약관:** MIV는 감정 후 공정시장가액을 고려한 보장 상한이다. PSA는 가액이 상한을 초과하면 적정 상위 등급 요금을 요구할 수 있고, 거절·미지급 시 최초 제출 등급 요금과 반송 비용이 발생할 수 있다. 서비스 조정 합계 $500 또는 접수 시 고지된 더 낮은 한도 이내는 별도 통지·추가 승인 없이 결제할 수 있다는 조항도 확인했다. 이 약관을 2022~2025년에 소급하지 않았다. [2026-03-09 보존 약관]({u('D005')}), [현행 약관]({u('S012')})
4. 현행 FAQ는 주문 전체가 아니라 해당 카드의 서비스만 조정하며 추가 비용을 통지한다고 설명한다. 약관의 무통지 결제 권한과 FAQ의 일반 절차는 서로 다른 층위의 안내로 함께 보존했다. 현행 페이지를 열람했다는 사실만으로 과거 모든 날짜의 동일 절차를 입증할 수 없다. [FAQ]({u('S013')})
5. Premium 10은 고정액이 아니다. 2024-10-02 보존본은 기본 $7,999, 2025-01-17 보존본은 기본 $9,999이며 각각 가액 $350,000 초과분에 $10,000 또는 그 일부마다 $399 가산 규칙이 있다. $250,001 이상 표기는 상한이 아닌 하한으로 분리했다. 개별 카드 비용은 계산하지 않았다. [2024 표]({u('A030')}), [2025 표]({u('A033')})

위 규정은 `PSA_Upcharge_Policies.csv`에 출처·관측일·불확실성을 함께 저장했다. 수수료에 배송료·보험·세금·회원 연회비를 합산하지 않았다. 멤버십 **가입 조건**은 수집했으나 연회비의 완전한 역사와 카드당 배분은 조사·추정하지 않았다.

## 미확인 구간과 사용상 한계

- **2022-01-01 초기 상태:** Regular는 2021-12-29 공지가 기준선이다. 다른 등급의 1/1 상세 상태는 모두 확인되지 않았다. 2022-03-07 전체 요금표에 Economy $50/CC가 보이지만 서비스 페이지에는 없고 5/10에는 전체 회원 재개 공지가 있어, 할당 접수와 일반 개방을 혼동하지 않았다.
- **2023년 하반기~2024-10-01:** 앞뒤 가격은 확인했지만 중간 서비스 페이지 보존본 12개가 열리지 않았다. 일반 요금 13개 전환의 실제 시행일과 중간 변경 횟수는 미확인이다. 예컨대 Express $150→$129는 2023-08-01 이후~2024-10-02 이하의 변화만 확인한다. Premium 전환의 앞 근거일은 2023-07-27이다. 2025 공식 회고가 2024년 2월 업데이트를 언급해도 모든 개별 요금의 정확한 날짜를 만들 근거가 되지는 않는다.
- **Value Max 신설:** 2025-02-23에 $59.99 별도 등급이 확인되지만 이를 출시일로 만들지 않았다.
- **2026년 기간 말:** 9/20·10/8 서비스 페이지 보존본을 확보하지 못했다. 9/9·10/28 공지로 핵심 변경은 확인했고, 10/30 보조 관측은 별도 상태다. 모든 Premium 상세 요금의 10/31 지속 여부와 10/31 당일 전체표는 직접 확인하지 못했다. 마지막 **공식 가격 시행 근거**는 10/29이지 10/31 보존본이 아니다.
- **할인:** 게시 종료일은 예정 마감이다. 정확한 시작일·조기 철회·보존본 사이 캠페인의 누락을 모두 검증한 것은 아니다. 빈 광고 페이지나 보존본 접근 실패를 “할인 없음”으로 바꾸지 않았다.
- **가액 용어:** DV $499와 MIV $500, DV $1,499와 MIV $1,500을 임의 통일하지 않았다. 회원 또는 수량 조건이 없는 보존본은 이전 조건을 자동 이월하지 않았다.

상세 공백 7건은 `PSA_Unverified_Intervals.csv`, 전체 접근 결과는 `PSA_Sources.csv`에 있다. 일별 보간이나 공란 채우기를 하지 않았으므로 이 자료 자체를 완성된 공통 일별 비용 변수로 사용하면 안 된다.

## 파일과 재현

- `PSA_Historical_Fees.csv`: 567행의 관측·공식 시행·할인·중단 이력. 기록 종류와 확인 상태로 필터링한다.
- `PSA_Historical_Fees.xlsx`: 서비스별 마지막 공식 금액 근거 비교, 전체 이력, 변경 기록, 출처. 비교표는 근거 행에 수식으로 연결된다.
- `PSA_Fee_Changes.csv`: 정확 시행 사건과 날짜 범위만 확인된 변화를 분리한 기록.
- `PSA_Sources.csv`: URL, 접속 결과, 확인 상태, 보존 경로, SHA-256.
- `PSA_Upcharge_Policies.csv`, `PSA_Unverified_Intervals.csv`, `PSA_Cross_Validation.csv`: 규정·공백·금액 대조.
- `PSA_Service_Comparison.csv`, `PSA_Service_Regime_Observations.csv`: 마지막 공식 금액 근거 비교와 가격·조건별 관측 묶음. 묶음의 처음·마지막 근거일은 연속 적용 기간이 아니다.
- `PSA_Excluded_Offers.csv`: 검토 과정에서 범위 밖으로 제외한 행사 유형.
- `PSA_Data_Dictionary.md`: 필드·상태 해설.
- `evidence/`: 수집 원본과 추출 텍스트. `reproducibility/`: 생성 코드·검증 요약·파일 무결성 목록.

저장 폴더: `{OUT}/`
'''
(OUT/'PSA_Fee_Research_Report.md').write_text(report,encoding='utf-8')
dictionary='''# 데이터 필드와 상태

원본은 evidence 폴더에 보존했다. CSV의 공란은 미확인/원문에 명시되지 않음이며 0으로 바꾸지 않는다. 각 행은 한 서비스의 한 공식 사건 또는 한 보존 시점의 관측이다. 중복 원문 관측을 서로 독립적인 변경 사건으로 세지 않는다.

| 필드 | 의미 |
|---|---|
| record_id / source_id | 안정적인 이력 행 ID / 출처 ID |
| service / service_original | 정리한 등급명 / 당시 원문 서비스·행사명. Regular와 Priority, Walk-Through와 Premier는 개명 전후 이름을 분리 |
| record_type | 공식 시행 사건, 공식 과거 가격 관측, 할인 관측, 공식 할인 공지, 보조 관측, 연구 직전 기준선 |
| offer_type | standard / limited_time_promotion / bundled_promotion. Grade & Sell은 판매 조건을 동반 |
| fee_usd / fee_basis | USD/장. per_card 정액, starting_at 시작 요금. 추가 가산 가능성을 별도 규정 참조 |
| max_value_usd / value_floor_usd / value_term | 원문 상한 / 하한 / DV 또는 MIV. Premium 10 하한을 상한으로 쓰지 않음 |
| membership / min_cards / minimum_condition | 당시 명시된 회원·수량 조건. min_cards=0은 원문에서 최소수량 제한 없음이 확인된 경우에만 사용 |
| announcement_date | 원문에서 확인된 발표일. 최초 발표일 미확인은 공란. 보도자료 본문 날짜와 웹 게시일 차이는 비고에 기재 |
| effective_start_date | 실제 시행이 명시된 날짜. 관측·보존일로 대체하지 않음 |
| effective_end_date / end_status | 해당 요금·자격 구간의 확인된 끝 또는 예정 행사 마감. 다음 공식 old→new 요금 공지 전날로 산출한 경우 이를 상태 코드로 명시. 중단에 따른 종료는 요금 취소가 아닌 신규 접수 가용성의 종료 |
| observed_date | Wayback 캡처의 UTC 날짜, 보조 자료의 점검일 또는 공식 할인 공지 게시일. 시행일과 구분 |
| availability / fee_semantics | 신규 접수 가능 여부와 금액 의미. paused 신규 접수 행의 fee는 공란. secondary paused_last_posted_fee는 이전 마지막 가격일 뿐 구매 가능한 가격이 아님 |
| eligibility / exclusions | 카드 연도·범주·크기·행사별 제출 자격과 제외. 스포츠/Star Wars/ONE PIECE 전용을 포켓몬 공통 요금으로 사용하지 않음 |
| estimated_turnaround | 맥락을 위한 원문 예상 처리 기간. calendar/business 구분을 보존했으나 처리기간 전체 개정 이력을 보장하지 않음 |
| verification_status | official_confirmed, official_archive_point_only, official_archive_promotion, secondary_only 등. 직접 검증/일자 불확실/보조 자료 구분 |
| source_url / supporting_source_ids | 주 근거 URL와 보강 근거 출처 ID |

## 변경 파일

event_date_status=official_exact인 사건 중 change_type=fee_change 또는 fee_change_on_reopening, old/new가 모두 있고 서로 다른 경우만 일반 금액 변경을 셌다. 연구 전 2021-12-29 기준선은 제외했다. 2026-10-29 Value는 중단 전 마지막 요금 대비이며 중단 중 사용할 수 있던 요금 대비가 아니다.

interval_censored는 마지막 구 요금 보존일 **초과**, 최초 신 요금 보존일 **이하**라는 범위만 확인된 것이다. event_date는 공란이다. 이 기간에 한 번만 변경됐다고 가정하지 않는다. first_listing_date_not_launch_date는 요금표 첫 등장일과 실제 출시일이 다를 수 있음을 뜻한다.

## 출처 파일

captured는 원본을 저장했다는 뜻이지 모든 본문·기간·자격을 검증했다는 뜻이 아니다. unavailable, captured_no_extractable_text, redirected_article_not_preserved를 구분한다. archived point의 수수료·상한·수량은 해당 시점 관측만 입증한다. source ID의 A=서비스 페이지, B=specials, C=전체 pricing, D=약관, E/F=과거 업데이트 공지. S=현행/날짜가 있는 공식 페이지·보조 자료·CDX 목록·실패 시도다.

source_type=secondary인 Cardboard Journal은 공식 금액 대조 및 직접 확보하지 못한 보조 관측에만 사용했다. 보조 페이지가 주장하는 변경 관측일을 공식 시행일로 바꾸지 않았다. 현행 웹페이지의 열람일은 연구 종료일 이후이므로 그 금액을 과거 기간에 소급하지 않았다.

서비스 비교의 마지막 금액 근거와 회원·최소수량은 같은 행에서 가져온다. 더 늦은 접수 중단·수량 변경은 availability_note를 별도로 읽는다. unknown 최소값이 0처럼 보이지 않도록 XLSX 연결 수식은 공란을 보존한다.
'''
(OUT/'PSA_Data_Dictionary.md').write_text(dictionary,encoding='utf-8')
for f in Path(__file__).parent.glob('*.py'):shutil.copy2(f,OUT/'reproducibility'/f.name)
shutil.copy2(Path(__file__).with_name('workbook.mjs'),OUT/'reproducibility/workbook.mjs')
shutil.copy2(OUT/'evidence/S015/original.bin',OUT/'evidence/S015/official_chart.png')
print('Korean report and dictionary saved')
