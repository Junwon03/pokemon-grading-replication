import fs from 'node:fs/promises';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import {Workbook} from '@oai/artifact-tool';
const out = new URL('../outputs/', import.meta.url);
const raw = await fs.readFile(new URL('jolteon_population_raw.json', out));
const data = JSON.parse(raw);
const records = data.pop_data.map(r => {
  assert.deepEqual(Object.keys(r).sort(), ['date','grade','pop']);
  assert(Number.isFinite(r.grade) && Number.isInteger(r.pop) && r.pop >= 0);
  return {date:new Date(r.date).toISOString(),grade:r.grade,pop:r.pop};
}).sort((a,b)=>a.grade-b.grade||a.date.localeCompare(b.date));
const keys = records.map(r=>`${r.grade}/${r.date}`);
assert.equal(new Set(keys).size,records.length);
const dates=records.map(r=>r.date).sort();
const current={1:37,2:22,3:51,4:217,5:561,6:804,7:983,8:1306,9:1039,10:137};
const summary=[...new Set(records.map(r=>r.grade))].map(grade=>{
  const rows=records.filter(r=>r.grade===grade);
  if(current[grade]!==undefined) assert.equal(rows.at(-1).pop,current[grade]);
  return [grade,rows.length,rows[0].date,rows.at(-1).date,rows.at(-1).pop,rows.filter((r,i)=>i>0&&r.pop<rows[i-1].pop).length];
});
const wb=Workbook.create();
const history=wb.worksheets.add('History');
const historyValues=[['date_utc','grade','pop'],...records.map(r=>[r.date,r.grade,r.pop])];
history.getRange(`A1:C${historyValues.length}`).values=historyValues;
const stats=wb.worksheets.add('Grade summary');
const summaryValues=[['grade','record_count','first_observed_utc','last_observed_utc','latest_pop','decrease_count'],...summary];
stats.getRange(`A1:F${summaryValues.length}`).values=summaryValues;
wb.recalculate();
// CSV preserves ISO UTC timestamps and numeric values, without interpolation or aggregation.
const csv=matrix=>matrix.map(row=>row.map(v=>/[",\r\n]/.test(String(v))?'"'+String(v).replaceAll('"','""')+'"':String(v)).join(',')).join('\r\n')+'\r\n';
for(const [name,sheet,expected] of [['jolteon_population.csv',history,historyValues],['jolteon_grade_summary.csv',stats,summaryValues]]){
  const values=sheet.getUsedRange().values.map(row=>row.map(v=>v instanceof Date?v.toISOString():v));
  assert.deepEqual(values,expected);
  await fs.writeFile(new URL(name,out),csv(values));
  assert.equal((await fs.readFile(new URL(name,out),'utf8')).trim().split('\n').length,expected.length);
}
const years=Object.fromEntries([2022,2023,2024,2025,2026].map(y=>[y,records.filter(r=>r.date.startsWith(String(y))).length]));
const report={card:'Jolteon Holo',set:'Jungle 1st Edition',number:'4/64',source_url:'https://www.pokedata.io/card/Jungle+1st+Edition/Jolteon+Holo+4',captured_date_kst:'2026-10-30',method:'CDP Network.getResponseBody on the normal card-page /api/population HTTP 200 response. No replay or direct API requests.',response_keys:Object.keys(data),page:data.page,record_count:records.length,grade_count:summary.length,first_observed_utc:dates[0],last_observed_utc:dates.at(-1),records_by_year:years,duplicate_grade_timestamp_count:0,integer_grades_matching_page_population:10,decrease_count:summary.reduce((s,r)=>s+r[5],0),sha256:crypto.createHash('sha256').update(raw).digest('hex'),limitations:['Only the response loaded by this card page was captured. No additional population response was observed after opening History and selecting All Time. page=0 alone does not establish a server-wide pagination contract.','Observations are irregular and each grade has its own final timestamp. No daily filling, forward filling, or cumulative summation was applied.','Population is a snapshot count and contains decreases; original decreases are retained.','The graph was visible with All Time selected; narrow-viewport axis labels only showed Jan 01. The 2022–2026 years are verified from its JSON data.','Half grades are present in JSON but not independently reconciled to the page summary, which shows integer grades.']};
await fs.writeFile(new URL('validation.json',out),JSON.stringify(report,null,2)+'\n');
await fs.writeFile(new URL('report.md',out),`# Jolteon Holo 4/64 추출 시험\n\n대상: Jungle 1st Edition, Jolteon Holo #4/64.\n\n출처: ${report.source_url}\n\n일반 카드 페이지가 불러온 HTTP 200 응답 본문을 CDP로 저장했다. 별도 API 재요청, 인증 정보 저장, 접근 제한 우회, 다른 카드 수집은 하지 않았다.\n\n- 원본 구조: page=0, pop_data 배열(date, grade, pop).\n- 기록: ${records.length}개, ${summary.length}개 등급.\n- 최초: ${dates[0]}\n- 마지막: ${dates.at(-1)}\n- 연도별 기록: ${JSON.stringify(years)}\n- 날짜·등급 중복 없음. 비정상 날짜 및 음수/비정수 POP 없음.\n- 정수 등급 10개의 최종값 모두 카드 페이지 현재 Population과 일치.\n- 원본에 POP 감소 ${report.decrease_count}건 존재하며 그대로 보존.\n\nCSV의 date_utc는 UTC ISO 8601, grade는 PSA 등급, pop은 해당 시점 누적 Population이다. 각 등급·날짜 순서로 정렬했다. 누적값을 다시 합산하지 않았으며 빈 날짜를 채우지 않았다. 반 등급을 포함한 최종값과 개별 최초·마지막 날짜는 jolteon_grade_summary.csv에 있다.\n\nAll Time 그래프를 열어 표시를 확인했다. 좁은 브라우저의 축은 Jan 01만 표시했으며, 2022–2026 연도 범위는 대응 JSON에서 검증했다. 관측 마지막 날짜는 등급마다 다르므로 전체 마지막 날짜를 모든 등급에 적용하지 않는다. page=0만으로 추가 서버 페이지의 부재를 단정하지 않는다. 정상 UI에서 추가 population 응답은 관측되지 않았다.\n\n원본 SHA-256: ${report.sha256}\n`);
console.log(JSON.stringify(report,null,2));
