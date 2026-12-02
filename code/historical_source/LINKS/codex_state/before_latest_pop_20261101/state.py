import csv, json, os, sys, hashlib, shutil
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT=Path('@DESKTOP@/PokeDATA_Link_Verification')
STATE=ROOT/'codex_state'
SOURCE=Path('@DESKTOP@/psa_population_daily.csv')
WORK=Path(__file__).parent

def now(): return datetime.now(ZoneInfo('Asia/Seoul')).isoformat(timespec='seconds')
def atomic(path, text):
    temp=path.with_name(path.name+'.tmp')
    with open(temp,'w',encoding='utf-8-sig' if path.suffix=='.csv' else 'utf-8',newline='') as f:
        f.write(text); f.flush(); os.fsync(f.fileno())
    os.replace(temp,path)
def writecsv(name,rows,fields):
    import io
    s=io.StringIO(newline=''); w=csv.DictWriter(s,fields,extrasaction='ignore'); w.writeheader();w.writerows(rows)
    atomic(STATE/name,s.getvalue())
def readcsv(name): return list(csv.DictReader(open(STATE/name,encoding='utf-8-sig')))
def init():
    STATE.mkdir(parents=True,exist_ok=True); (ROOT/'manual_review').mkdir(exist_ok=True)
    if (STATE/'source_cards.csv').exists(): return
    data=list(csv.DictReader(open(SOURCE,encoding='utf-8-sig')))
    keys=['request_row','language','card_name','card_number','set_name','psa_spec_id']
    groups={}
    for r in data: groups.setdefault(tuple(r[k] for k in keys),[]).append(r)
    sample_specs=Counter(k[0] for k in groups)
    cards=[]
    for key,rs in groups.items():
        c=dict(zip(keys,key)); c.update(work_id=f"R{int(c['request_row']):03d}-PSA{c['psa_spec_id']}",source_order=len(cards)+1,source_edition='UNKNOWN',source_print_variant='UNKNOWN',source_holo='UNKNOWN',source_observations=len(rs),source_first_date=min(r['date'] for r in rs),source_last_date=max(r['date'] for r in rs),specs_in_sample=sample_specs[key[0]],design_edition='1st Edition' if key[1]=='English' and key[4] in ['Base Set','Jungle','Fossil'] else 'UNSPECIFIED',design_holo_rule='Regular Holo when Holo; never substitute Reverse Holo')
        cards.append(c)
    writecsv('source_cards.csv',cards,list(cards[0]))
    meta={'source_path':str(SOURCE),'sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'observations':len(data),'samples':len(sample_specs),'specifications':len(cards),'created_at':now()}
    atomic(STATE/'source_manifest.json',json.dumps(meta,ensure_ascii=False,indent=2))
    shutil.copy2('@RESEARCH_HOME@/.codex/attachments/0245fa7d-8eae-48ce-abd0-5f971362c307/붙여넣은 텍스트.txt',STATE/'workflow_instructions.md')
    shutil.copy2(__file__,STATE/'state.py')
    refresh()

def refresh():
    cards=readcsv('source_cards.csv'); events=[]
    journal=STATE/'verification_events.jsonl'
    if journal.exists():
        for line in journal.read_text().splitlines():
            try: events.append(json.loads(line))
            except json.JSONDecodeError: raise RuntimeError('Incomplete journal line: inspect before continuing')
    latest={e['work_id']:e for e in events}
    fields=['work_id','request_row','psa_spec_id','status','pokedata_name','pokedata_set','pokedata_number','pokedata_language','pokedata_edition','pokedata_variant','pokedata_card_id','verified_url','candidate_urls','evidence','uncertainty','search_query','image_check','checked_at']
    links=[];progress=[]
    for c in cards:
        e=latest.get(c['work_id'],{})
        row={**{k:'' for k in fields},'work_id':c['work_id'],'request_row':c['request_row'],'psa_spec_id':c['psa_spec_id'],'status':'PENDING',**e}
        links.append(row)
        progress.append({'work_id':c['work_id'],'request_row':c['request_row'],'psa_spec_id':c['psa_spec_id'],'status':row['status'],'last_checked_at':row['checked_at'],'last_result':row['evidence'] or 'Not searched','error':'','retry_required':'YES' if row['status']=='PENDING' else 'NO','process_next_run':'YES' if row['status']=='PENDING' else 'NO'})
    writecsv('verified_links.csv',links,fields)
    writecsv('progress.csv',progress,list(progress[0]))
    review=[r for r in links if r['status'] in ['REVIEW','NOT_FOUND']]
    writecsv('review_required.csv',review,fields)
    counts=Counter(r['status'] for r in links)
    pending=next((r['work_id'] for r in links if r['status']=='PENDING'),'NONE')
    readme=f'''# PokeDATA 카드 URL 검증 및 재개 기록

갱신 시각: {now()}

연구 표본 262개, PSA 규격 263개. 상태는 규격 기준: {dict(counts)}.
다음 미처리 작업: {pending}

## 원본과 식별 기준
원본: {SOURCE}. 44,106개 관측행. 날짜 범위 2026-04-06 ~ 2026-10-17.
request_row는 연구 표본 ID, psa_spec_id는 PSA 규격 ID다. 원본 첫 출현 순서를 보존했다.
34번 Pikachu 58/102 Base Set에 544077, 745575 두 규격이 있으며 원본만으로 Red/Yellow Cheeks를 단정하지 않는다.
원본에 Edition, 인쇄 변형, Holo 열은 없으므로 UNKNOWN을 기록했다.
source_manifest.json에 원본 SHA256과 개수가 있다. 원본 시계열은 수정하지 않는다.

## 반드시 적용할 규칙
영어 Base Set/Jungle/Fossil 초기 빈티지의 연구 설계는 1st Edition이다. 이 조건을 원본 정보와 구별한다.
일반 Holo를 Reverse Holo로 대체하지 않는다. 일본 Edition을 일괄 지정하지 않는다.
실제 로그인된 브라우저에서 카드 검색 후 상세 페이지를 열고 이름, 세트, 번호, 언어, 필요한 판본/이미지를 확인한 경우만 VERIFIED.
판본 또는 PSA 규격 대응이 모호하면 REVIEW. 충분히 검색한 뒤 정확한 후보가 없으면 NOT_FOUND. 미검색은 PENDING.
카드 번호 분모가 사이트에 없으면 원본 번호와 사이트 세트/분자를 별도로 기록한다.
인증정보/쿠키/API 키는 저장하거나 추출하지 않는다. POP/가격 데이터 수집은 제외한다.

## 파일 구조
codex_state/source_cards.csv: 원본 카드별 규격과 별도의 연구 설계 조건
codex_state/verified_links.csv: 전체 규격의 최신 상태와 검증/후보 URL
codex_state/review_required.csv: REVIEW/NOT_FOUND 대상과 사유
codex_state/progress.csv: 재개 순서, 마지막 작업, 재시도 여부
codex_state/verification_events.jsonl: 카드별 즉시 fsync하는 추가 기록, 최신 CSV 복구의 기준
codex_state/state.py: 초기화, 기록, 정합성 확인 및 CSV 재생성
codex_state/workflow_instructions.md: 사용자가 적용을 요청한 작업 지시 원문
manual_review/PokeDATA_262_Link_Review.docx: 최신 CSV로 재생성하는 사용자 검토 문서

## 같은 채팅에서 작업 재개
1. 이 README와 네 CSV를 읽고 전체 263개 규격/262개 표본 및 상태 정합성을 확인한다.
2. journal의 완료 이벤트가 CSV와 다르면 state.py refresh로 CSV를 원자적으로 복구한다. 중간 이벤트가 불완전하면 조사하고 VERIFIED로 간주하지 않는다.
3. 기존 VERIFIED/REVIEW/NOT_FOUND 기록을 보존하고 첫 PENDING부터 실제 검색과 상세 페이지 검증을 계속한다.
4. 카드 하나 처리할 때마다 state.py record에 JSON을 전달한다. journal을 fsync한 후 CSV를 임시 파일에서 원자적으로 교체한다.
5. REVIEW/NOT_FOUND를 자동 무한 반복하지 않는다. 로그인 만료 시 사용자가 다시 로그인해야 한다.
6. 중단/완료 시 make_review.py로 Word 문서를 갱신한다. 원본과 이전 이벤트를 삭제하지 않는다.

실행 예시: python3 state.py refresh / python3 state.py audit / python3 state.py record '<JSON>'
작업 재개는 상태 보고로 끝내지 않고 실제 남은 검증을 수행한다. 자동 백그라운드 재개는 설정하지 않는다.
'''
    atomic(STATE/'README.md',readme)
    return counts

def record(e):
    cards=readcsv('source_cards.csv'); valid={c['work_id']:c for c in cards}
    assert e['work_id'] in valid
    assert e['status'] in ['VERIFIED','REVIEW','NOT_FOUND']
    if e['status']=='VERIFIED':
        assert e.get('verified_url','').startswith('https://www.pokedata.io/card/')
        assert e.get('evidence') and e.get('pokedata_name') and e.get('pokedata_number')
    e['checked_at']=now()
    with open(STATE/'verification_events.jsonl','a',encoding='utf-8') as f:
        f.write(json.dumps(e,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
    refresh()

def audit():
    cards=readcsv('source_cards.csv'); links=readcsv('verified_links.csv'); prog=readcsv('progress.csv')
    assert len(cards)==len(links)==len(prog)==263
    assert len({c['request_row'] for c in cards})==262
    assert len({c['work_id'] for c in cards})==263
    assert [c['work_id'] for c in cards]==[r['work_id'] for r in links]==[r['work_id'] for r in prog]
    assert [r['status'] for r in links]==[r['status'] for r in prog]
    for r in links:
        if r['status']=='VERIFIED': assert r['verified_url'] and r['evidence'] and r['checked_at']
    print(json.dumps({'counts':dict(Counter(r['status'] for r in links)),'next':next((c for c,r in zip(cards,links) if r['status']=='PENDING'),None)},ensure_ascii=False))

if __name__=='__main__':
    cmd=sys.argv[1] if len(sys.argv)>1 else 'audit'
    if cmd=='init': init();audit()
    elif cmd=='record': record(json.loads(sys.argv[2]));audit()
    elif cmd=='refresh': refresh();audit()
    else: audit()
