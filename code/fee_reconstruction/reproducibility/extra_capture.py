from capture import capture
import time
items=[('S012','https://www.psacard.com/termsandconditions'),('S013','https://www.psacard.com/support/faq'),('S014','https://www.psacard.com/articles/articleview/10675/public/locales'),('S015','https://images.ctfassets.net/l40e281thfxr/1cxryYDMPprmtBDVtZdak9/f7016760170b0b404f9dd54ffc945bbb/Trading_Card_Authentication_and_Grading.png'),('S016','https://web.archive.org/cdx/search/cdx?url=www.psacard.com/specials&output=json&filter=statuscode:200&from=20220101&to=20261031&collapse=timestamp:6'),('S017','https://web.archive.org/cdx/search/cdx?url=www.psacard.com/info/submission-delays&output=json&filter=statuscode:200&from=20250401&to=20261031&collapse=timestamp:6')]
for sid,url in items:
 capture(sid,url);time.sleep(1)
