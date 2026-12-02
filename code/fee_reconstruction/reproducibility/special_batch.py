from capture import capture,OUT
import json,time
rows=json.loads((OUT/'evidence/S016/original.json').read_text())[1:]
for i,r in enumerate(rows):
 sid=f'B{i+1:03d}'
 if (OUT/'evidence'/sid/'capture.json').exists():continue
 capture(sid,f'https://web.archive.org/web/{r[1]}id_/https://www.psacard.com/specials')
 m=json.loads((OUT/'evidence'/sid/'capture.json').read_text())
 if '429' in m.get('error','') or '403' in m.get('error',''):print('STOP_ACCESS_LIMIT');break
 time.sleep(2)
