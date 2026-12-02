import fs from 'node:fs/promises';
import path from 'node:path';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';

const out='@DESKTOP@/PSA_Historical_Grading_Fees_2022_2026';
const data=JSON.parse(await fs.readFile(path.join(out,'reproducibility/workbook_data.json'),'utf8'));
const preview=path.join(process.cwd(),'work/psa_fee_research/previews');
await fs.mkdir(preview,{recursive:true});
const wb=Workbook.create();
const letter=n=>{let s='';for(let k=n+1;k>0;k=Math.floor((k-1)/26))s=String.fromCharCode(65+(k-1)%26)+s;return s;};
const labels={record_id:'기록 ID',service:'서비스',service_original:'원문 서비스·행사명',record_type:'기록 종류',offer_type:'요금·할인 구분',fee_usd:'감정료 (USD/장)',fee_basis:'금액 기준',currency:'통화',max_value_usd:'가액 상한 (USD)',value_floor_usd:'가액 하한 (USD)',value_term:'원문 가액 용어',membership:'회원 조건',min_cards:'최소 제출 장수',minimum_condition:'최소수량 확인 상태',eligibility:'제출 자격·범위',exclusions:'제외 항목',announcement_date:'발표일',effective_start_date:'실제 시행일',effective_end_date:'확인된 구간 종료일',start_status:'시작일 근거',end_status:'종료일 근거',observed_date:'관측·보존일',availability:'접수 가능 상태',fee_semantics:'금액의 의미',estimated_turnaround:'원문 예상 기간',source_id:'출처 ID',source_url:'출처 URL',supporting_source_ids:'보강 출처 ID',verification_status:'확인 상태',notes:'비고',change_id:'변경 ID',event_date:'실제 변경일',event_date_status:'변경일 확인 상태',change_type:'변경 종류',old_fee_usd:'이전 요금 (USD)',new_fee_usd:'새 요금 (USD)',old_observation_date:'이전 관측일',new_observation_date:'새 관측일',window_after_date:'이 날짜 초과',window_on_or_before_date:'이 날짜 이하',title:'자료 제목',source_type:'출처 종류',requested_url:'수집 URL',final_url:'최종 URL',archive_date:'Wayback 보존일',retrieved_utc:'수집 시각 (UTC)',http_status:'접속 결과',used_for_records:'기록 근거 사용',fee_records:'요금 행 수',sha256:'원본 SHA-256',local_evidence:'보존 파일',last_primary_evidence_date:'마지막 공식 금액 근거일',last_documented_fee_usd:'마지막 확인료 (USD/장)',membership_at_fee_evidence:'금액 근거 당시 회원 조건',min_cards_at_fee_evidence:'금액 근거 당시 최소 장수',availability_note:'이후 접수 상태·주의사항'};
const schemas={
 '서비스비교':['service','last_primary_evidence_date','last_documented_fee_usd','fee_basis','max_value_usd','value_floor_usd','value_term','membership_at_fee_evidence','min_cards_at_fee_evidence','source_id','record_id','availability_note'],
 '수수료이력':['record_id','service','record_type','observed_date','effective_start_date','effective_end_date','fee_usd','max_value_usd','min_cards','membership','availability','end_status','value_term','value_floor_usd','offer_type','start_status','minimum_condition','fee_semantics','service_original','announcement_date','eligibility','exclusions','estimated_turnaround','source_id','source_url','supporting_source_ids','verification_status','notes','fee_basis','currency'],
 '요금변경':['change_id','event_date','service','change_type','old_fee_usd','new_fee_usd','window_after_date','window_on_or_before_date','event_date_status','announcement_date','source_id','source_url','supporting_source_ids','old_observation_date','new_observation_date','verification_status','notes'],
 '출처':['source_id','title','source_type','archive_date','http_status','verification_status','fee_records','requested_url','final_url','retrieved_utc','used_for_records','sha256','local_evidence','notes'],
};
const payloads={'서비스비교':data.comparison,'수수료이력':data.rows,'요금변경':data.changes,'출처':data.sources};
const titles={'서비스비교':'PSA 미국 직접 제출 · 서비스별 마지막 공식 금액 근거','수수료이력':'PSA 역사적 감정료 · 원문 관측과 공식 시행 사건','요금변경':'PSA 요금·접수 조건 변경 · 정확한 날짜와 미확인 구간','출처':'PSA 출처 및 검증 상태 · 성공·실패 시도 모두 보존'};
const notes={
 '서비스비교':['2022-01-01 ~ 2026-10-31 | 마지막 금액 근거일은 연속 적용 종료일이 아닙니다.','이후 접수 중단·개명·조건 변경은 L열 참조. 할인은 수수료이력에서 별도 구분합니다.'],
 '수수료이력':['보존일 ≠ 시행일. 미확인 날짜·금액은 공란, 최소 0장은 원문의 최소수량 제한 없음입니다.','종료일은 해당 조건 구간 또는 예정 할인 마감이며, 종료 근거와 비고를 함께 읽으세요.'],
 '요금변경':['일반 금액 변경: 공식 시행일 9개 · 등급별 25건. 신규 등급·중단·할인은 별도 종류로 구분.','범위만 확인된 변경은 실제 변경일 공란. 이 날짜 초과 / 이하를 시행일로 대체하지 않습니다.'],
 '출처':['원본 URL·수집 시각·해시·보존 파일로 재검증할 수 있습니다. HTTP 200만으로 검증 완료를 뜻하지 않습니다.','현행 페이지 열람일은 2026-11-14. 과거 전체 기간에 현행 요금을 소급하지 않습니다.'],
};
for(const name of Object.keys(schemas)){
 const cols=schemas[name], records=payloads[name], sh=wb.worksheets.add(name);
 sh.showGridLines=false;
 sh.getRange('A1').values=[[titles[name]]];sh.getRange('A1').format.font={name:'Arial',size:15,bold:true,color:'#173F4F'};sh.getRange('A1').format.rowHeight=30;
 for(let i=0;i<2;i++){sh.getRange(`A${i+2}`).values=[[notes[name][i]]];sh.getRange(`A${i+2}`).format.font={name:'Arial',size:10,color:'#5A6570'};}
 sh.getRangeByIndexes(4,0,1,cols.length).values=[cols.map(c=>labels[c]??c)];
 const values=records.map(r=>cols.map(c=>{
  const v=r[c];if(v===undefined||v===null||v==='')return null;
  if(typeof v==='boolean')return v?'yes':'no';
  if(c.includes('date')&&/^\d{4}-\d{2}-\d{2}$/.test(String(v)))return new Date(v+'T00:00:00Z');
  return v;
 }));
 sh.getRangeByIndexes(5,0,records.length,cols.length).values=values;
 const whole=sh.getRangeByIndexes(4,0,records.length+1,cols.length);
 whole.format.font={name:'Arial',size:10};whole.format.verticalAlignment='center';whole.format.columnWidth=20;whole.format.rowHeight=name==='서비스비교'?78:58;
 const h=sh.getRangeByIndexes(4,0,1,cols.length);h.format.fill='#173F4F';h.format.font={name:'Arial',size:10,bold:true,color:'#FFFFFF'};h.format.wrapText=true;h.format.rowHeight=42;
 for(let j=0;j<cols.length;j++){
  const c=cols[j],r=sh.getRangeByIndexes(5,j,records.length,1),full=sh.getRangeByIndexes(4,j,records.length+1,1);
  full.format.wrapText=true;
  if(c.includes('date')&&!['event_date_status'].includes(c)) {full.format.columnWidth=16;r.setNumberFormat('yyyy-mm-dd');}
  if(c.endsWith('_usd')){r.setNumberFormat('$#,##0.00');full.format.columnWidth=18;}
  if(c.includes('min_cards')||c==='fee_records'){r.setNumberFormat('#,##0');full.format.columnWidth=18;}
  if(c.endsWith('_id')||c.endsWith('_ids'))full.format.columnWidth=c==='supporting_source_ids'?28:15;
  if(['service','service_original'].includes(c))full.format.columnWidth=c==='service'?25:44;
  if(['notes','availability_note','eligibility','exclusions'].includes(c))full.format.columnWidth=75;
  if(['source_url','requested_url','final_url'].includes(c))full.format.columnWidth=85;
  if(['record_type','event_date_status','change_type','end_status','start_status','availability','fee_semantics','verification_status','membership','membership_at_fee_evidence','minimum_condition','source_type'].includes(c))full.format.columnWidth=32;
  if(c==='sha256')full.format.columnWidth=72;
  if(c==='title')full.format.columnWidth=65;
  if(c==='local_evidence')full.format.columnWidth=40;
 }
 sh.tables.add(`A5:${letter(cols.length-1)}${records.length+5}`,true,'PSA_'+Object.keys(schemas).indexOf(name));
 sh.freezePanes.freezeRows(5);sh.freezePanes.freezeColumns(name==='수수료이력'?2:1);
}
// Link the comparison back to the authoritative rows; guard missing fields so
// empty source cells cannot appear as zero-dollar fees or zero-card minima.
const comp=wb.worksheets.getItem('서비스비교');
const hist=schemas['수수료이력'];
const links={last_documented_fee_usd:'fee_usd',fee_basis:'fee_basis',max_value_usd:'max_value_usd',value_floor_usd:'value_floor_usd',value_term:'value_term',membership_at_fee_evidence:'membership',min_cards_at_fee_evidence:'min_cards',source_id:'source_id',record_id:'record_id'};
for(let i=0;i<data.comparison.length;i++){
 const r=data.comparison[i],idx=data.rows.findIndex(x=>x.record_id===r.record_id),sr=idx+6;
 for(const [target,source] of Object.entries(links)){
  const a=`'수수료이력'!${letter(hist.indexOf(source))}${sr}`;
  comp.getRangeByIndexes(i+5,schemas['서비스비교'].indexOf(target),1,1).formulas=[[`=IF(${a}="","",${a})`]];
 }
 const source=data.rows[idx].observed_date?'observed_date':'effective_start_date';
 comp.getRange(`B${i+6}`).formulas=[[`='수수료이력'!${letter(hist.indexOf(source))}${sr}`]];
}
wb.recalculate();
console.log((await wb.inspect({kind:'table',range:'서비스비교!A5:L12',include:'values,formulas',tableMaxRows:8,tableMaxCols:12,maxChars:1800})).ndjson);
console.log((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20},maxChars:1500})).ndjson);
for(const name of Object.keys(schemas)){
 const blob=await wb.render({sheetName:name,range:name==='서비스비교'?'A1:F12':'A1:H11',scale:1,format:'png'});
 await fs.writeFile(path.join(preview,name+'.png'),new Uint8Array(await blob.arrayBuffer()));
}
const file=await SpreadsheetFile.exportXlsx(wb);await file.save(path.join(out,'PSA_Historical_Fees.xlsx'));
console.log('Saved PSA_Historical_Fees.xlsx');
