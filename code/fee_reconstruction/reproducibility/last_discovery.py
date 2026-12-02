from capture import capture
import time
items=[('S026','https://web.archive.org/cdx/search/cdx?url=www.psacard.com/info/submission-delays&output=json&filter=statuscode:200&from=20250401&to=20250430'),('S027','https://web.archive.org/cdx/search/cdx?url=www.psacard.com/pricing&output=json&filter=statuscode:200&from=20240101&to=20240930&collapse=timestamp:6')]
for s,u in items:capture(s,u);time.sleep(2)
