"""Materialize historical script templates into an independent writable tree."""
import argparse
import json
from pathlib import Path
import re

TOKENS = re.compile(r'@(WORKSPACE|DESKTOP|MANUSCRIPT|RESEARCH|ARCHIVE|C_FINAL|RUNTIME|RESEARCH_HOME|CODEX_PROJECTS|TEMP_ARTIFACT)@')
CODE = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--map', type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--phase', default='.')
    parser.add_argument('--list-tokens', action='store_true')
    args = parser.parse_args()
    subtree = (CODE / args.phase).resolve()
    if not subtree.is_relative_to(CODE) or not subtree.is_dir():
        parser.error('--phase must name a directory under code/')
    files = sorted(p for p in subtree.rglob('*') if p.is_file() and p.suffix in {'.js','.mjs','.py'}
                   and p.name not in {'configure_paths.py','export_public_tables.py','stage_c.py'})
    templates = {p:p.read_text(encoding='utf-8') for p in files}
    keys = sorted({key for source in templates.values() for key in TOKENS.findall(source)})
    if args.list_tokens:
        print('\n'.join(keys))
        return
    if not args.map or not args.out:
        parser.error('--map and --out are required unless listing tokens')
    raw = json.loads(args.map.read_text())
    for key in keys:
        value = raw.get(key)
        if not isinstance(value,str) or not Path(value).is_absolute() or any(c in value for c in ('\n','\r','"',"'","\\")):
            parser.error(f'{key} must name a supported absolute path')
    args.out.mkdir(parents=True,exist_ok=False)
    for path,source in templates.items():
        result = TOKENS.sub(lambda match:raw[match.group(1)],source)
        dest = args.out/path.relative_to(subtree)
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(result,encoding='utf-8')

if __name__ == '__main__':
    main()
