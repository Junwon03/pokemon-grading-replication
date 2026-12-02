from pathlib import Path
import json,re,csv,datetime,contextlib,io,hashlib,shutil,collections
from capture import OUT
with contextlib.redirect_stdout(io.StringIO()):
 from parse_observations import extract,getdate

E=OUT/'evidence'; R=OUT/'reproducibility'
START='2022-01-01'; END='2026-10-31'
sources={d.name:json.loads((d/'capture.json').read_text()) for d in E.iterdir() if (d/'capture.json').exists()}
def text(s):
 p=E/s/'page_text.txt';return p.read_text() if p.exists() else ''
def url(s):return sources[s]['requested_url']
def write(name,rows,fields=None):
 fields=fields or list(dict.fromkeys(k for r in rows for k in r))
 with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)

rows=[];changes=[];policies=[];gaps=[];exclusions=[]
def row(service,sid,**kw):
 d=dict(record_id='',service=service,service_original=service,record_type='official_effective_event',offer_type='standard',fee_usd=None,fee_basis='per_card',currency='USD',max_value_usd=None,value_floor_usd=None,value_term='not_stated',membership='not_stated',min_cards=None,minimum_condition='not_stated',eligibility='not_stated',exclusions='',announcement_date='',effective_start_date='',effective_end_date='',start_status='unknown',end_status='unknown',observed_date='',availability='not_stated',fee_semantics='published_fee',estimated_turnaround='',source_id=sid,source_url=url(sid),supporting_source_ids='',verification_status='official_confirmed',notes='')
 d.update(kw);rows.append(d);return d
def change(service,sid,date,kind,new=None,old=None,announcement='',notes='',**kw):
 c=dict(change_id='',event_date=date,event_date_status='official_exact' if date else 'unknown',announcement_date=announcement,service=service,change_type=kind,old_fee_usd=old,new_fee_usd=new,old_observation_date='',new_observation_date='',window_after_date='',window_on_or_before_date='',source_id=sid,source_url=url(sid),supporting_source_ids='',verification_status='official_confirmed',notes=notes)
 c.update(kw);changes.append(c);return c
def ev(service,sid,date,fee=None,old=None,kind='fee_change',announcement='',**kw):
 availability=kw.pop('availability','open_new_submissions')
 d=row(service,sid,fee_usd=fee,effective_start_date=date,start_status='official_exact',announcement_date=announcement or date,availability=availability,**kw)
 change(service,sid,date,kind,new=fee,old=old,announcement=announcement or date,notes=d['notes'],supporting_source_ids=d['supporting_source_ids']);return d

# Archived observations remain point observations: no interpolation, effective dates or continuity inferred.
obs=[]
for sid in sorted(sources):
 if sid[0] not in ['A','C'] or not text(sid):continue
 for o in extract(text(sid),sources[sid]):
  obs.append(o)
  note='보존 시점의 게시 요금만 확인. 실제 시행·종료일 및 일별 연속성은 미확인.'
  if o['service']=='Economy' and o['observed_date']<'2022-05-10':note+=' 당시 가격표 게재와 일반 접수 가능 여부를 구분해야 함; 5/10 공지는 전체 CC 회원 접수 재개.'
  d=row(o['service'],sid,service_original=o['service_original'],record_type='archived_price_observation',fee_usd=o['fee_usd'],fee_basis=o['fee_basis'],max_value_usd=o['max_value_usd'],value_floor_usd=o['value_floor_usd'],value_term=o['value_term'],membership=o['membership'],min_cards=o['min_cards'],minimum_condition='explicit_numeric_minimum' if o['min_cards'] is not None else 'not_stated_in_snapshot',eligibility=o['eligibility'],observed_date=o['observed_date'],availability='listed_acceptance_not_independently_confirmed',estimated_turnaround=o['estimated_turnaround'],verification_status='official_archive_point_only',notes=note)
  if o['fee_basis']=='starting_at':d['notes']+=' Premium 10은 고정 정액이 아닌 시작 요금. 같은 보존본의 가액별 가산 규정 참조.'

# Contemporaneous official communications. Unknown source fields are deliberately left unknown.
ev('Regular','S018','2021-12-29',100,kind='preperiod_reopening',max_value_usd=1499,value_term='Declared Value',notes='연구 시작 직전 기준선. 실제 시행일은 2021-12-29이며 2022-01-01을 변경일로 생성하지 않음.').update(record_type='preperiod_baseline')
ev('Economy','S018','2022-05-10',50,kind='reopening',membership='Collectors Club',supporting_source_ids='A004',notes='전체 Collectors Club 회원 접수 재개. 이 공지에는 가치 상한·최소수량 없음; A004의 별도 시점 상한은 $999.')
ev('Value','S018','2022-06-09',30,kind='reopening',max_value_usd=499,value_term='Declared Value',membership='Collectors Club',min_cards=20,minimum_condition='explicit_numeric_minimum',eligibility='1996-2022 cards',effective_end_date='2022-06-15',end_status='condition_changed_next_day',estimated_turnaround='120 calendar days')
ev('Value','S018','2022-06-16',kind='minimum_and_eligibility_change',max_value_usd=499,value_term='Declared Value',membership='Collectors Club',min_cards=0,minimum_condition='explicit_no_minimum',eligibility='1996-present cards',estimated_turnaround='120 calendar days or less',notes='이 날짜 공지는 금액을 재명시하지 않아 fee_usd 공란. 6/9 $30 및 이후 보존본의 $30은 별도 기록에 보존.')
ev('Bulk','S018','2022-09-08',22,kind='reopening',max_value_usd=199,value_term='Declared Value',membership='Collectors Club',min_cards=25,minimum_condition='explicit_numeric_minimum',eligibility='Separate 1995-and-older / 1996-present',estimated_turnaround='120-150 calendar days',effective_end_date='2022-10-06',end_status='superseded_by_official_fee_change')
ev('Bulk','S018','2022-10-07',18,22,max_value_usd=199,value_term='Declared Value',membership='Collectors Club',min_cards=25,minimum_condition='explicit_numeric_minimum',eligibility='Separate 1979-and-older / 1980-present',exclusions='Crossover; Review',estimated_turnaround='120 calendar days')
ev('TCG Bulk Special','S018','2022-10-07',15,kind='promotion_launch',offer_type='limited_time_promotion',max_value_usd=199,value_term='Declared Value',membership='Collectors Club',min_cards=10,minimum_condition='explicit_numeric_minimum',eligibility='All TCGs',estimated_turnaround='120 calendar days',notes='공식 공지는 limited time만 명시. 종료일 불명; 뒤의 Holiday/TCG 프로모션과 동일 기간으로 합치지 않음.')
row('July National Special','S014',record_type='official_promotion_notice',offer_type='limited_time_promotion',fee_usd=18,max_value_usd=199,value_term='Declared Value',membership='Collectors Club',min_cards=20,minimum_condition='explicit_numeric_minimum',eligibility='Standard-size cards; direct online submission eligible',announcement_date='2022-07-07',effective_end_date='2022-07-31',end_status='official_scheduled_deadline',observed_date='2022-07-08',availability='available_by_notice',estimated_turnaround='150 calendar days',notes='본문 보도자료일 7/7, 웹 게시일 7/8. all month long 문구만으로 7/1을 정확 시행일로 만들지 않음. 쇼 현장 감정 $250/$400는 본 자료에서 제외.')
for service,fee,cap,minn,member,old in [('Value Bulk',19,499,20,'Collectors Club',None),('Value',25,499,0,'not_required',30),('Value Plus',40,499,0,'not_required',None),('Regular',75,1499,0,'not_required',100)]:
 ev(service,'S018','2023-01-04',fee,old,kind='fee_change' if old else 'fee_schedule_revision',max_value_usd=cap,value_term='Declared Value',membership=member,min_cards=minn,minimum_condition='explicit_no_minimum' if minn==0 else 'explicit_numeric_minimum',notes='1/4 공식 공지의 now in effect 기준. 1/1 시행으로 소급하지 않음. Bulk에서 Value Bulk로 명칭·자격·가액 상한이 함께 변경.')

# Jan 2025: dated official chart and same-day archived complete table.
jan=[('TCG Bulk',16.99,14.99,200),('Value Bulk',19.99,18.99,500),('Value',24.99,None,500),('Value Plus',39.99,None,500),('Regular',74.99,None,1500),('Express',149,129,2500),('Super Express',299,249,5000),('Walk-Through',599,499,10000)]
for s,fee,old,cap in jan:
 ev(s,'S007','2025-01-17',fee,old,kind='fee_change' if old else 'fee_unchanged_confirmation',announcement='2025-01-16',max_value_usd=cap,value_term='Max Insured Value',membership='Collectors Club' if 'Bulk' in s else 'not_stated',supporting_source_ids='S015;A033',notes='공식 이미지 표 S015 수동 검증. 멤버십·최소수량은 금액 표에 없는 항목을 이전 시점에서 임의 이월하지 않음.')
for n,fee,old,cap in [(1,999,799,25000),(2,1999,1499,50000),(3,2999,2499,100000),(5,4999,3999,250000),(10,9999,7999,None)]:
 ev(f'Premium {n}','S007','2025-01-17',fee,old,announcement='2025-01-16',max_value_usd=cap,value_floor_usd=250001 if n==10 else None,fee_basis='starting_at' if n==10 else 'per_card',value_term='Max Insured Value',supporting_source_ids='S015;A032;A033',notes='공식 공지에서 Express 이상 가격 변경 및 1/17 시행 확인; 개별 Premium 금액은 1/17 전체 요금표 보존본 A033에서 확인.')
ev('TCG Bulk','F001','2025-04-08',18.99,16.99,announcement='',supporting_source_ids='A036;A037',notes='당시 공식 공지 보존본은 TAT 변경 4/7과 TCG 가격 시행 4/8을 구분. 4/7 보존본으로 이미 공지되었음을 확인하되 최초 발표일은 미확인.').update(announcement_date='')
changes[-1]['announcement_date']=''
for s,old,new in [('Value Bulk',19.99,21.99),('Value',24.99,27.99),('Value Plus',39.99,44.99)]:
 ev(s,'E001','2025-09-25',new,old,supporting_source_ids='A041;A042',notes='당시 공식 공지에서 9/25 이후 생성 주문 시행 명시. 발표 최초 날짜는 명시되지 않아 공란.').update(announcement_date='');changes[-1]['announcement_date']=''
for s,old,new in [('Value Bulk',21.99,24.99),('Value',27.99,32.99),('Value Plus',44.99,49.99),('Value Max',59.99,64.99),('Regular',74.99,79.99)]:
 ev(s,'S004','2026-02-10',new,old,membership='Collectors Club' if s=='Value Bulk' else 'not_stated',supporting_source_ids='A043;A044',notes='신규 주문에만 적용. 가액 상한·최소수량은 본 공지에 없으므로 별도 보존본의 시점 관측값과 구분.')
ev('TCG Bulk','S004','2026-02-10',kind='merged_into_value_bulk',availability='merged_closed_separate_tier',notes='TCG Bulk와 Value Bulk 통합. 별도 TCG Bulk 신규 접수 가격으로 $24.99를 생성하지 않음.')
ev('Super Express','S010','2026-05-14',349,299,notes='미국 영문 공지의 USD만 수집. 캐나다 CAD 요금과 구분.',supporting_source_ids='A047;A048')
ev('Value Bulk','S010','2026-05-18',kind='minimum_change',announcement='2026-05-14',membership='Collectors Club',min_cards=50,minimum_condition='explicit_numeric_minimum',notes='수량 조건 시행은 공지일 5/14와 다른 5/18. 이 공지에 금액은 재명시되지 않아 공란.')
for s in ['Value Bulk','Value','Value Plus','Value Max']:
 ev(s,'S008','2026-06-02',kind='pause_new_submissions',announcement='2026-05-28',availability='paused_new_submissions',fee_semantics='no_new_submission_fee_available',notes='기존 접수분은 계속 처리. 과거 게시 요금을 접수 가능한 현재 요금으로 사용하지 않음.')
ev('Priority','S009','2026-09-09',79.99,kind='rename_regular_to_priority',max_value_usd=1500,value_term='Max Insured Value',notes='Regular에서 Priority로 명칭 변경; 동일 $79.99이므로 금액 인상 횟수에서 제외.')
ev('Premier','S009','2026-09-09',599,kind='rename_walkthrough_to_premier',max_value_usd=10000,value_term='Max Insured Value',notes='Walk-Through에서 Premier로 명칭 변경; 동일 $599이므로 금액 인상 횟수에서 제외.')
ev('Express','S009','2026-09-09',199,149,max_value_usd=2500,value_term='Max Insured Value',notes='Starting today 문구로 9/9 시행 확인. 새 Standard의 9/14 시행과 구분.')
ev('Standard','S009','2026-09-14',59.99,kind='new_service',announcement='2026-09-09',max_value_usd=1000,value_term='Max Insured Value',estimated_turnaround='90-100 business days',notes='기존 Value 계열 재개가 아님. 기존 Value/Bulk 주문 뒤 처리.')
for s in ['Standard','Priority']:
 ev(s,'S005','2026-10-28',kind='turnaround_change',estimated_turnaround='70-80 business days' if s=='Standard' else '50-60 business days',notes='8 AM Pacific 시행. 가격 변경이 아닌 TAT 개선; 금액 재생성 없이 공란.')
ev('Value','S005','2026-10-29',39.99,32.99,kind='fee_change_on_reopening',announcement='2026-10-28',max_value_usd=500,value_term='Max Insured Value',estimated_turnaround='90-100 business days',notes='8 AM Pacific 접수 재개. old_fee는 중단 전 마지막 게시 요금이며 중단 기간에 제출 가능한 가격을 뜻하지 않음.')

# Bound an explicitly documented regime only when the next official notice
# names its prior fee, or explicitly changes its submission conditions.
for d in rows:
 if d['record_type']!='official_effective_event' or not d['fee_usd'] or d['effective_end_date']:continue
 later=[c for c in changes if c['event_date']>d['effective_start_date'] and c['service']==d['service'] and c['old_fee_usd']==d['fee_usd']]
 if later:
  c=min(later,key=lambda x:x['event_date'])
  d['effective_end_date']=(datetime.date.fromisoformat(c['event_date'])-datetime.timedelta(days=1)).isoformat()
  d['end_status']='derived_day_before_next_explicit_old_to_new_fee_notice'
  d['supporting_source_ids']=';'.join(filter(None,[d['supporting_source_ids'],c['source_id']]))
for service,start,end in [('Value Bulk','2026-02-10','2026-05-17'),('Value','2026-02-10','2026-06-01'),('Value Plus','2026-02-10','2026-06-01'),('Value Max','2026-02-10','2026-06-01')]:
 for d in rows:
  if d['service']==service and d['effective_start_date']==start:
   d['effective_end_date']=end;d['end_status']='minimum_condition_change' if service=='Value Bulk' else 'new_submission_pause_not_fee_cancellation'
   d['notes']+=' 이 종료일은 접수 조건/가용성 구간의 끝이며 요금 자체가 소멸했다는 뜻은 아님.'

# Parse card-only promotions. Other item/service specials are explicitly excluded.
def parse_deadline(b):
 m=re.search(r'Offer (?:Expires|Good Through)\s+([^\n]+)',b,re.I)
 if not m:return ''
 raw=m[1];num=re.search(r'(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(20\d\d)',raw)
 if num:return datetime.date(int(num[3]),int(num[1]),int(num[2])).isoformat()
 mon=re.search(r'([A-Za-z]+)\.?\s+(\d{1,2}),?\s+(20\d\d)',raw)
 if mon:
  months={v.lower():i for i,v in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],1)}
  if mon[1][:3].lower() in months:return datetime.date(int(mon[3]),months[mon[1][:3].lower()],int(mon[2])).isoformat()
 return ''
specials=[]
for sid in sorted(s for s in sources if s.startswith('B') and text(s)):
 t=text(sid);lines=t.splitlines();heads=[]
 for i,l in enumerate(lines):
  if not re.match(r'^(?:Starting at )?\$[\d,.]+|^\d+% Off|^Up to \$\d+ Off',l,re.I):continue
  prev=lines[i-1] if i else '';nxt=lines[i+1] if i+1<len(lines) else ''
  oldstyle=('Limited Time' in nxt) or ('Original Authentication Fee' in nxt) or (i+2<len(lines) and 'Limited Time' in lines[i+2])
  newstyle=bool(re.match(r'(?:Declared Value:|Max Insured Value:|Estimated Turnaround Time:|Get Started)',nxt))
  if not oldstyle and not newstyle:continue
  hi=i-2 if 'COLLECTORS CLUB' in prev.upper() else i-1
  name=lines[hi]
  if name in ['Declared Value Limit','Services Available:'] or name.startswith('$'):continue
  heads.append((hi,i,name))
 for j,(hi,i,name) in enumerate(heads):
  stop=heads[j+1][0] if j+1<len(heads) else next((k for k in range(i+1,len(lines)) if lines[k] in ['Professional Sports Authenticator (PSA) & PSA/ DNA are divisions of Collectors Holdings, Inc.','Sponsored Ads','Company']),len(lines))
  b='\n'.join(lines[hi:stop]);bad=any(x in name.lower() for x in ['autograph','encapsulation','blue label','dual service','ticket','pack','pop!','funko','photo','comic','magazine','ball'])
  if bad:exclusions.append(dict(source_id=sid,offer_name=name,reason='Non-card-grading / autograph / dual / ticket / pack / Funko / other item special'));continue
  if re.search(r'^\$[\d,.]+\s+[Oo][Ff][Ff]',lines[i]):
   p=re.search(r'\$([\d,.]+)\s+for\s+(?:Super )?Express\s+Grading',b,re.I)
  else:p=re.search(r'^\$([\d,.]+)\s*(?:/Card|per Card|/card)',lines[i],re.I)
  if not p:continue
  cap=re.search(r'(?:Declared Value Limit\n\$|(?:Declared Value:|Max Insured Value:)\s*\$)([\d,]+)',b)
  mn=re.search(r'(\d(?:\s?\d)*)\s*(?:-|–)?\s*[Cc]ard\s+[Mm]inimum',b)
  membership='Collectors Club' if re.search(r'Collectors Club|COLLECTORS CLUB',b) else 'not_stated_in_snapshot'
  term='Max Insured Value' if 'Max Insured Value:' in b else 'Declared Value'
  exclusions_text=re.search(r'Exclusions(?:\n|:\s*)([^\n]+)',b)
  eligibility=[]
  for label in ['Years Accepted','Categories Accepted','Item Types Accepted']:
   m=re.search(re.escape(label)+r'\n([^\n]+)',b)
   if m:eligibility.append(label+': '+m[1])
  if 'Details:' in b:
   details=b.split('Details:',1)[1]
   eligibility.extend(l for l in details.splitlines() if not any(x in l.lower() for x in ['imaging','collectors club','join now','grader notes','declared value','turnaround']) and l not in ['Get Started','Learn more'])
  tt=re.search(r'(?:Estimated Turnaround Time:\s*|Turnaround Time \(Estimated\)\n)([^\n]+)',b)
  deadline=parse_deadline(b)
  service=next((s for s in ['Super Express','Express','Regular','Value Plus','Value Bulk','TCG Bulk','Value Max'] if s.lower() in name.lower()),name)
  d=row(service,sid,service_original=name,record_type='archived_promotion_observation',offer_type='bundled_promotion' if 'Grade & Sell' in name else 'limited_time_promotion',fee_usd=float(p[1].replace(',','')),max_value_usd=int(cap[1].replace(',','')) if cap else None,value_term=term,membership=membership,min_cards=int(mn[1].replace(' ','')) if mn else 0 if re.search('No card minimum|No minimum quantity',b,re.I) else None,minimum_condition='explicit_numeric_minimum' if mn else 'explicit_no_minimum' if re.search('No card minimum|No minimum quantity',b,re.I) else 'not_stated_in_snapshot',eligibility='; '.join(eligibility) or 'not_stated_in_snapshot',exclusions=exclusions_text[1] if exclusions_text else 'See archived source general card-grading exclusions',effective_end_date=deadline,end_status='official_scheduled_deadline' if deadline else 'unknown',observed_date=getdate(sources[sid]),availability='advertised_at_snapshot',estimated_turnaround=tt[1] if tt else '',verification_status='official_archive_promotion',notes='할인 시작일은 보존일로 대체하지 않음. 종료일은 게시된 예정 마감일이며 조기 변경·철회 여부는 별도 미확인.')
  if name=='Super Express Special' and sid=='B012':d['notes']+=' 같은 명칭 B010/B013과 달리 본 보존본의 상한은 $2,499. 원문 차이를 교정하지 않고 그대로 보존.'
  if d['effective_end_date'] and d['observed_date']>d['effective_end_date']:
   d['availability']='expired_offer_still_visible';d['notes']+=' 보존일에 이미 종료된 광고가 남아 있음; 해당 날짜에 제출 가능했다고 해석하면 안 됨.'
  specials.append(d)

# Secondary history is cross-validation, never an effective-date authority.
secondary=[];last_service=None;in_history=False
history_names=sorted(['Value','Standard','Priority','Express','Super Express','Premier','Walk-Through','Regular','Trading Card Game Bulk','Value Bulk','Value Plus','Value Max'],key=len,reverse=True)
for line in text('S003').splitlines():
 if line=='Price history':in_history=True;continue
 if line=='Every change':in_history=False;last_service=None
 if not in_history:continue
 for name in history_names:
  if line.startswith(name+' ') and any(x in line for x in [' $',' Retired',' Paused']):
   last_service='TCG Bulk' if name=='Trading Card Game Bulk' else name;break
 if last_service:
  for date,fee,paused in re.findall(r'(\d{1,2} [A-Z][a-z]{2} 20\d\d): \$([\d,.]+)( \(Paused\))?',line):
   dt=datetime.datetime.strptime(date,'%d %b %Y').date().isoformat()
   if START<=dt<=END:secondary.append((last_service,dt,float(fee.replace(',','')),bool(paused)))
secondary=sorted(set(secondary),key=lambda x:(x[1],x[0]))
lookup=collections.defaultdict(list)
for o in obs:lookup[(o['service'],o['observed_date'])].append(o)
cross=[]
for s,dt,fee,paused in secondary:
 matches=lookup.get((s,dt),[])
 status='matched' if matches and all(abs(o['fee_usd']-fee)<.0001 for o in matches) else 'mismatch' if matches else 'secondary_only_no_matching_primary_snapshot'
 cross.append(dict(service=s,observed_date=dt,secondary_fee_usd=fee,secondary_paused=paused,primary_source_ids=';'.join(o['source_id'] for o in matches),primary_fee_usd=matches[0]['fee_usd'] if matches else None,check_status=status,secondary_source_id='S003'))
 if not matches:
  row(s,'S003',record_type='secondary_price_observation',fee_usd=fee,observed_date=dt,availability='paused_last_posted_fee' if paused else 'secondary_reported_listing',fee_semantics='last_posted_before_pause' if paused else 'published_fee',verification_status='secondary_only',notes='보조 자료의 자체 점검일 또는 인용 보존일. 해당 원본을 이번 조사에서 직접 검증하지 못했으므로 시행일·가액 상한·최소수량으로 사용하지 않음.')
write('PSA_Cross_Validation.csv',cross)

# Inexact historical transitions are interval-censored and cannot be counted as exact events.
for s in sorted(set(o['service'] for o in obs)):
 seq=sorted([o for o in obs if o['service']==s],key=lambda x:x['observed_date'])
 for a,b in zip(seq,seq[1:]):
  if a['fee_usd']==b['fee_usd']:continue
  exact=next((c for c in changes if c['service']==s and c['event_date'] and a['observed_date']<c['event_date']<=b['observed_date'] and c['new_fee_usd']==b['fee_usd']),None)
  if exact:continue
  # An intervening newly named tier isn't compared with a different service.
  if any(c['service']==s and c['window_after_date']==a['observed_date'] and c['window_on_or_before_date']==b['observed_date'] for c in changes):continue
  change(s,b['source_id'],'','observed_fee_transition_unknown_effective_date',new=b['fee_usd'],old=a['fee_usd'],event_date_status='interval_censored',old_observation_date=a['observed_date'],new_observation_date=b['observed_date'],window_after_date=a['observed_date'],window_on_or_before_date=b['observed_date'],supporting_source_ids=a['source_id'],verification_status='official_archives_date_unknown',notes='변경은 이 범위 안에 적어도 한 번 존재. 중간 변경 횟수·실제 시행일은 미확인; 최초 새 보존일을 시행일로 대체하지 않음.')
for s,old_sid,new_sid in [('TCG Bulk','A013','A014'),('Value Max','A033','A034')]:
 a=next(o for o in obs if o['source_id']==new_sid and o['service']==s)
 change(s,new_sid,'','first_listing_date_not_launch_date',new=a['fee_usd'],event_date_status='launch_date_unknown',window_after_date=getdate(sources[old_sid]),window_on_or_before_date=a['observed_date'],supporting_source_ids=old_sid,verification_status='official_listing_only',notes='직전 요금표에는 별도 정규 서비스가 없고 다음 보존본에서 등장. 요금표 누락 가능성 때문에 이 창을 확정 출시 구간으로 단정하지 않음.')

def policy(pid,sid,scope,summary,observed='',effective='',notes=''):
 policies.append(dict(policy_id=pid,source_id=sid,source_url=url(sid),observed_date=observed,effective_date=effective,effective_end_date='',scope=scope,summary_ko=summary,verification_status='official_confirmed_at_source',notes=notes))
for sid in ['D001','D002','D004']:
 if 'reserves the right to decline your Declared Value' in text(sid):
  policy('UP-'+sid,sid,'Declared Value / service-level adjustment','PSA는 신고가액을 받아들이지 않고 감정 완료 조건으로 적정 서비스 등급의 요금을 요구할 권리를 명시.',getdate(sources[sid]),notes='해당 보존본에서 존재만 확인. 도입일 및 연속 적용 기간은 미확인; D004의 추출 본문은 일부만 남아 있음.')
for sid in ['A013','A014','A015','A016','A017','C012','C013','C014','C016']:
 if 'between $500 and $999' in text(sid):
  policy('UP-EX-'+sid,sid,'Value / Value Bulk exception','Value $25 및 Value Bulk $19에서 감정 후 가액이 $500~999인 특정 카드에는 $75 대신 $40을 청구한다는 예외.',getdate(sources[sid]),notes='정규 요금표의 Value Plus $40과 동일한 서비스라고 단정하지 않음. 예외 도입·종료일 미확인.')
for sid in ['D005','S012']:
 policy('UP-'+sid,sid,'Sections 2, 10, 16','감정 후 공정시장가액이 MIV 상한을 넘으면 PSA가 적정 상위 등급 요금을 요구할 수 있음. 거절·미지급 시 미처리 반송 비용과 최초 제출 등급 요금이 발생할 수 있음. 서비스 등급 조정 합계가 $500 또는 접수 시 안내된 더 낮은 한도 이내이면 별도 통지·추가 승인 없이 결제할 수 있다는 조항.',getdate(sources[sid]) if sid=='D005' else '',notes=('Last Updated: February 10, 2026' if sid=='D005' else 'Last Updated: April 22, 2026')+'는 문서 표기 갱신일이며 각 조항 최초 시행일을 증명하지 않음. 2022~2025년에 소급하지 않음.')
policy('UP-FAQ','S013','Current FAQ: individual item upgrade','가액 과소 신고 시 등급 자체에는 영향 없이 해당 카드만 상위 서비스로 조정하며 주문 전체가 조정되는 것은 아니라고 FAQ는 설명. 추가 요금 통지·지급 후 새 MIV 보장. 배송·취급비 차액이 생길 수 있음.',notes='2026-11-14 열람한 현행 안내이며 과거 전체 기간 적용 근거는 아님. FAQ의 통지 설명과 약관의 무통지 결제 권한은 구분해 읽어야 함.')
for sid in ['A030','A033','A041','A049']:
 t=text(sid);base=7999 if sid=='A030' else 9999
 if 'increases by $399' in t:policy('PREM10-'+sid,sid,'Premium 10 price formula',f'게시 시작 요금 ${base:,}; 가액 $350,000 이하 기본, 이를 초과하는 매 $10,000 또는 그 일부마다 $399 가산. $250,001 이상 구간은 상한이 아닌 하한.',getdate(sources[sid]),notes='개별 카드 비용은 계산하지 않음. 원문 요금 규칙만 보존.')
write('PSA_Upcharge_Policies.csv',policies)
write('PSA_Excluded_Offers.csv',exclusions)

# Human-readable gaps focus on substantive unknowns, not a fabricated daily schedule.
gaps=[
 dict(gap_id='G01',period_start='2022-01-01',period_end='2022-01-22',topic='연구 초기',status='partially_verified',description='Regular $100 재개는 2021-12-29 공식 공지 확인. 다른 등급의 최초 본문 확인은 1/23이며 모든 서비스의 1/1 상태를 추정하지 않음.',source_ids='S018;A001'),
 dict(gap_id='G02',period_start='2022-01-01',period_end='2022-05-09',topic='Economy 접수 자격',status='availability_not_fully_verified',description='3/7 전체 가격표에 $50/CC가 게시됐지만, 서비스 페이지에 없고 5/10에 전체 CC 회원 재개 공지. 할당 접수와 일반 개방을 구분; 일별 가용성 미확인.',source_ids='C002;A002;S018'),
 dict(gap_id='G03',period_start='2023-08-02',period_end='2024-10-01',topic='일반 요금의 변경 시점',status='effective_dates_unknown',description='여러 일반 요금의 금액 변화는 앞뒤 보존본으로 확인. 중간 서비스 페이지 보존본들이 열리지 않아 정확 시행일과 중간 추가 변경 횟수는 미확인. 2025 공식 회고는 2024년 2월 업데이트를 언급하지만 일자를 주지 않음.',source_ids='A017;A018-A029;A030;S007'),
 dict(gap_id='G04',period_start='2025-01-18',period_end='2025-02-23',topic='Value Max 신설',status='launch_date_unknown',description='2/23에 $59.99 별도 등급이 확인되나 2/23을 실제 출시일로 사용하지 않음.',source_ids='A033;A034'),
 dict(gap_id='G05',period_start='2026-07-16',period_end='2026-10-31',topic='기간 말 상세 요금표',status='partially_verified',description='9/20·10/8 공식 요금표 보존본은 접근 실패. 9/9·10/28 공식 공지로 핵심 변경 확인, Cardboard Journal 10/30 관측은 보조 확인. Premium 상세 전체표의 일별 유지 여부와 10/31 당일 관측은 미확인.',source_ids='A049;A050;A051;S009;S005;S003'),
 dict(gap_id='G06',period_start=START,period_end=END,topic='모든 할인 시작일과 누락 캠페인',status='not_exhaustive',description='월별 보존본·공식 공지에서 확인된 할인만 수집. 보존일을 시작일로 만들지 않았고 전체 캠페인 존재·부재 및 조기 철회 여부를 일별로 입증하지 못함.',source_ids='S016;B001-B042;S014;S018'),
 dict(gap_id='G07',period_start=START,period_end=END,topic='오버차지 규정의 모든 개정일',status='version_history_incomplete',description='일부 연도 약관 보존본과 2023 예외·2026 약관을 확인했으나 각 조항 최초 도입·폐지일 전체는 미확인. 현행 정책을 과거 전체에 소급하지 않음.',source_ids='D001-D005;A013-A017;S012;S013'),
]
write('PSA_Unverified_Intervals.csv',gaps)

rows.sort(key=lambda r:(r['effective_start_date'] or r['observed_date'] or '9999',r['service'],r['record_type']))
for i,r in enumerate(rows,1):r['record_id']=f'F{i:04d}'
changes.sort(key=lambda c:(c['event_date'] or c['window_on_or_before_date'] or '9999',c['service'],c['change_type']))
for i,c in enumerate(changes,1):c['change_id']=f'CH{i:03d}'
write('PSA_Historical_Fees.csv',rows);write('PSA_Fee_Changes.csv',changes)

source_rows=[]
used=set(r['source_id'] for r in rows)|set(c['source_id'] for c in changes)|set(p['source_id'] for p in policies)
for sid,m in sorted(sources.items()):
 p=E/sid;body=next(p.glob('original.*'),None);t=text(sid)
 classification='secondary' if sid=='S003' or sid=='S023' else 'official_archived' if sid[0] in 'ABCDEF' else 'archive_index' if 'cdx/search/cdx' in m['requested_url'] else 'official_current_or_dated'
 status='captured' if m['status']==200 else 'unavailable'
 if m['status']==200 and body and body.suffix=='.html' and not t:status='captured_no_extractable_text'
 if sid in ['S024','S025']:status='redirected_article_not_preserved'
 if sid=='S015':status='official_chart_visually_verified'
 relevant=[r for r in rows if r['source_id']==sid]
 title=t.splitlines()[0] if t else 'Wayback CDX index' if classification=='archive_index' else sid
 source_rows.append(dict(source_id=sid,title=title,source_type=classification,requested_url=m['requested_url'],final_url=m.get('final_url',''),archive_date=getdate(m),retrieved_utc=m['retrieved_utc'],http_status=m['status'],verification_status=status,used_for_records=sid in used,fee_records=len(relevant),sha256=m.get('sha256',''),local_evidence=str(body.relative_to(OUT)) if body else '',notes=m.get('error','')))
write('PSA_Sources.csv',source_rows)

# Compact service comparison links each observed regime back to the full fee history.
comparison=[]
for s in sorted(set(r['service'] for r in rows)):
 rr=[r for r in rows if r['service']==s and r['offer_type']=='standard' and r['fee_usd'] is not None and r['record_type']!='preperiod_baseline']
 if not rr:continue
 states=collections.OrderedDict()
 for r in rr:
  key=(r['fee_usd'],r['max_value_usd'],r['value_floor_usd'],r['value_term'],r['membership'],r['min_cards'])
  states.setdefault(key,[]).append(r)
 for key,items in states.items():
  dates=sorted(r['observed_date'] or r['effective_start_date'] for r in items if r['observed_date'] or r['effective_start_date'])
  comparison.append(dict(service=s,fee_usd=key[0],max_value_usd=key[1],value_floor_usd=key[2],value_term=key[3],membership=key[4],min_cards=key[5],first_evidence_date=dates[0],last_evidence_date=dates[-1],evidence_rows=len(items),record_ids=';'.join(r['record_id'] for r in items),notes='처음·마지막 근거일이며 연속 적용 시작·종료일이 아님. 가격/상한/조건이 다른 상태를 분리.'))
write('PSA_Service_Regime_Observations.csv',comparison)
comparison=[]
status_notes={
 'Value Bulk':'6/2 신규 접수 중단. 5/18 최소 50장 변경. 표시 수량은 금액 근거 당시 조건.',
 'Value Plus':'6/2 신규 접수 중단; 10/31까지 재개 확인 없음.',
 'Value Max':'6/2 신규 접수 중단; 10/31까지 재개 확인 없음.',
 'TCG Bulk':'2/10 Value Bulk로 통합; 별도 신규 접수 등급 종료.',
 'Regular':'9/9 Priority로 개명; 아래 금액은 마지막 Regular 근거.',
 'Walk-Through':'9/9 Premier로 개명; 아래 금액은 마지막 Walk-Through 근거.',
 'Economy':'2023년 표에서는 미표시. 정확 종료일은 미확인.',
 'Bulk':'2023년 Value Bulk 체계로 개편. 정확 기존 등급 종료일 미확인.',
 'Value':'10/29 $39.99 재개. 6/2~재개 전에는 신규 접수 중단.',
 'Standard':'9/14 신설. 10/28 TAT 개선; 10/31 당일 별도 표 관측 없음.',
 'Priority':'9/9 Regular에서 개명. 10/28 TAT 개선.',
 'Premier':'9/9 Walk-Through에서 개명.',
 'Express':'9/9 $199 시행.',
 'Super Express':'5/14 $349 시행.',
}
for s in sorted(set(r['service'] for r in rows)):
 rr=[r for r in rows if r['service']==s and r['offer_type']=='standard' and r['fee_usd'] is not None and r['verification_status']!='secondary_only' and r['record_type']!='preperiod_baseline']
 if not rr:continue
 r=max(rr,key=lambda r:r['observed_date'] or r['effective_start_date'])
 comparison.append(dict(service=s,last_primary_evidence_date=r['observed_date'] or r['effective_start_date'],last_documented_fee_usd=r['fee_usd'],fee_basis=r['fee_basis'],max_value_usd=r['max_value_usd'],value_floor_usd=r['value_floor_usd'],value_term=r['value_term'],membership_at_fee_evidence=r['membership'],min_cards_at_fee_evidence=r['min_cards'],source_id=r['source_id'],record_id=r['record_id'],availability_note=status_notes.get(s,'7/15 가격표 게시 확인. 이후 모든 날짜의 지속 운영은 미확인.')))
write('PSA_Service_Comparison.csv',comparison)

exact=[c for c in changes if c['event_date_status']=='official_exact' and c['change_type'] in ['fee_change','fee_change_on_reopening'] and START<=c['event_date']<=END and c['old_fee_usd'] is not None and c['new_fee_usd'] is not None and c['old_fee_usd']!=c['new_fee_usd']]
stats=dict(fee_records=len(rows),archive_regular_observations=len(obs),archive_main_success=sum(1 for s in sources if s.startswith('A') and sources[s]['status']==200),archive_main_attempted=sum(1 for s in sources if s.startswith('A')),archive_pricing_success=sum(1 for s in sources if s.startswith('C') and sources[s]['status']==200),archive_specials_success=sum(1 for s in sources if s.startswith('B') and sources[s]['status']==200),promotion_observations=len(specials),sources=len(sources),exact_fee_change_dates=len(set(c['event_date'] for c in exact)),exact_fee_change_tier_events=len(exact),exact_dates=sorted(set(c['event_date'] for c in exact)),interval_fee_transitions=sum(c['change_type']=='observed_fee_transition_unknown_effective_date' for c in changes),secondary_observations=len(secondary),crosscheck_matches=sum(x['check_status']=='matched' for x in cross),crosscheck_mismatches=sum(x['check_status']=='mismatch' for x in cross),gaps=len(gaps))
(R/'collection_summary.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2))
(R/'workbook_data.json').write_text(json.dumps(dict(rows=rows,changes=changes,sources=source_rows,comparison=comparison,policies=policies,gaps=gaps,stats=stats),ensure_ascii=False))
assert stats['crosscheck_mismatches']==0, 'Resolve primary/secondary mismatches before delivery'
assert len(set(r['record_id'] for r in rows))==len(rows)
assert all(r['source_id'] in sources for r in rows)
assert all(not r['effective_start_date'] for r in rows if r['record_type'] in ['archived_price_observation','archived_promotion_observation','secondary_price_observation'])
assert all(r['fee_usd'] is None for r in rows if r['availability']=='paused_new_submissions')
print(json.dumps(stats,ensure_ascii=False,indent=2))
