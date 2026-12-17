# 분석 E 검증 보고서

2026-12-17 KST. 분석 전에 [동결 규칙](../../protocols/follow_up_E/E_Analysis_Protocol_Frozen.md)의 SHA-256을 [해시 파일](../../protocols/follow_up_E/E_Protocol_Freeze.sha256)에 기록했다.

`74ae4150bd76627a032950e1b7caf0cc30597384cc4301caa9e0f585a4cffcde`

| 검증 항목 | 결과 |
| --- | --- |
| 연구 입력 보존 | 최신 영문 원고·SI, Dossier, 동결 코드·프로토콜 참조 및 분석 입력 포함 219개 파일의 내용 해시를 입·출력 시 확인했다. 개별 경로와 해시는 `Input_SHA256.csv`에 있다. 영문 원고·SI, 공식료, 원본 및 공개 패키지의 파일 내용은 감사 대상이다. |
| 가격·POP 일치 | 원본 가격 CSV의 월말 USD 값이 동결된 비용 패널의 기준가격과 일치했다. 200종, 199,715개 등급행이 원본 POP JSON과 동일했다. 87,071개의 상태 시각에서 기존 Total과 다시 합산한 값이 일치했다. |
| 날짜 | 월말 UTC 기준으로 동시점까지의 POP만 채택했다. E3 가격과 POP은 시행일 이전에 고정했고, E4 기간 양단은 각각 해당 날짜까지의 상태다. |
| 기존 결과 재현 | 170종·1,982개, 1,631·102개 미충당, q* 1,551개 및 중앙값 0.2292886818441415, 역전 52개. |
| E1과 E2 수학 | 1,551개 조건부 표본에서 `U = -D × (P10−P9)`. 1,930개 유효 E2에서 `L ≤ U`이며 `U−L = (1−p10−p9) × P9`. 음수 등급 수, 상위 등급 합계의 Total 초과, 가격 역전 행의 E2 포함 모두 0건. |
| E3 | 22개 공식 인상 스크리닝, 3개 서비스의 두 시점 자격 근거와 동일 가격·분포 확인. 새 수수료 아래 상태가 호전되는 행은 0건. |
| E4 | 감소 원기록 581개 보존, 합계 감소 184개. 90일 주요 표본의 157개 감소 포함 구간을 제외했다. 관측별 파일에는 필터 적용 전 확보한 signed delta 및 제외 사유를 함께 저장한다. 외부 18등급 수치의 합과 native total의 분해를 검증했다. |
| 재현 검증 | `verify.py`는 기본 라이브러리만 사용해 파생 CSV를 다시 계산·대조했다. E1/E2 수식, E3 전이, E4 창 조건, ECDF, 영문 표의 카드·월 수와 상태 비율을 확인했다. |

### 재현과 파일 안내

- `analyze.py --help`의 내부 아카이브, 원고 폴더, 동결 BreakEven CSV, Dossier 및 검증된 v1.0.0 ZIP 경로를 설정한다. `Input_SHA256.csv`에 이번 입력의 정확한 경로가 있다. 결과를 재생성할 때는 분석 파일들을 새 작업 디렉터리에 복사한 뒤 그곳에서 실행한다. Python 3.12.16, pandas 3.1.1, NumPy 2.5.4, matplotlib 3.11.2를 사용했다.
- `analyze.py` 실행 후 같은 환경에서 `exhibits.py`를 실행하면 영문 표·그림을 만든다. `verify.py`로 입력 해시와 출력의 숫자·분모·날짜를 대조한다. 실행 로그 및 최종 출력 해시는 `Analysis_Run.log`, `Independent_Validation.log`, `SHA256SUMS.txt`에 있다.
- 관측 단위 파일은 `E1_E2_Strict_Card_Month.csv`, `E1_E2_Sensitivity_Card_Month.csv`, `E3_Event_Card_Results.csv`, `E4_Recent_Card_Month.csv`, `E4_External_Common_Results.csv`다. 관측별 CSV는 제공처의 표시가격과 POP가 포함된 내부 분석 자료다. 영문 논문 삽입 후보는 `manuscript_candidates/`의 집계표와 도표다.
- `E_All_Summaries.csv`는 두 가중치, 월·연도·표본·창과 공급자 비교의 전체 결과를 포함한다. 세부 분모와 제외는 `E1_E2_Concentration.csv`, `E1_E2_Leave_One_Out.csv`, `E3_Fee_Events.csv`, `E4_Filter_Flow.csv`, `E4_External_Feasibility.csv`에 있다. 계량 회귀 없이 기술통계와 조건부 시나리오만 계산했다.
