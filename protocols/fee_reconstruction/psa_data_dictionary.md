# 데이터 필드와 상태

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
