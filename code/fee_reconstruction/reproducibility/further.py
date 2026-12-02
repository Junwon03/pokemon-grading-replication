from capture import capture
import time
items=[('S019','https://web.archive.org/cdx/search/cdx?url=www.psacard.com/pricing&output=json&filter=statuscode:200&from=20220101&to=20231231&collapse=timestamp:6'),('S020','https://web.archive.org/cdx/search/cdx?url=www.psacard.com/termsandconditions&output=json&filter=statuscode:200&from=20220101&to=20261031&collapse=timestamp:4'),('S021','https://web.archive.org/cdx/search/cdx?url=www.psacard.com/info/submission-delays&output=json&filter=statuscode:200&from=20250901&to=20250930'),('S022','https://x.com/PSAcard/status/1909229683658621170'),('S023','https://www.sportscollectorsdaily.com/psa-hikes-turnaround-times-and-prices-as-grading-demand-continues/'),('S024','https://blog.psacard.com/2022/05/10/psas-economy-service-level-is-now-open-to-all-collectors-club-members/'),('S025','https://blog.psacard.com/2022/06/09/psa-opens-value-service-level/')]
for sid,url in items:
 capture(sid,url);time.sleep(2)
