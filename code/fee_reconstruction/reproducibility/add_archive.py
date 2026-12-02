from capture import capture,OUT
import json,time
for source,prefix in [('S019','C'),('S020','D'),('S021','E')]:
 rows=json.loads((OUT/'evidence'/source/'original.json').read_text())[1:]
 if prefix=='E':rows=rows[:1]
 for i,r in enumerate(rows):
  sid=f'{prefix}{i+1:03d}'
  if (OUT/'evidence'/sid/'capture.json').exists():continue
  capture(sid,f'https://web.archive.org/web/{r[1]}id_/{r[2]}')
  m=json.loads((OUT/'evidence'/sid/'capture.json').read_text())
  if '429' in m.get('error','') or '403' in m.get('error',''):raise SystemExit('STOP_ACCESS_LIMIT')
  time.sleep(2)
