import fs from 'node:fs/promises';
import path from 'node:path';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const out='@DESKTOP@/CollectHolo_External_POP_Validation_2026-11-15';
const data=JSON.parse(await fs.readFile(path.join(out,'reproducibility/workbook_data.json'),'utf8'));
const wb=Workbook.create();
const labels={interval_days:'간격 일수',metric:'비교 지표',group:'집단',n:'관측 수',cards:'카드 수',exact_match_fraction:'정확 일치율',within1_fraction:'차이 1개 이내',mean_absolute_difference:'평균 절대차',abs_difference_p95:'절대차 95분위',correlation:'상관계수',first:'첫 관측일',last:'마지막 관측일',variant:'기본·강건성',model:'모형',source:'POP 정의·출처',coefficient:'회귀계수',cluster_se:'이중군집 SE',ci95_low:'95% CI 하한',ci95_high:'95% CI 상한',p_value:'원 p값',p_holm:'Holm p, 66검정',p_holm_main:'기존 Holm p, 15검정',dates:'날짜 군집 수',date_first:'설명변수 시작일',date_last:'설명변수 종료일',sample_sha256:'공통 표본 SHA256',benchmark:'요금 기준',service:'공식 서비스',grade:'PSA 등급',horizon_months:'후속 개월',outcome:'후속 결과',state:'비용 충당 상태',months:'월 군집 수',outcome_mean:'후속 결과 평균',outcome_median:'후속 결과 중위',CCR_mean:'CCR 평균',controlled_common_n:'통제 포함 공통 N',controlled_months:'통제 포함 월 수',status:'추정 상태',reason:'미추정 사유',Sample_ID:'Sample ID',PSA_Spec_ID:'PSA Spec ID',Category:'일반·프로모',Language:'언어',Card_Title:'확정 카드명',Set:'확정 세트',Card_Number:'확정 번호',ch_name:'CollectHolo 이름',ch_set:'CollectHolo 세트',ch_number:'CollectHolo 번호',ch_rows:'외부 관측 수',ch_first:'외부 시작일',ch_last:'외부 종료일',match_status:'매칭 상태',edition_basis:'판본 확인 근거'};
const titles={'POP일치':'동일 기준시각의 POP 수준과 증가량 비교','동일표본회귀':'동일 카드·날짜의 출처별 회귀 전체','비용기술통계':'고정된 가격·요금·CCR와 후속 POP 기술통계','비용추정불가':'비용 회귀의 표본 수와 미추정 사유','매칭명부':'확정 명부와 CollectHolo의 교집합','기존장기참고':'기존 장기 결과, 별도 표본의 맥락 자료'};
const notes={
 'POP일치':['간격 0은 수준, 1·7은 실제 날짜 간격의 증가량. CH 시각에 PD 상태를 as-of 조회.','Total_native는 Auth/Qualified 포함, Total_numeric18은 정의를 맞춘 비교. 행 가중 일치율.'],
 '동일표본회귀':['모형별 세 출처의 카드·날짜·가격·비POP통제가 동일. 카드FE+날짜FE, 이중군집.','66개 POP계수 한 가족 Holm. 개별95%CI는 동시구간 아님. 업체 간 계수차 검정은 수행하지 않음.'],
 '비용기술통계':['상태별 관측 평균·중위. 회귀나 유의성 검정이 아님. 서비스별 표본은 중복될 수 있음.','월말 5개, 통제 후 최대2개월. 가격·공식 요금·CCR는 기존 값. 6개월 POP은 생성하지 않음.'],
 '비용추정불가':['기존 비용 프로토콜의 최소8개월 군집을 유지. 최소 기준을 우회해 추정하지 않음.','N=0은 해당 후속 쌍이 없다는 뜻. 회귀계수 0 또는 효과 없음으로 해석하지 않음.'],
 '매칭명부':['확정 Spec ID 정확 일치 + 언어·번호·이름·세트 별칭 검토. 결과에 따른 카드 교체 없음.','최종 182종. 최종18종·외부전용81규격 제외 사유는 Unmatched_Cards.csv. 서로 다른 규격 합산 금지.'],
 '기존장기참고':['기존200종 장기 이벤트날짜 결과를 수정 없이 인용. 새 단기182종 패널과 표본·시점이 다름.','이 표와 새 결과의 차이를 POP 업체 차이로 해석하지 않음. 원래 Holm 가족도 별도.'],
};
const dateCols=new Set(['first','last','date_first','date_last','ch_first','ch_last']);
const countCols=new Set(['interval_days','n','cards','dates','months','grade','horizon_months','controlled_common_n','controlled_months','ch_rows']);
const letter=n=>{let s='';for(let k=n+1;k;k=Math.floor((k-1)/26))s=String.fromCharCode(65+(k-1)%26)+s;return s;};
await fs.mkdir(path.join(out,'reproducibility/previews'),{recursive:true});
for(const [name,t] of Object.entries(data)){
 const sh=wb.worksheets.add(name);sh.showGridLines=false;sh.tabColor=['POP일치','동일표본회귀'].includes(name)?'#243F5A':'#8196A6';
 sh.getRange('A2').values=[[titles[name]]];sh.getRange('A2').format.font={name:'Arial',size:15,bold:true,color:'#243F5A'};sh.getRange('A2').format.rowHeight=29;sh.getRange('A3:J3').format.borders={bottom:{style:'thin',color:'#AAB8C5'}};
 notes[name].forEach((v,i)=>{let r=sh.getRange(`A${4+i}`);r.values=[[v]];r.format.font={name:'Arial',size:10,color:'#586574'};r.format.rowHeight=22;});
 const rows=t.data.map(row=>row.map((v,j)=>v===null?null:dateCols.has(t.columns[j])?new Date(String(v).slice(0,10)+'T00:00:00Z'):v));
 sh.getRangeByIndexes(6,0,1,t.columns.length).values=[t.columns.map(c=>labels[c]??c)];sh.getRangeByIndexes(7,0,rows.length,t.columns.length).values=rows;
 const all=sh.getRangeByIndexes(6,0,rows.length+1,t.columns.length);all.format.font={name:'Arial',size:10};all.format.columnWidth=18;all.format.rowHeight=27;all.format.verticalAlignment='center';
 const h=sh.getRangeByIndexes(6,0,1,t.columns.length);h.format.fill='#243F5A';h.format.font={name:'Arial',size:10,bold:true,color:'#FFFFFF'};h.format.wrapText=true;h.format.rowHeight=42;h.format.horizontalAlignment='center';
 for(let j=0;j<t.columns.length;j++){
  const c=t.columns[j],body=sh.getRangeByIndexes(7,j,rows.length,1),full=sh.getRangeByIndexes(6,j,rows.length+1,1);
  body.format.horizontalAlignment=rows.some(r=>typeof r[j]==='number')?'right':'left';
  if(countCols.has(c)){body.setNumberFormat('#,##0');full.format.columnWidth=14;}
  else if(c.endsWith('_fraction')){body.setNumberFormat('0.0%');full.format.columnWidth=18;}
  else if(c.startsWith('p_')){body.setNumberFormat('0.000E+00');full.format.columnWidth=20;}
  else if(dateCols.has(c)){body.setNumberFormat('yyyy-mm-dd');full.format.columnWidth=17;}
  else if(c==='correlation')body.setNumberFormat('0.000000');
  else if(rows.some(r=>typeof r[j]==='number'))body.setNumberFormat('#,##0.000');
  if(['source','variant','outcome','service','metric'].includes(c))full.format.columnWidth=25;
  if(['Card_Title','Set','ch_name','ch_set'].includes(c))full.format.columnWidth=46;
  if(['reason','edition_basis','sample_sha256'].includes(c))full.format.columnWidth=80;
  if(c==='match_status')full.format.columnWidth=32;
 }
 sh.tables.add(`A7:${letter(t.columns.length-1)}${rows.length+7}`,true,'ExternalPOP_'+Object.keys(data).indexOf(name));sh.freezePanes.freezeRows(7);sh.freezePanes.freezeColumns(2);
 const source=sh.getRangeByIndexes(6,t.columns.length+1,3,1);source.values=[['출처'],['CollectHolo 원본 psa_population_daily.csv, 확정200종 명부'],['기존 PokeDATA 가격·POP, 공식 PSA 요금/비용 패널. 상세: README_Reproduce.md']];source.format.font={name:'Arial',size:10,color:'#586574'};source.format.columnWidth=105;
}
wb.recalculate();const inspect=[];
for(const [name,t] of Object.entries(data)){
 inspect.push((await wb.inspect({kind:'table',range:`${name}!A7:${letter(Math.min(9,t.columns.length-1))}11`,include:'values',tableMaxRows:5,tableMaxCols:10,maxChars:1200})).ndjson);
 if(!process.env.RENDER_SHEETS||process.env.RENDER_SHEETS.split(',').includes(name)){
 const p=await wb.render({sheetName:name,range:`A1:${letter(t.columns.length-1)}14`,scale:1,format:'png'});await fs.writeFile(path.join(out,'reproducibility/previews',name+'.png'),new Uint8Array(await p.arrayBuffer()));
 }
}
inspect.push((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20},maxChars:1000})).ndjson);
await fs.writeFile(path.join(out,'reproducibility/workbook_inspection.ndjson'),inspect.join('\n'));
const x=await SpreadsheetFile.exportXlsx(wb);await x.save(path.join(out,'Replication_Results.xlsx'));console.log('Saved six-sheet Replication_Results.xlsx');
