import sys
from state import record,readcsv
row=sys.argv[1];reason=sys.argv[2];query=sys.argv[3]
c=next(c for c in readcsv('source_cards.csv') if c['request_row']==row)
record(dict(work_id=c['work_id'],status='NOT_FOUND',evidence=reason,uncertainty='Exact PokeDATA detail not found within documented search scope; absence is not proof that the card does not exist. No replacement used.',search_query=query,image_check='No exact candidate page found'))
print(row,'NOT_FOUND')
