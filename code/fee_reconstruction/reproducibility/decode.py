from capture import Text,OUT
import gzip,json,hashlib
for d in (OUT/'evidence').iterdir():
 p=d/'original.html'
 if not p.exists():continue
 b=p.read_bytes()
 if b[:2]==b'\x1f\x8b':
  b=gzip.decompress(b);(d/'decoded.html').write_bytes(b)
  (d/'decode.json').write_text(json.dumps({'operation':'gzip decompression only; original preserved','decoded_sha256':hashlib.sha256(b).hexdigest()}))
 t=Text();t.feed(b.decode('utf-8',errors='replace'))
 (d/'page_text.txt').write_text('\n'.join(s.strip() for s in ''.join(t.parts).splitlines() if s.strip()))
 (d/'links.json').write_text(json.dumps(t.links,ensure_ascii=False,indent=2))
