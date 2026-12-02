from capture import capture,OUT
import json,time
rows=json.loads((OUT/'evidence/S006/original.json').read_text())[1:]
for i,r in enumerate(rows):
 sid=f'A{i+1:03d}'; timestamp=r[1];dest=OUT/'evidence'/sid
 if (dest/'capture.json').exists():continue
 capture(sid,f'https://web.archive.org/web/{timestamp}id_/https://www.psacard.com/services/tradingcardgrading')
 meta=json.loads((dest/'capture.json').read_text())
 if '429' in meta.get('error',''):print('STOP_RATE_LIMIT');break
 time.sleep(1)
