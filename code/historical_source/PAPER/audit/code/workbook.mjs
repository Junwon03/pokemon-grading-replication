import fs from 'node:fs/promises';
import path from 'node:path';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const out='@DESKTOP@/Pokemon_Paper_Preparation_2026-11-15';
const data=JSON.parse(await fs.readFile(path.join(out,'audit/workbook_data.json'),'utf8'));
const wb=Workbook.create();
const labels={series:'시계열',n:'관측 수',cards:'카드 수',first:'시작일',last:'종료일',definition:'측정 정의',service:'공식 서비스',grade:'PSA 등급',n_card_months:'카드·월 수',first_date:'시작일',last_date:'종료일',fraction_CCR_le1:'조건부 미충당 비율',CCR_median:'CCR 중위',Margin_median:'Margin 중위 USD',comparison_status:'비교 상태',benchmark:'요금 구간 기준',service_offer_id:'서비스 ID',PSA9_N:'PSA9 관측 수',PSA10_N:'PSA10 관측 수',common_card_months:'공통 카드·월',common_cards:'공통 카드 수',common_first:'공통 시작일',common_last:'공통 종료일',PSA9_only:'PSA9만 관측',PSA10_only:'PSA10만 관측',common_PSA9_under_fraction:'공통 PSA9 미충당',common_PSA10_under_fraction:'공통 PSA10 미충당',horizon_months:'후속 개월',outcome:'결과변수',model:'모형',panel:'기본·추세',coefficient:'회귀계수',ci95_low:'95% CI 하한',ci95_high:'95% CI 상한',p_value:'원 p값',p_holm:'원 검정군 Holm p',months:'월 군집 수',date_first:'설명변수 시작일',date_last:'설명변수 종료일',model_id:'원 모형 ID',holm_family:'원 검정군'};
const titles={'표본':'표본과 월말 관측 범위','Table1':'Table 1. 모든 정규 서비스의 조건부 비용 충당','등급공통표본':'동일 카드·월의 PSA 9·10 중첩','Table2_3개월':'Table 2. 3개월 후속 결과와 카드 추세','전체주검정':'모든 1·3·6개월 주 검정과 대응 추세'};
const notes={
 '표본':['원본에 존재하는 월말 날짜 UTC00:00 가격. 실제 체결가·종가가 아님.','POP은 관측 범위 내 과거 누적 상태를 as-of 연결. 가격 보간·이월 없음.'],
 'Table1':['Strict · 관측치 가중. 서비스별 기간·가액·조건부 자격을 적용.','등급별 표본이 다름. 실제 감정 손실률이 아님. 빈 비율은 관측불가이며 0%가 아님.'],
 '등급공통표본':['같은 서비스·카드·월에 두 등급이 모두 적격인 관측만 공통 집계.','새 회귀 없음. 기존 메인 표본을 대체하지 않으며 동일 실물·잠재 품질을 통제한 비교는 아님.'],
 'Table2_3개월':['Strict · 모든 6서비스·2등급·2결과·2모형, 기본+추세. 3개월 표시는 편집 기준.','개별 95% CI. Holm은 원래 가족 유지: 주 144, 강건성 유효 2,288. 모든 시차는 다음 시트.'],
 '전체주검정':['144개 기본 주 결과와 대응 144개 카드 추세를 모두 포함.','계수·CI·p 재추정 없음. 결과 단위: 수익률=100 log변화, POP=증가율%.'],
};
const categorical={
 series:{raw_price:'Raw 가격',psa_9_price:'PSA 9 가격',psa_10_price:'PSA 10 가격',total_pop:'Total POP',psa_9_pop:'PSA 9 POP',psa_10_pop:'PSA 10 POP'},
 outcome:{return:'등급 가격 로그수익률 %',total_growth:'Total POP 증가율 %'},
 panel:{baseline_primary:'기본 주 검정',card_trends:'카드별 선형 추세'},
 comparison_status:{conditional_comparison_not_actual_cost:'조건부 비교, 실제 비용 아님',no_usable_interval_or_no_eligible_price_pairs:'유효 구간/적격 가격쌍 없음'},
 definition:{'source actual month-end quote':'원본 월말 날짜 표시 가격','as-of cumulative state within observed POP window':'원본 POP 범위 내 as-of 누적 상태'},
};
const dateCols=new Set(['first','last','first_date','last_date','date_first','date_last','common_first','common_last']);
const countCols=new Set(['n','cards','months','grade','horizon_months','n_card_months','PSA9_N','PSA10_N','common_card_months','common_cards','PSA9_only','PSA10_only']);
const letter=n=>{let x='';for(let k=n+1;k;k=Math.floor((k-1)/26))x=String.fromCharCode(65+(k-1)%26)+x;return x;};
const inspections=[];
await fs.mkdir(path.join(out,'audit/previews'),{recursive:true});
for(const [name,tab] of Object.entries(data)){
 const sh=wb.worksheets.add(name);sh.showGridLines=false;sh.tabColor=name==='Table1'||name==='Table2_3개월'?'#243F5A':'#7791A6';
 const cols=tab.columns;
 sh.getRange('A2').values=[[titles[name]]];sh.getRange('A2').format.font={name:'Arial',size:15,bold:true,color:'#243F5A'};sh.getRange('A2').format.rowHeight=28;
 sh.getRange('A3:J3').format.borders={bottom:{style:'thin',color:'#A9B8C4'}};
 notes[name].forEach((x,i)=>{const r=sh.getRange(`A${i+4}`);r.values=[[x]];r.format.font={name:'Arial',size:10,color:'#586574'};r.format.wrapText=false;r.format.rowHeight=21;});
 const rows=tab.data.map(row=>row.map((v,j)=>{
  if(v===null)return null;const c=cols[j];
  if(dateCols.has(c))return new Date(String(v).slice(0,10)+'T00:00:00Z');
  return categorical[c]?.[v]??v;
 }));
 const start=7;
 sh.getRangeByIndexes(start-1,0,1,cols.length).values=[cols.map(c=>labels[c]??c)];
 sh.getRangeByIndexes(start,0,rows.length,cols.length).values=rows;
 const all=sh.getRangeByIndexes(start-1,0,rows.length+1,cols.length);all.format.font={name:'Arial',size:10};all.format.rowHeight=25;all.format.columnWidth=17;all.format.verticalAlignment='center';
 const header=sh.getRangeByIndexes(start-1,0,1,cols.length);header.format.fill='#243F5A';header.format.font={name:'Arial',size:10,bold:true,color:'#FFFFFF'};header.format.wrapText=true;header.format.rowHeight=40;header.format.horizontalAlignment='center';
 for(let j=0;j<cols.length;j++){
  const col=cols[j],r=sh.getRangeByIndexes(start,j,rows.length,1),full=sh.getRangeByIndexes(start-1,j,rows.length+1,1);
  r.format.horizontalAlignment=rows.some(x=>typeof x[j]==='number')?'right':'left';
  if(countCols.has(col)){r.setNumberFormat('#,##0');full.format.columnWidth=13;}
  else if(col.includes('fraction')||col==='fraction_CCR_le1'){r.setNumberFormat('0.0%');full.format.columnWidth=19;}
  else if(col==='p_value'||col==='p_holm'){r.setNumberFormat('0.000E+00');full.format.columnWidth=19;}
  else if(dateCols.has(col)){r.setNumberFormat('yyyy-mm-dd');full.format.columnWidth=17;}
  else if(rows.some(x=>typeof x[j]==='number'))r.setNumberFormat('#,##0.000');
  if(col==='service')full.format.columnWidth=24;
  if(col==='outcome')full.format.columnWidth=29;
  if(col==='panel')full.format.columnWidth=25;
  if(col==='model')full.format.columnWidth=22;
  if(col==='series')full.format.columnWidth=20;
  if(col==='definition')full.format.columnWidth=49;
  if(col==='comparison_status')full.format.columnWidth=42;
  if(col==='service_offer_id')full.format.columnWidth=28;
 }
 sh.tables.add(`A${start}:${letter(cols.length-1)}${start+rows.length}`,true,'PaperTable_'+Object.keys(data).indexOf(name));
 sh.freezePanes.freezeRows(start);sh.freezePanes.freezeColumns(name==='Table2_3개월'||name==='전체주검정'?2:1);
 // Source notes outside the numerical table; no calculation depends on audit data.
 const sc=cols.length+1;const source=sh.getRangeByIndexes(start-1,sc,4,1);
 source.values=[['출처 및 정의'],['기존 비용 분석의 CSV를 재사용. 계수·CI·p는 수정하지 않음.'],['표본·공통표본은 보존 원본의 기술 감사.'],['원본 경로·각 표의 선정 규칙: Supplementary_Results_Index.md']];
 source.format.font={name:'Arial',size:10,color:'#586574'};source.format.columnWidth=83;source.format.wrapText=false;
 const sources=sh.getRangeByIndexes(start+4,sc,2,1);sources.values=[['Source: Pokemon_Cost_Floor_Analysis_2026-11-14 / tables, data'],['Source: PokeDATA_200_History_2026-11-13; http://www.pokedata.io/']];sources.format.font={name:'Arial',size:10,color:'#586574'};
}
wb.recalculate();
for(const [name,tab] of Object.entries(data)){
 inspections.push((await wb.inspect({kind:'table',range:`${name}!A7:${letter(Math.min(tab.columns.length-1,9))}11`,include:'values',tableMaxRows:5,tableMaxCols:10,maxChars:1500})).ndjson);
 const last=letter(tab.columns.length-1);
 const preview=await wb.render({sheetName:name,range:`A1:${last}14`,scale:1,format:'png'});
 await fs.writeFile(path.join(out,'audit/previews',name+'.png'),new Uint8Array(await preview.arrayBuffer()));
}
inspections.push((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20},maxChars:1000})).ndjson);
await fs.writeFile(path.join(out,'audit/workbook_inspection.ndjson'),inspections.join('\n'));
const x=await SpreadsheetFile.exportXlsx(wb);await x.save(path.join(out,'Main_Tables.xlsx'));
console.log('Saved Main_Tables.xlsx with 5 sheets');
