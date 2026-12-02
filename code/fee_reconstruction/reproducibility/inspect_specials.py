from pathlib import Path
import re,json
P=Path('@DESKTOP@/PSA_Historical_Grading_Fees_2022_2026/evidence')
for d in sorted(P.glob('B*')):
 f=d/'page_text.txt'
 if not f.exists():continue
 t=f.read_text();lines=t.splitlines();out=[]
 for i,l in enumerate(lines):
  if re.match(r'^\$[\d,]',l):out.append(' | '.join(lines[max(0,i-1):i+3]))
 print(d.name,'; '.join(out))
