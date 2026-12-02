import csv, json, hashlib
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict

BASE=Path(__file__).parent
if not (BASE/'01_cards').exists():BASE=BASE/'collection200'
EXPECTED={i/2 for i in range(2,19)}|{10}
def iso(s):
    from email.utils import parsedate_to_datetime
    return parsedate_to_datetime(s).astimezone(timezone.utc).isoformat().replace('+00:00','Z')
def write_csv(path,header,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)
def process(folder):
    old=folder/'validation.json'
    if old.exists():
        prior=json.loads(old.read_text())
        inputs=[folder/'card.json',*(folder/'raw').glob('*.json')]
        if (folder/'capture.json').exists():inputs.append(folder/'capture.json')
        if prior.get('processor_version')==3 and prior.get('verified_complete') and all(p.stat().st_mtime<=old.stat().st_mtime for p in inputs):return prior
    c=json.loads((folder/'card.json').read_text()); sid=c['Sample_ID']; spec=c['PSA_Spec_ID']
    prices={}; pops={}; hashes=[]; pages={}; pop_pages=[]; conflicts=[]
    for p in sorted((folder/'raw').glob('*.json')):
        raw=p.read_bytes(); obj=json.loads(raw)
        hashes.append({'file':p.name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
        if p.name.startswith('price_'):
            pages[obj['page']]=obj
            for r in obj['ebay_avg']:
                if r['psa_grade'] not in (0,9,10):continue
                key=(iso(r['date_sold']),r['psa_grade'])
                if key in prices and prices[key]!=r['sold_price']:conflicts.append(['price',*key])
                prices[key]=r['sold_price']
        else:
            pop_pages.append(obj['page'])
            for r in obj['pop_data']:
                assert r['grade'] in EXPECTED
                assert isinstance(r['pop'],int) and r['pop']>=0
                key=(iso(r['date']),r['grade'])
                if key in pops and pops[key]!=r['pop']:conflicts.append(['population',*key])
                pops[key]=r['pop']
    terminal=max(pages) if pages else -1
    complete_prices=bool(pages) and sorted(pages)==list(range(terminal+1)) and all(not pages[terminal].get(k) for k in ('ebay_avg','transactions','tcgplayer'))
    events=defaultdict(dict)
    for (d,g),v in pops.items():events[d][g]=v
    state={}; last={}; restored=[]; total=[]; counts=defaultdict(int)
    full_baseline=bool(events) and set(events[min(events)])==EXPECTED
    all_grades_present={g for _,g in pops}==EXPECTED
    complete_pop=pop_pages==[0] and all_grades_present and not conflicts
    for d,changes in sorted(events.items()):
        state.update(changes);last.update({g:d for g in changes})
        if complete_pop and set(state)==EXPECTED:
            total.append([sid,spec,d,'total_pop',sum(state.values()),'calculated_sum_of_all_18_PSA_grades','forward_fill_since_first_observation'])
        else:
            total.append([sid,spec,d,'total_pop','','unavailable_incomplete_grade_history',''])
        for g in (9,10):
            restored.append([sid,spec,d,f'psa_{g}_pop',state.get(g,''),'observed' if g in changes else 'forward_fill' if g in state else 'missing',last.get(g,'')])
    price_rows=[[sid,spec,d,'raw_price' if g==0 else f'psa_{int(g)}_price',v if v is not None else '','USD','PokeDATA_ebay_avg_market_value'] for (d,g),v in sorted(prices.items())]
    pop_rows=[[sid,spec,d,f'psa_{int(g)}_pop',v,'observed'] for (d,g),v in sorted(pops.items()) if g in (9,10)]
    grade_rows=[[sid,spec,d,g,v] for (d,g),v in sorted(pops.items())]
    write_csv(folder/'csv/price_history.csv',['Sample_ID','PSA_Spec_ID','date_utc','series','value','currency','source'],price_rows)
    write_csv(folder/'csv/pop_observed_9_10.csv',['Sample_ID','PSA_Spec_ID','date_utc','series','value','value_type'],pop_rows)
    write_csv(folder/'csv/pop_all_grades_for_total.csv',['Sample_ID','PSA_Spec_ID','date_utc','grade','pop'],grade_rows)
    write_csv(folder/'csv/pop_reconstructed_9_10.csv',['Sample_ID','PSA_Spec_ID','date_utc','series','value','value_type','last_observed_utc'],restored)
    write_csv(folder/'csv/total_pop_calculated.csv',['Sample_ID','PSA_Spec_ID','date_utc','series','value','value_type','method'],total)
    qa={'processor_version':3,'Sample_ID':sid,'PSA_Spec_ID':spec,'price_complete_pages':complete_prices,'price_pages':sorted(pages),'population_response_pages':pop_pages,'population_all_18_grades_at_baseline':full_baseline,'population_all_18_grades_present':all_grades_present,'total_reconstruction_available':complete_pop,'conflicts':conflicts,'raw_files':hashes,'series':{}}
    for name,rows in [('raw_price',[r for r in price_rows if r[3]=='raw_price']),('psa_9_price',[r for r in price_rows if r[3]=='psa_9_price']),('psa_10_price',[r for r in price_rows if r[3]=='psa_10_price']),('psa_9_pop',[r for r in pop_rows if r[3]=='psa_9_pop']),('psa_10_pop',[r for r in pop_rows if r[3]=='psa_10_pop']),('total_pop',total)]:
        qa['series'][name]={'records':len(rows),'nonmissing':sum(r[4] not in ('',None) for r in rows),'first_utc':min((r[2] for r in rows),default=None),'last_utc':max((r[2] for r in rows),default=None)}
    qa['latest_pop']={str(g):v for g,v in state.items() if g in (9,10)}
    capture=json.loads((folder/'capture.json').read_text()) if (folder/'capture.json').exists() else {}
    comparisons={str(g):state.get(g)==capture[f'page_population_{g}'] for g in (9,10) if f'page_population_{g}' in capture}
    qa['page_population_matches']=comparisons
    qa['verified_complete']=complete_prices and pop_pages==[0] and not conflicts and all(comparisons.values())
    qa['missing_source_series']=[k for k,v in qa['series'].items() if v['nonmissing']==0]
    qa['total_pop_missing_records']=sum(r[4]=='' for r in total)
    qa['total_first_calculable_utc']=next((r[2] for r in total if r[4]!=''),None)
    six_rows=[r[:5]+['source_market_value',''] for r in price_rows]+[r[:5]+[r[5],r[6]] for r in restored]+[r[:5]+['calculated_sum_all_grades' if r[4]!='' else 'missing_incomplete_grades',''] for r in total]
    six_rows.sort(key=lambda r:(r[2],r[3]))
    write_csv(folder/'csv/history_six_series_long.csv',['Sample_ID','PSA_Spec_ID','date_utc','series','value','value_type','last_observed_utc'],six_rows)
    (folder/'validation.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2)+'\n')
    return qa

if __name__=='__main__':
    qa=[]
    for folder in sorted((BASE/'01_cards').glob('*')):
        if (folder/'card.json').exists():
            q=process(folder);qa.append(q)
    (BASE/'02_combined').mkdir(exist_ok=True)
    for name in ['history_six_series_long','price_history','pop_observed_9_10','pop_all_grades_for_total','pop_reconstructed_9_10','total_pop_calculated']:
        rows=[];header=None
        for p in sorted((BASE/'01_cards').glob(f'*/csv/{name}.csv')):
            with p.open(encoding='utf-8-sig',newline='') as f:
                reader=csv.reader(f);h=next(reader)
                if header is None:header=h
                assert header==h
                rows.extend(reader)
        if header:write_csv(BASE/f'02_combined/{name}.csv',header,rows)
    (BASE/'collection_validation.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2)+'\n')
    write_csv(BASE/'collection_status.csv',['Sample_ID','PSA_Spec_ID','verified_complete','price_complete_pages','population_complete_baseline','price_raw_records','price_psa9_records','price_psa10_records','pop_psa9_observed_records','pop_psa10_observed_records','total_pop_records'],[[q['Sample_ID'],q['PSA_Spec_ID'],q['verified_complete'],q['price_complete_pages'],q['population_all_18_grades_at_baseline'],*[q['series'][k]['records'] for k in ['raw_price','psa_9_price','psa_10_price','psa_9_pop','psa_10_pop','total_pop']]] for q in qa])
    manifest=json.loads((BASE/'00_manifest/cards200.json').read_text())
    by_id={q['Sample_ID']:q for q in qa}
    resume=[{'order':i+1,'Sample_ID':c['Sample_ID'],'status':'verified_complete' if by_id.get(c['Sample_ID'],{}).get('verified_complete') else 'captured_requires_review' if c['Sample_ID'] in by_id else 'not_started'} for i,c in enumerate(manifest)]
    (BASE/'resume_status.json').write_text(json.dumps(resume,ensure_ascii=False,indent=2)+'\n')
    ledger=json.loads((BASE/'progress.json').read_text()) if (BASE/'progress.json').exists() else {}
    issues=[{'Sample_ID':q['Sample_ID'],'status':'open','issue':'; '.join(s for s,flag in [('incomplete_price_pages',q['price_complete_pages']),('incomplete_population_baseline',q['population_all_18_grades_at_baseline']),('page_population_mismatch',all(q['page_population_matches'].values())),('conflicting_source_values',not q['conflicts'])] if not flag)} for q in qa if not q['verified_complete']]
    issues.extend({'Sample_ID':i.get('Sample_ID',i.get('scope','')),'status':i['status'],'issue':i['issue'],'resolution':i['resolution']} for i in ledger.get('operational_issues',[]))
    issues.extend({'Sample_ID':q['Sample_ID'],'status':'source_data_unavailable','issue':'No nonmissing source observations for: '+', '.join(q['missing_source_series']),'resolution':'Preserved missing; no values invented.'} for q in qa if q['missing_source_series'])
    issues.extend({'Sample_ID':q['Sample_ID'],'status':'documented_source_timing','issue':str(q['total_pop_missing_records'])+' event timestamp(s) precede observation of all 18 grades','resolution':'Total missing until '+str(q['total_first_calculable_utc'])} for q in qa if q['total_pop_missing_records'])
    (BASE/'issues.json').write_text(json.dumps(issues,ensure_ascii=False,indent=2)+'\n')
    remaining=[r for r in resume if r['status']!='verified_complete']
    (BASE/'HANDOFF.md').write_text('# 수집 인수인계\n\n검증 완료: '+str(sum(r['status']=='verified_complete' for r in resume))+'/200장.\n\n다음 미완료: '+(remaining[0]['Sample_ID'] if remaining else '없음')+'.\n\n재개 전에 resume_status.json과 카드별 validation.json·원본 해시를 확인한다. 세부 절차는 README_재개.md, 문제 이력은 issues.json, 원본 저장 기록은 progress.json에 있다.\n\n부분 원본은 완성으로 취급하지 않는다. 가격·POP이 사이트에서 제공되지 않는 경우에는 결측을 유지하고 이유를 남긴다.\n')
    print(json.dumps([{'id':q['Sample_ID'],'price_complete':q['price_complete_pages'],'total_available':q['total_reconstruction_available'],'counts':{k:v['records'] for k,v in q['series'].items()},'latest_pop':q['latest_pop']} for q in qa],ensure_ascii=False))
