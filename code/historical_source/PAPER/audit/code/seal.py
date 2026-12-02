from pathlib import Path
import csv,hashlib,shutil
O=Path('@DESKTOP@/Pokemon_Paper_Preparation_2026-11-15')
shutil.copy2(__file__,O/'audit/code/seal.py')
rows=[]
for p in sorted(O.rglob('*')):
 if p.is_file() and p.name!='output_manifest.csv':
  rows.append(dict(file=str(p.relative_to(O)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
with (O/'audit/output_manifest.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=['file','bytes','sha256']);w.writeheader();w.writerows(rows)
print('Final files sealed',len(rows))
