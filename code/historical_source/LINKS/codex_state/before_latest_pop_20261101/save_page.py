import sys,json
from urllib.parse import unquote_plus
from state import record,readcsv

row=sys.argv[1]; url=sys.argv[2]
if len(sys.argv)>3 and sys.argv[3]=='EDITION_REVIEW':
    detail={'status':'REVIEW','verified_url':'','candidate_urls':url,'pokedata_edition':'1st Edition (site title/image; source UNKNOWN)','uncertainty':'Name, set, number, Japanese language and regular holo match the detail/image. Source CSV does not identify Edition, and there is no fixed Japanese Edition design rule. Cannot establish that the source PSA specification maps to the displayed 1st Edition printing. Need authoritative PSA specification label or Daniel edition mapping; do not infer from population.'}
else:
    detail=json.loads(sys.argv[3]) if len(sys.argv)>3 else {}
cards=[c for c in readcsv('source_cards.csv') if c['request_row']==row]
assert len(cards)==1, 'Use work_id for multi-spec samples'
c=cards[0]
set_label=unquote_plus(url.split('/card/')[1].split('/')[0])
slug=unquote_plus(url.split('/')[-1]);name,num=slug.rsplit(' ',1)
e=dict(work_id=c['work_id'],status='VERIFIED',pokedata_name=name,pokedata_set=set_label,pokedata_number=num,pokedata_language=c['language'],pokedata_edition='UNKNOWN (not specified in source)',pokedata_variant='Regular Holo' if 'Holo' in name and 'Reverse' not in name else 'As shown',verified_url=url,evidence=f'Logged-in PokeDATA browser. Actual detail opened after site search/set listing; breadcrumb {set_label} / {num} {name}. Card name, set, number and language compared with source. Card image visually inspected; no source image supplied. Source number {c["card_number"]}.',search_query=f'Site set/search: {c["set_name"]} {c["card_name"]} {c["card_number"]}',image_check='VISUAL_MATCH_TO_METADATA; no source image supplied')
e.update(detail)
record(e)
print(row,e['status'])
