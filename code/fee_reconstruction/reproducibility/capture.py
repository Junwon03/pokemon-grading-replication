from pathlib import Path
import urllib.request, urllib.error, json, hashlib, sys
from html.parser import HTMLParser
from datetime import datetime,timezone

OUT=Path('@DESKTOP@/PSA_Historical_Grading_Fees_2022_2026')
for d in ['evidence','reproducibility']:(OUT/d).mkdir(parents=True,exist_ok=True)
class Text(HTMLParser):
    def __init__(self):super().__init__();self.skip=0;self.parts=[];self.links=[];self.current=None
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if t in ['script','style','noscript']:self.skip+=1
        if t in ['p','div','h1','h2','h3','h4','li','tr','br']:self.parts.append('\n')
        if t=='a' and a.get('href'):self.current={'url':a['href'],'text':''}
        if t=='img' and a.get('src'):self.links.append({'url':a['src'],'text':a.get('alt',''),'type':'image'})
    def handle_endtag(self,t):
        if t in ['script','style','noscript']:self.skip=max(0,self.skip-1)
        if t=='a' and self.current:self.links.append(self.current);self.current=None
    def handle_data(self,s):
        if not self.skip:
            if s.strip():self.parts.append(s.strip()+' ')
            if self.current:self.current['text']+=s
def capture(sid,url):
    dest=OUT/'evidence'/sid;dest.mkdir(exist_ok=True)
    info={'source_id':sid,'requested_url':url,'retrieved_utc':datetime.now(timezone.utc).isoformat()}
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'PSA-historical-fees-research/1.0'})
        with urllib.request.urlopen(req,timeout=35) as r:
            body=r.read();info.update(status=r.status,final_url=r.url,content_type=r.headers.get('Content-Type',''),bytes=len(body),sha256=hashlib.sha256(body).hexdigest())
        ext='.html' if b'<html' in body[:5000].lower() or 'html' in info['content_type'] else '.json' if 'json' in info['content_type'] else '.bin'
        (dest/('original'+ext)).write_bytes(body)
        if ext=='.html':
            p=Text();p.feed(body.decode('utf-8',errors='replace'))
            text='\n'.join(s.strip() for s in ''.join(p.parts).splitlines() if s.strip())
            (dest/'page_text.txt').write_text(text,encoding='utf-8')
            (dest/'links.json').write_text(json.dumps(p.links,ensure_ascii=False,indent=2))
    except Exception as e:info.update(status='unavailable',error=str(e))
    (dest/'capture.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
    print(json.dumps(info,ensure_ascii=False),flush=True)
if __name__=='__main__':capture(sys.argv[1],sys.argv[2])
