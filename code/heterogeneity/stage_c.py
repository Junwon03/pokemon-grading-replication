"""Assemble the byte-matching public parts of the sealed C working directory."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]

def sha(path):
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',type=Path,required=True)
    a=cli.parse_args()
    lock=ROOT/'validation/c_freeze.json'
    config=json.loads(lock.read_text())
    code=ROOT/'code/heterogeneity/c_final/analyze.py'
    protocol=ROOT/'protocols/heterogeneity/c_final/C_Analysis_Protocol_Frozen.md'
    assert sha(code)==config['analysis_code_sha256']
    assert sha(protocol)==config['protocol_sha256']
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/'code').mkdir()
    for path,dest in [(code,'code/analyze.py'),(protocol,protocol.name),(lock,'C_Analysis_Freeze.json')]:
        shutil.copyfile(path,a.out/dest)
    print('Staged sealed public files. Obtain authorized inputs in all 17 original roles before analysis.')

if __name__=='__main__':
    main()
