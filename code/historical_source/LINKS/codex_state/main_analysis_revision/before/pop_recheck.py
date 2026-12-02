import csv,json,os,sys,shutil
from pathlib import Path
from collections import Counter
from state import STATE,ROOT,readcsv,writecsv,atomic,now,record

RUN='latest_pop_20261101'
def init():
    manifest=STATE/'pop_recheck_manifest.json'
    if manifest.exists():return
    baseline=STATE/'before_latest_pop_20261101';baseline.mkdir(exist_ok=True)
    for p in STATE.iterdir():
        if p.is_file():shutil.copy2(p,baseline/p.name)
    targets=readcsv('review_required.csv');assert len(targets)==35
    ids={r['psa_spec_id'] for r in targets};latest={}
    keys=['request_row','language','card_name','card_number','set_name','psa_spec_id','date','psa_9','psa_10','recorded_at_utc']
    for r in csv.DictReader(open('@DESKTOP@/psa_population_daily.csv',encoding='utf-8-sig')):
        if r['psa_spec_id'] not in ids:continue
        k=r['psa_spec_id'];row={x:r[x] for x in keys}
        if k not in latest or (r['date'],r['recorded_at_utc'])>(latest[k]['date'],latest[k]['recorded_at_utc']):latest[k]=row
    assert set(latest)==ids
    rows=[dict(work_id=t['work_id'],**latest[t['psa_spec_id']]) for t in targets]
    writecsv('daniel_latest_pop.csv',rows,list(rows[0]))
    atomic(manifest,json.dumps({'run_id':RUN,'created_at':now(),'scope':[t['work_id'] for t in targets],'original_verified_ids':[r['work_id'] for r in readcsv('verified_links.csv') if r['status']=='VERIFIED'],'method':'Streaming latest row per target PSA ID only. No time-series analysis or historical POP JSON collection.','difference_definition':'PokeDATA minus Daniel, separately for PSA 9 and PSA 10.','pokedata_asof_policy':'Record explicit POP effective date only. Observation timestamp is not an effective date. If page does not disclose effective date, UNKNOWN.'},ensure_ascii=False,indent=2))
    refresh()

def refresh():
    m=json.loads((STATE/'pop_recheck_manifest.json').read_text());events=[]
    j=STATE/'pop_recheck_events.jsonl'
    if j.exists():events=[json.loads(l) for l in j.read_text().splitlines()]
    done={e['work_id']:e for e in events if e['event']=='decision'}
    obs={}
    for e in events:
        if e['event']=='candidate':obs[e['url']]=e
    src={r['work_id']:r for r in readcsv('source_cards.csv')}
    latest={r['work_id']:r for r in readcsv('daniel_latest_pop.csv')}
    progress=[];comp=[]
    for wid in m['scope']:
        d=done.get(wid,{});s=src[wid]
        complete=bool(d) and d.get('complete',True)
        progress.append(dict(work_id=wid,psa_spec_id=s['psa_spec_id'],recheck_status='COMPLETE' if complete else 'RETRY' if d else 'PENDING',result=d.get('status',''),last_checked_at=d.get('checked_at',''),next_run='NO' if complete else 'YES',reason=d.get('reason','')))
        # Each target retains its own comparison for every observed candidate.
        base=next(r for r in readcsv('before_latest_pop_20261101/verified_links.csv') if r['work_id']==wid)
        urls=d.get('candidate_urls',base['candidate_urls']).split(' | ') if d.get('candidate_urls',base['candidate_urls']) else []
        for url in urls:
            if url not in obs:continue
            o=obs[url];l=latest[wid]
            row={**{k:s[k] for k in ['work_id','request_row','psa_spec_id','card_name','set_name','card_number','language']},'candidate_url':url,'pokedata_label':o['label'],'edition_variant_observation':o['edition_variant'],'image_check':o['image_check'],'daniel_asof':l['date'],'daniel_recorded_at_utc':l['recorded_at_utc'],'daniel_psa_9':l['psa_9'],'daniel_psa_10':l['psa_10'],'pokedata_asof':o.get('asof','UNKNOWN'),'pokedata_observed_at':o['checked_at'],'pokedata_psa_9':o.get('psa_9',''),'pokedata_psa_10':o.get('psa_10',''),'delta_psa_9':'','delta_psa_10':'','date_gap_days':'UNKNOWN','pop_date_note':o.get('date_note','POP effective date not disclosed next to latest table; observed time is separate.'),'conclusion':d.get('reason','Decision pending')}
            for g in ['9','10']:
                if str(o.get('psa_'+g,'')).isdigit() and l['psa_'+g].isdigit():row['delta_psa_'+g]=int(o['psa_'+g])-int(l['psa_'+g])
            comp.append(row)
        if not urls and d:
            l=latest[wid]
            comp.append({**{k:s[k] for k in ['work_id','request_row','psa_spec_id','card_name','set_name','card_number','language']},'candidate_url':'','daniel_asof':l['date'],'daniel_recorded_at_utc':l['recorded_at_utc'],'daniel_psa_9':l['psa_9'],'daniel_psa_10':l['psa_10'],'pokedata_asof':'UNAVAILABLE','date_gap_days':'UNAVAILABLE','conclusion':d['reason']})
    writecsv('pop_recheck_progress.csv',progress,list(progress[0]))
    fields=['work_id','request_row','psa_spec_id','card_name','set_name','card_number','language','candidate_url','pokedata_label','edition_variant_observation','image_check','daniel_asof','daniel_recorded_at_utc','daniel_psa_9','daniel_psa_10','pokedata_asof','pokedata_observed_at','pokedata_psa_9','pokedata_psa_10','delta_psa_9','delta_psa_10','date_gap_days','pop_date_note','conclusion']
    writecsv('latest_pop_comparison.csv',comp,fields)
    # Extend the existing progress view without altering original status records.
    p=readcsv('progress.csv');by={r['work_id']:r for r in progress}
    for r in p:
        if r['work_id'] in by:r.update(pop_recheck_status=by[r['work_id']]['recheck_status'],pop_recheck_next_run=by[r['work_id']]['next_run'])
    writecsv('progress.csv',p,list(dict.fromkeys(k for r in p for k in r)))
    readme=(STATE/'README.md').read_text().split('\n## 最新 POP 추가 검증')[0]
    readme=readme.replace('POP/가격 데이터 수집은 제외한다.','역사 POP JSON과 가격 데이터 수집은 제외한다. 2026-11-01 추가 요청에 한해 대상 35개의 최신 PSA 9/10 비교를 허용한다.')
    pending=[r['work_id'] for r in progress if r['recheck_status']!='COMPLETE']
    readme+='\n## 最新 POP 추가 검증\n2026-11-01 사용자 요청: 기존 REVIEW 32개와 NOT_FOUND 3개만 재검증. 기존 VERIFIED 228개 재검색 금지.\n최신값 추출은 daniel_latest_pop.csv에 저장했으며 원본 전체 시계열 분석은 수행하지 않았다.\n'
    readme+=f'추가 검증 완료 {35-len(pending)}/35. 다음 대상: {pending[0] if pending else "NONE"}.\n'
    readme+='재개 시 pop_recheck_manifest.json, pop_recheck_progress.csv, latest_pop_comparison.csv, pop_recheck_events.jsonl을 읽고 첫 PENDING 또는 RETRY부터 계속한다. 기존 카드 상태 REVIEW와 이번 재검증 단계 PENDING/RETRY를 혼동하지 않는다. RETRY는 카드와 URL은 확인했으나 POP 패널 로딩 실패로 최신값 미관찰인 항목이다. 후보 관찰은 URL별 재사용한다.\nPOP만으로 판본을 확정하지 않는다. PokeDATA 유효 기준일이 없으면 UNKNOWN으로 표시하고 관찰 시각과 구분한다. 공급업체 갱신 시차를 확정적으로 추정하지 않는다. 역사 POP JSON은 수집하지 않는다.\n'
    readme+='추가 검증 Word 재생성은 make_pop_review.py를 실행한다(make_review.py의 전체 표 재생성 후 최신 POP 부록을 붙인다). 수치 미제공은 0이 아니며, 로딩 실패는 표 로딩 완료 후 Population 행 미제공과 구분한다.\nlatest_pop_comparison.csv에는 각 PSA 규격과 후보의 최신값, Δ(등급별 PokeDATA-Daniel), 두 업체 기준일, 관찰 시각 및 한계가 있다. 원본 전체 시계열 재분석 없이 daniel_latest_pop.csv를 재사용한다.\n'
    atomic(STATE/'README.md',readme)
    print(json.dumps({'completed':35-len(pending),'pending':len(pending),'next':pending[:1],'candidate_pages':len(obs)},ensure_ascii=False))

def append(e):
    e['checked_at']=now()
    with open(STATE/'pop_recheck_events.jsonl','a',encoding='utf-8') as f:f.write(json.dumps(e,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
    refresh()

def decision(wid,status,reason,urls=None,complete=True):
    m=json.loads((STATE/'pop_recheck_manifest.json').read_text());assert wid in m['scope']
    r=next(r for r in readcsv('verified_links.csv') if r['work_id']==wid)
    r['status']=status;r['uncertainty']=reason if status!='VERIFIED' else '';r['evidence']+=' | Latest POP recheck: '+reason
    if urls is not None:r['candidate_urls']=urls
    record(r)
    append(dict(event='decision',work_id=wid,status=status,reason=reason,candidate_urls=r['candidate_urls'],complete=complete))

def save_batch(items):
    for x in items:
        b=next(r for r in readcsv('before_latest_pop_20261101/verified_links.csv') if r['request_row']==str(x['row']))
        url=b['candidate_urls'].split(' | ')[x.get('url_index',0)]
        p9=x.get('psa_9','');p10=x.get('psa_10','')
        append(dict(event='candidate',url=url,label=url.split('/card/')[1].replace('+',' '),edition_variant=x.get('edition_variant',b['pokedata_edition']+'; '+b['pokedata_variant']),image_check=x.get('image_check','Front image rechecked against source name, set, number, Japanese language and displayed printing.'),psa_9=p9,psa_10=p10,date_note=x.get('date_note','POP effective date not disclosed; observed time is separate.' if str(p9).isdigit() else 'Loaded PSA table has no Population row; POP values unavailable, not zero. Effective date unavailable.')))
        if x.get('finish',True):
            reason=x.get('reason') or ('카드명·세트·번호·일본어 및 후보 이미지를 재확인했습니다. 원본 Edition UNKNOWN으로 PSA 규격의 판본 대응은 미확정입니다. '+('최신 PSA 9/10 값을 비교표에 기록했으나 PokeDATA 기준일이 없어 갱신 시차를 확정할 수 없습니다. POP 유사성만으로 판본을 배정하지 않았습니다.' if str(p9).isdigit() else '후보의 로딩 완료된 PSA 표에 Population 행이 없어 최신 PSA 9/10 비교가 불가합니다. 가격값을 POP으로 사용하지 않았습니다.'))
            decision(b['work_id'],'REVIEW',reason,complete=x.get('complete',True))

if __name__=='__main__':
    if sys.argv[1]=='init':init()
    elif sys.argv[1]=='observe':append(dict(event='candidate',**json.loads(sys.argv[2])))
    elif sys.argv[1]=='decide':decision(*sys.argv[2:])
    elif sys.argv[1]=='batch':save_batch(json.loads(sys.argv[2]))
    else:refresh()
