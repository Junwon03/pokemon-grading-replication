import fs from 'node:fs/promises';
import path from 'node:path';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const out=process.env.POKEMON_COST_OUTPUT_DIR??'@DESKTOP@/Pokemon_Cost_Floor_Analysis_2026-11-14';
const data=JSON.parse(await fs.readFile(path.join(out,'reproducibility/workbook_data.json'),'utf8'));
const previews=path.join(process.cwd(),'work/cost_floor/previews');await fs.mkdir(previews,{recursive:true});
const labels={benchmark:'비용 구간 기준',service:'공식 서비스',service_offer_id:'서비스·행사 ID',offer_name:'공식 행사명',grade:'PSA 등급',weight:'가중치',n_card_months:'카드·월 관측 수',cards:'카드 수',fraction_CCR_le1:'CCR≤1 비율',CCR_median:'CCR 중위수',Margin_median:'Margin 중위 (USD)',dollar_premium_median:'달러 프리미엄 중위',first_date:'첫 관측일',last_date:'마지막 관측일',comparison_status:'비교 자격 상태',group:'카드 집단',dollar_premium_mean:'달러 프리미엄 평균',dollar_premium_p25:'달러 프리미엄 25%',dollar_premium_p75:'달러 프리미엄 75%',fraction_negative:'음수 프리미엄 비율',month:'달력 월',spells:'연속 관측 구간 수',median_observed_months:'연속 관측 월 수 중위',max_observed_months:'연속 관측 월 수 최대',left_censored_fraction:'시작 미확인 비율',right_censored_fraction:'끝 미확인 비율',horizon_months:'후속 개월',outcome:'후속 결과변수',model:'모형',variant:'분석·강건성 조건',term:'설명변수',coefficient:'회귀계수',cluster_se:'이중 군집 SE',ci95_low:'95% CI 하한',ci95_high:'95% CI 상한',p_value:'원 p값',p_holm:'Holm p값',n:'관측 수',months:'월 군집 수',date_first:'분석 시작일',date_last:'분석 종료일',r2_within:'Within R²',holm_family:'다중검정 가족',negative_cluster_variance:'음의 군집 분산',model_id:'모형 ID',status:'추정 상태',reason:'미추정 사유',dropped_controls:'흡수·중복 통제변수',dollar_r2_within:'Premium 모형 R²',joint_r2_within:'Premium+CCR R²',additional_within_r2:'추가 Within R²',interpretation:'해석 범위',dollar_model_id:'Premium 모형 ID',margin_model_id:'Margin 모형 ID',fitted_standardized_max_abs_error:'표준화 적합값 최대 차이',r2_abs_error:'Within R² 차이',fee_month_FE_identity:'월 FE 항등식 확인'};
const outcomeLabels={return:'등급 가격 로그수익률 (%)',total_growth:'Total POP 증가율 (%)',decline:'가격 하락 여부 (0/1)',downside:'가격 하락폭 (%)',premium_change:'달러 프리미엄 변화',delta_total_pop:'Total POP 증가량',delta_psa_9_pop:'PSA 9 POP 증가량',delta_psa_10_pop:'PSA 10 POP 증가량'};
const variantLabels={base:'기본',card_trends:'카드별 선형 시간 추세',card_equal:'카드 동일 가중',General:'일반 카드',Promo:'프로모',EN:'영어 카드',JP:'일본어 카드',past_price_updates:'과거 1개월 가격 변경',past_and_endpoint_updates:'과거·후속 종점 가격 변경',day15_anchor:'매월 15일 앵커'};
labels.official_fee_usd='공식 수수료 (USD)';
labels.offer_type='정규·행사 구분';
const notes={
 '요금수준별':['공식 서비스·할인별 요금 수준을 모두 비교했습니다. 유리한 구간만 선택하지 않았습니다.','구간별 관측 수·조건부 자격·기간 차이를 함께 확인해야 합니다.'],
 '서비스요약':['조건부 비교입니다. 실제 회원·주문 수량·감정 후 가액은 미관측입니다.','미확인/중단/자격 범위 밖은 기본 비율에서 제외. 같은 카드·월을 서비스별로 독립 추정합니다.'],
 '등급프리미엄':['서비스 중복 없이 원래 카드×등급×월을 한 번씩 집계했습니다. 단위 USD.','가격은 실제 월말 관측값. 음수 프리미엄 유지. 비용 및 가액 상한 선택을 적용하기 전입니다.'],
 '집단비교':['일반/프로모·EN/JP를 각각 비교합니다. 실제 미국 제출 경로를 언어로 추정하지 않았습니다.','관측치 가중과 카드 동일 가중 결과는 별도입니다. 서비스·집단별 표본과 기간이 다릅니다.'],
 '월별충당':['실제 월말 가격과 당시 비용 근거가 함께 있는 관측만 사용했습니다.','빈 달의 비율·가격·수수료를 임의로 만들지 않았습니다.'],
 '연속관측':['지속은 연속 월말 관측 횟수입니다. 월내 매일 같은 상태였다는 뜻은 아닙니다.','중간 달 결측·부적격·중단은 구간을 끊습니다. 시작·끝 검열을 별도 표시했습니다.'],
 '할인요약':['확인된 카드 감정 할인 전체. 시작일 미확인은 Strict 연속 구간으로 만들지 않았습니다.','특정 카드 범주·출시연도 조건이 미확인/부적격이면 기본 비교에서 제외했습니다.'],
 '주결과':['Strict · 카드+월 FE · 과거 가격·POP 통제. CI는 개별 95%, 유의성은 Holm p로 판단.','CCR는 실제 기대수익이 아닙니다. 전체 계수·단위·모형 정의는 CSV와 Analysis_Protocol.md 참조.'],
 '보조모형':['가격 하락 여부·폭, POP 증가량, ΔCCR, Dollar/Margin, Joint 및 기준 1 분절 모형.','Margin은 월 FE 아래 Premium과 대수적으로 같아 독립 검정으로 세지 않았습니다.'],
 '강건성':['추세·가중·집단·갱신·15일·요금 구간과 Sensitivity 비용 기준을 모두 보존했습니다.','같은 기준의 여러 검정을 하나의 강건성 가족으로 Holm 보정했습니다.'],
 '추정표본':['모형별 실제 행·카드·월 수와 미추정 사유를 모두 기록했습니다.','미추정은 0 효과가 아닙니다. 카드별 참여 수는 Data_Coverage.csv에서 확인할 수 있습니다.'],
 '추가설명력':['동일 표본의 Dollar Premium 모형과 Premium+CCR 모형 Within R² 비교.','CCR 추가 설명력은 월별 가격차 스케일 변경과 구분되는 독립 인과 비용효과가 아닙니다.'],
 '항등식검증':['Margin=Premium−서비스별 월 공통 수수료. 월 FE 제거 후 같은 정보를 가집니다.','차이는 수치 오차입니다. 별도의 생산비용 효과로 해석하지 않습니다.'],
};
const letter=n=>{let s='';for(let k=n+1;k>0;k=Math.floor((k-1)/26))s=String.fromCharCode(65+(k-1)%26)+s;return s;};
const inspections=[];
for(const [kind,file,title] of [['cost','Cost_Coverage_Summary.xlsx','공식 PSA 수수료 충당 분석'],['regression','Regression_Results.xlsx','가격 하방·후속 POP 회귀 결과']]){
 if(process.env.WORKBOOK_KIND && process.env.WORKBOOK_KIND!==kind)continue;
 const wb=Workbook.create();
 for(const [name,p] of Object.entries(data[kind])){
  const sh=wb.worksheets.add(name);sh.showGridLines=false;
  sh.getRange('A1').values=[[title+' · '+name]];sh.getRange('A1').format.font={name:'Arial',size:15,bold:true,color:'#234654'};sh.getRange('A1').format.rowHeight=30;
  (notes[name]??[]).forEach((s,i)=>{sh.getRange(`A${i+2}`).values=[[s]];sh.getRange(`A${i+2}`).format.font={name:'Arial',size:10,color:'#586570'};});
  if(name===Object.keys(data[kind])[0]){sh.getRange('A4').values=[['출처: PokeDATA_200_History_2026-11-13 / PSA_Historical_Grading_Fees_2022_2026; 적용 근거 URL: reproducibility/PSA_Source_Crosswalk.csv']];sh.getRange('A4').format.font={name:'Arial',size:9,color:'#586570'};}
  const cols=p.columns,rows=p.data.map(row=>row.map((v,j)=>{
   if(v===null||v===undefined)return null;const c=cols[j];
   if(['first_date','last_date','date_first','date_last'].includes(c)&&/^\d{4}-\d{2}-\d{2}/.test(String(v)))return new Date(String(v).slice(0,10)+'T00:00:00Z');
   if(c==='outcome')return outcomeLabels[v]??v;if(c==='variant')return variantLabels[v]??v;
   if(c==='weight')return v==='observation'?'관측치 동일 가중':'카드 동일 가중';
   if(c==='group')return {All:'전체',General:'일반',Promo:'프로모',EN:'EN',JP:'JP'}[v]??v;
   if(typeof v==='boolean')return v?'yes':'no';return v;
  }));
  if(!rows.length){sh.getRange('A5').values=[['추정 가능한 관측 없음. 모형별 사유 참조.']];continue;}
  sh.getRangeByIndexes(4,0,1,cols.length).values=[cols.map(c=>labels[c]??c)];
  sh.getRangeByIndexes(5,0,rows.length,cols.length).values=rows;
  const all=sh.getRangeByIndexes(4,0,rows.length+1,cols.length);all.format.font={name:'Arial',size:10};all.format.columnWidth=18;all.format.rowHeight=36;all.format.verticalAlignment='center';all.format.wrapText=true;
  const h=sh.getRangeByIndexes(4,0,1,cols.length);h.format.fill='#234654';h.format.font={name:'Arial',size:10,bold:true,color:'#FFFFFF'};h.format.rowHeight=42;h.format.horizontalAlignment='center';
  for(let j=0;j<cols.length;j++){
   const c=cols[j],r=sh.getRangeByIndexes(5,j,rows.length,1),full=sh.getRangeByIndexes(4,j,rows.length+1,1);
   if(['n','n_card_months','cards','months','spells','horizon_months','median_observed_months','max_observed_months'].includes(c)){r.setNumberFormat('#,##0');full.format.columnWidth=14;}
   else if(c.includes('fraction_')||c.endsWith('_fraction'))r.setNumberFormat('0.0%');
   else if(['p_value','p_holm'].includes(c)||c.includes('error')||c.includes('max_abs'))r.setNumberFormat('0.000E+00');
   else if(c.toLowerCase().includes('r2'))r.setNumberFormat('0.000000');
   else if(['first_date','last_date','date_first','date_last'].includes(c)){r.setNumberFormat('yyyy-mm-dd');full.format.columnWidth=16;}
   else if(rows.some(row=>typeof row[j]==='number'))r.setNumberFormat('#,##0.000');
   if(c==='service')full.format.columnWidth=24;
   if(['outcome','model','term','variant','comparison_status','holm_family','status'].includes(c))full.format.columnWidth=30;
   if(['reason','interpretation','dropped_controls'].includes(c))full.format.columnWidth=76;
   if(c==='offer_name')full.format.columnWidth=48;
   if(['grade'].includes(c))full.format.columnWidth=10;
   if(c==='weight')full.format.columnWidth=22;
  }
  sh.tables.add(`A5:${letter(cols.length-1)}${rows.length+5}`,true,'Research_'+Object.keys(data[kind]).indexOf(name));
  sh.freezePanes.freezeRows(5);sh.freezePanes.freezeColumns(2);
 }
 wb.recalculate();
 const first=Object.keys(data[kind])[0];
 inspections.push((await wb.inspect({kind:'table',range:`${first}!A5:K10`,include:'values',tableMaxRows:6,tableMaxCols:11,maxChars:1300})).ndjson);
 inspections.push((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#SPILL!',options:{useRegex:true,maxResults:10},maxChars:500})).ndjson);
 for(const name of Object.keys(data[kind])){
  if(process.env.RENDER_SHEETS && !process.env.RENDER_SHEETS.split(',').includes(name))continue;
  const blob=await wb.render({sheetName:name,range:'A1:J11',scale:1,format:'png'});
  await fs.writeFile(path.join(previews,kind+'_'+name+'.png'),new Uint8Array(await blob.arrayBuffer()));
 }
 const x=await SpreadsheetFile.exportXlsx(wb);await x.save(path.join(out,file));console.log('Saved '+file);
}
await fs.writeFile(path.join(out,'reproducibility/workbook_inspections'+(process.env.WORKBOOK_KIND?'_'+process.env.WORKBOOK_KIND:'')+'.ndjson'),inspections.join('\n'));
