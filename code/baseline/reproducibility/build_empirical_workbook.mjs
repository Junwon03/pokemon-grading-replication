import fs from 'node:fs/promises';
import path from 'node:path';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';

const root=process.cwd();
const out=path.join(root,'outputs/pokemon_empirical_2026-11-14');
const pack=JSON.parse(await fs.readFile(path.join(root,'work/empirical_workbook_data.json'),'utf8'));
const wb=Workbook.create();
const summary=wb.worksheets.add('요약');
const col=n=>{let s='';for(let k=n+1;k>0;k=Math.floor((k-1)/26))s=String.fromCharCode(65+(k-1)%26)+s;return s;};
const titles={관측기간:'원본 시계열의 관측 범위',기술통계:'실제 날짜가 같은 관측치의 기술통계',주회귀:'카드·날짜 고정효과 주 회귀',강건성:'일반·프로모 및 강건성 회귀',카드별관측수:'카드별 실제 분석 가능 관측치',카드별기간:'카드별 시계열 시작일과 종료일'};
const translate={series:'시계열',definition:'정의',cards:'카드 수',first_date:'최초일',last_date:'최종일',nonmissing_records:'비결측 기록',card_median_days:'카드별 날짜 중앙값',sample:'표본',variable:'변수',n:'관측치 수',mean:'평균',median:'중앙값',std:'표준편차',p25:'25백분위',p75:'75백분위',card_equal_weight_mean:'카드 동일 가중 평균',model:'모형',variant:'분석 표본·방법',outcome:'종속변수',term:'설명변수',coefficient:'회귀계수',cluster_se:'군집 SE',t_stat:'t값',df_cluster:'검정 자유도',p_value:'p값',ci95_low:'95% CI 하한',ci95_high:'95% CI 상한',dates:'실제 날짜 수',p_holm_main:'Holm p값',Sample_ID:'Sample_ID',PSA_Spec_ID:'PSA Spec ID',Category:'카드 구분',Language:'언어',Card_Title:'카드명',common_interval_start:'공통 구간 시작',common_interval_end:'공통 구간 종료',all_six_exact_date_rows:'6개 공통 실제 관측치',prem9_usable_n:'9/Raw 수준 N',prem10_usable_n:'10/Raw 수준 N',d_prem9_usable_n:'9/Raw 하루변화 N',d_prem10_usable_n:'10/Raw 하루변화 N',vol30_10_usable_n:'PSA 10 변동성 N',raw_price_start:'Raw 가격 시작',raw_price_end:'Raw 가격 종료',psa_9_price_start:'PSA 9 가격 시작',psa_9_price_end:'PSA 9 가격 종료',psa_10_price_start:'PSA 10 가격 시작',psa_10_price_end:'PSA 10 가격 종료',total_pop_start:'Total POP 시작',total_pop_end:'Total POP 종료',psa_9_pop_start:'PSA 9 POP 시작',psa_9_pop_end:'PSA 9 POP 종료',psa_10_pop_start:'PSA 10 POP 시작',psa_10_pop_end:'PSA 10 POP 종료'};
for(const [name,p] of Object.entries(pack)){
 const sh=wb.worksheets.add(name);const cols=p.columns.length;const rows=p.data.length;
 const values=p.data.map(row=>row.map((v,j)=>{
   if(v===null)return null;
   if(p.columns[j]==='PSA_Spec_ID')return String(v);
   if(typeof v==='string' && /(_date|_start|_end)$/.test(p.columns[j]) && /^\d{4}-\d{2}-\d{2}/.test(v))return new Date(v.slice(0,10)+'T00:00:00Z');
   return v;
 }));
 sh.showGridLines=false;
 sh.getRangeByIndexes(1,0,1,1).values=[[titles[name]]];
 sh.getRange('A2').format.font={name:'Arial',size:14,bold:true,color:'#183F57'};
 sh.getRangeByIndexes(3,0,1,cols).values=[p.columns.map(c=>translate[c]??c)];
 sh.getRangeByIndexes(4,0,rows,cols).values=values;
 const all=sh.getRangeByIndexes(3,0,rows+1,cols);
 all.format.font={name:'Arial',size:10};all.format.rowHeight=21;all.format.verticalAlignment='center';
 all.format.columnWidth=19;
 const header=sh.getRangeByIndexes(3,0,1,cols);
 header.format.fill='#214C67';header.format.font={name:'Arial',size:10,bold:true,color:'#FFFFFF'};
 header.format.wrapText=true;header.format.rowHeight=35;
 header.format.horizontalAlignment='center';
 for(let j=0;j<cols;j++){
   const c=p.columns[j];const r=sh.getRangeByIndexes(4,j,rows,1);
   if(c==='PSA_Spec_ID')r.setNumberFormat('@');
   else if(/(_date|_start|_end)$/.test(c))r.setNumberFormat('yyyy-mm-dd');
   else if(['n','cards','dates','nonmissing_records','df_cluster','cluster1_groups'].includes(c)||c.endsWith('_n')||c.endsWith('_rows'))r.setNumberFormat('#,##0');
   else if(c.startsWith('p_'))r.setNumberFormat('0.000E+00');
   else if(values.some(row=>typeof row[j]==='number'))r.setNumberFormat('#,##0.000');
   if(['term','outcome','series','variable','variant'].includes(c))sh.getRangeByIndexes(3,j,rows+1,1).format.columnWidth=27;
   if(c==='Card_Title')sh.getRangeByIndexes(3,j,rows+1,1).format.columnWidth=52;
   if(c==='definition')sh.getRangeByIndexes(3,j,rows+1,1).format.columnWidth=30;
 }
 sh.freezePanes.freezeRows(4);if(cols>10)sh.freezePanes.freezeColumns(2);
 sh.tables.add(`A4:${col(cols-1)}${rows+4}`,true,'Table'+Object.keys(pack).indexOf(name));
}
summary.showGridLines=false;summary.tabColor='#214C67';
summary.getRange('A1:H25').format.font={name:'Arial',size:11};
summary.getRange('A1:H25').format.rowHeight=24;
summary.getRange('A2').values=[['포켓몬 200장 실증분석']];summary.getRange('A2').format.font={name:'Arial',size:15,bold:true,color:'#183F57'};
summary.getRange('A4:F8').values=[
 ['관측 범위','값',null,null,null,null],
 ['전체 카드',200,null,null,null,null],
 ['가격·POP 동일 날짜',72992,null,null,null,null],
 ['6개 변수 공통 관측치',72846,null,null,null,null],
 ['하루 변화 모형 카드',195,null,null,null,null]
];
summary.getRange('A10:F10').values=[['주요 관계','계수','Holm p','10% POP 증가 환산','단위','해석']];
const p=pack['주회귀'];
const index=(model,term)=>p.data.findIndex(r=>r[p.columns.indexOf('model')]===model&&r[p.columns.indexOf('term')]===term)+5;
for(const [j,model,label] of [[0,'L9','PSA 9/Raw 수준'],[1,'L10','PSA 10/Raw 수준'],[2,'V10','PSA 10 변동성']]){
 const row=11+j,sourceRow=index(model,'log_total_pop');
 summary.getRange(`A${row}`).values=[[label]];
 summary.getRange(`B${row}`).formulas=[[`='주회귀'!${col(p.columns.indexOf('coefficient'))}${sourceRow}`]];
 summary.getRange(`C${row}`).formulas=[[`='주회귀'!${col(p.columns.indexOf('p_holm_main'))}${sourceRow}`]];
 summary.getRange(`D${row}`).formulas=[[model==='V10'?`=B${row}*LN(1.1)`:`=100*(EXP(B${row}*LN(1.1))-1)`]];
 summary.getRange(`E${row}`).values=[[model==='V10'?'변동성 %p':'가격비율 %']];
 summary.getRange(`F${row}`).values=[['음의 연관성']];
}
summary.getRange('A16').values=[['하루 POP 변화와 프리미엄 변화의 관계는 유의하지 않았습니다.']];
summary.getRange('A18').values=[['날짜를 임의로 맞추거나 새 날짜를 생성하지 않았습니다.']];
summary.getRange('A20').values=[['원본 가격 곡선의 평탄함과 역인과 가능성 때문에 인과효과로 해석할 수 없습니다.']];
summary.getRange('A22').values=[['원본 위치: @DESKTOP@/PokeDATA_200_History_2026-11-13']];
summary.getRange('A23').values=[['상세 모형·정의·한계·문헌은 함께 저장된 한국어 보고서에 있습니다.']];
summary.getRange('A4:B4').format.fill='#214C67';summary.getRange('A4:B4').format.font={color:'#FFFFFF',bold:true,name:'Arial',size:11};
summary.getRange('A10:F10').format.fill='#214C67';summary.getRange('A10:F10').format.font={color:'#FFFFFF',bold:true,name:'Arial',size:11};
summary.getRange('A1:A25').format.columnWidth=31;summary.getRange('B1:C25').format.columnWidth=17;summary.getRange('D1:D25').format.columnWidth=24;summary.getRange('E1:E25').format.columnWidth=19;summary.getRange('F1:F25').format.columnWidth=22;
summary.getRange('B5:B8').setNumberFormat('#,##0');summary.getRange('B11:B13').setNumberFormat('0.000');summary.getRange('C11:C13').setNumberFormat('0.000E+00');summary.getRange('D11:D13').setNumberFormat('0.000');
wb.recalculate();
await fs.mkdir(path.join(root,'work/empirical_previews'),{recursive:true});
for(const name of ['요약',...Object.keys(pack)]){
 const range=name==='요약'?'A1:F24':(name==='관측기간'?'A1:G10':name==='카드별기간'?'A1:H10':'A1:G10');
 const png=await wb.render({sheetName:name,range,scale:1,format:'png'});
 await fs.writeFile(path.join(root,`work/empirical_previews/${name}.png`),new Uint8Array(await png.arrayBuffer()));
}
const summaryInspect=await wb.inspect({kind:'table',range:'요약!A10:F13',include:'values,formulas',tableMaxRows:5,tableMaxCols:6,maxChars:2500});
console.log(summaryInspect.ndjson);
console.log((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#SPILL!',options:{useRegex:true,maxResults:20},summary:'Formula errors'})).ndjson);
const xlsx=await SpreadsheetFile.exportXlsx(wb);await xlsx.save(path.join(out,'분석결과.xlsx'));
console.log('Workbook saved');
