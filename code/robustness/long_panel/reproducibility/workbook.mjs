import fs from 'node:fs/promises';
import path from 'node:path';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';

const root=process.cwd(), out=path.join(root,'outputs/pokemon_robustness_2026-11-14');
const data=JSON.parse(await fs.readFile(path.join(root,'work/robustness_extension/workbook_data.json'),'utf8'));
const wb=Workbook.create();
const names={'핵심비교':'49개 모형의 POP 계수 비교','전체계수':'프리미엄 통제를 포함한 전체 계수','갱신일선택':'가격 갱신일 선택과 변동성','주간관측수':'200장 주간 실제 관측치'};
const labels={analysis_label:'분석 방법',model_label:'모형',coefficient:'POP 계수',ci95_low:'95% CI 하한',ci95_high:'95% CI 상한',p_value:'p값',holm_p_report:'Holm p',holm_family:'검정군',n:'관측치 수',cards:'카드 수',dates:'날짜 수',model:'모형',outcome:'종속변수',term:'설명변수',cluster_se:'군집 SE',p_holm_additional_40:'신규 Holm p',p_holm_original_15:'기존 Holm p',price_series:'가격',selection:'선택 기준',baseline_daily_vol_mean:'기존 일별 σ 평균',conditional_update_vol5_mean:'갱신조건부 σ (5)',conditional_update_vol10_mean:'갱신조건부 σ (10)',total_pop_mean:'Total POP 평균',price_median:'가격 중앙값 ($)',promo_fraction:'프로모 비중',Sample_ID:'Sample_ID',PSA_Spec_ID:'PSA Spec ID',weekly_anchor:'주간 요일',rows:'실제 주간 행',six_series_positive_complete_rows:'6개 변수 양수 공통 행',first_date:'최초일',last_date:'최종일',seven_day_pairs:'7일 관측쌍',max_pop_state_age_days:'POP 변경 경과 최대일',pop_state_over_30_days_rows:'POP 경과 30일 초과 행',Category:'구분',Card_Title:'카드명'};
const letter=n=>{let s='';for(let k=n+1;k>0;k=Math.floor((k-1)/26))s=String.fromCharCode(65+(k-1)%26)+s;return s;};
await fs.mkdir(path.join(root,'work/robustness_extension/previews'),{recursive:true});
for(const [name,p] of Object.entries(data)){
 const sh=wb.worksheets.add(name);sh.showGridLines=false;
 const rows=p.data.map(row=>row.map((v,j)=>{
   if(v===null)return null;
   const col=p.columns[j];
   if(col==='PSA_Spec_ID')return String(v);
   if(['first_date','last_date'].includes(col))return new Date(v.slice(0,10)+'T00:00:00Z');
   if(col==='price_series')return String(v)==='raw'?'Raw':'PSA '+v;
   if(col==='selection')return ({all_dates:'전체 관측일',unchanged_dates:'가격 불변일',updated_dates:'가격 갱신일',update_vol_min5:'현재 갱신·최근 5개 이상',update_vol_min10:'현재 갱신·최근 10개 이상'})[v]??v;
   if(col==='weekly_anchor')return v==='Sunday'?'일요일':'수요일';
   if(col==='holm_family')return v==='original_15'?'기존 15개':'신규 40개';
   return v;
 }));
 const cols=p.columns.length, count=rows.length;
 sh.getRange('A2').values=[[names[name]]];sh.getRange('A2').format.font={name:'Arial',size:14,bold:true,color:'#26495E'};
 const note=name==='핵심비교'?'추세 통제에서 V10은 유지되지 않습니다. CI는 개별 95%, Holm은 검정군별 값입니다.':name==='전체계수'?'기존 9개 + 추가 40개 모형. 추세 부차 계수는 별도 CSV에 보존했습니다.':name==='갱신일선택'?'σ는 % 단위. 갱신조건부 σ는 매일의 위험과 추정 대상이 다릅니다.':'실제 가격 관측일만 사용. POP은 가격 시각 이전 상태이며 최초·최종 경계를 지켰습니다.';
 sh.getRange('A3').values=[[note]];sh.getRange('A3').format.font={name:'Arial',size:10,color:'#555555'};
 sh.getRangeByIndexes(4,0,1,cols).values=[p.columns.map(c=>c==='coefficient'&&name==='전체계수'?'회귀계수':labels[c]??c)];
 sh.getRangeByIndexes(5,0,count,cols).values=rows;
 const used=sh.getRangeByIndexes(4,0,count+1,cols);
 used.format.font={name:'Arial',size:10};used.format.columnWidth=18;used.format.rowHeight=23;used.format.verticalAlignment='center';
 const header=sh.getRangeByIndexes(4,0,1,cols);
 header.format.fill='#26495E';header.format.font={name:'Arial',size:10,bold:true,color:'#FFFFFF'};header.format.wrapText=true;header.format.rowHeight=36;header.format.horizontalAlignment='center';
 for(let j=0;j<cols;j++){
   const c=p.columns[j], rng=sh.getRangeByIndexes(5,j,count,1);
   if(c==='PSA_Spec_ID')rng.setNumberFormat('@');
   else if(['first_date','last_date'].includes(c))rng.setNumberFormat('yyyy-mm-dd');
   else if(c.startsWith('p_')||c==='holm_p_report')rng.setNumberFormat('0.000E+00');
   else if(['n','cards','dates','rows','six_series_positive_complete_rows','seven_day_pairs','pop_state_over_30_days_rows'].includes(c))rng.setNumberFormat('#,##0');
   else if(c==='promo_fraction')rng.setNumberFormat('0.0%');
   else if(rows.some(row=>typeof row[j]==='number'))rng.setNumberFormat('#,##0.000');
   if(['analysis_label','selection','outcome','term'].includes(c))sh.getRangeByIndexes(4,j,count+1,1).format.columnWidth=34;
   if(c==='Card_Title')sh.getRangeByIndexes(4,j,count+1,1).format.columnWidth=52;
   if(c==='model_label')sh.getRangeByIndexes(4,j,count+1,1).format.columnWidth=23;
   if(['six_series_positive_complete_rows','max_pop_state_age_days','pop_state_over_30_days_rows','conditional_update_vol5_mean','conditional_update_vol10_mean'].includes(c))sh.getRangeByIndexes(4,j,count+1,1).format.columnWidth=25;
 }
 sh.tables.add(`A5:${letter(cols-1)}${count+5}`,true,'RobustnessTable'+Object.keys(data).indexOf(name));
 sh.freezePanes.freezeRows(5);sh.freezePanes.freezeColumns(name==='핵심비교'||name==='주간관측수'?2:1);
 if(name==='핵심비교')sh.tabColor='#26495E';
}
wb.recalculate();
for(const name of Object.keys(data)){
 if(process.argv.includes('--render-selection-only')&&name!=='갱신일선택')continue;
 const blob=await wb.render({sheetName:name,range:'A1:I12',scale:1,format:'png'});
 await fs.writeFile(path.join(root,`work/robustness_extension/previews/${name}.png`),new Uint8Array(await blob.arrayBuffer()));
}
console.log((await wb.inspect({kind:'table',range:'핵심비교!A18:K27',include:'values',tableMaxRows:10,tableMaxCols:11,maxChars:5000})).ndjson);
console.log((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#SPILL!',options:{useRegex:true,maxResults:20}})).ndjson);
const xlsx=await SpreadsheetFile.exportXlsx(wb);await xlsx.save(path.join(out,'추가_강건성_결과.xlsx'));
console.log('Workbook saved');
