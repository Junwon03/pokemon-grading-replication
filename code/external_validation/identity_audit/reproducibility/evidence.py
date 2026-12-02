"""Whitelisted public browser observations; no account/session/credential fields."""
from prepare import *
import re

# Rows transcribed from the browser DOM whitelist. Fields are independently
# reconciled to the still-live browser evidence by a deterministic fingerprint.
# id, sid, O official/P PokeDATA/C CollectHolo, purpose, UTC, shown spec, grade9, grade10, cert number
ROWS=[
[1,'JP-007','C','target_first_edition','13:04:32.055',None,103,120,None],
[2,'JP-002','O','target_first_edition','13:04:32.294','2121721',128,128,'45231476'],
[3,'JP-007','C','candidate_variant_2347537_edition_not_officially_verified','13:04:52.003','2347537',43,35,None],
[4,'JP-003','O','target_first_edition','13:04:52.207','2121723',150,101,'63190059'],
[5,'JP-008','P','target_first_edition','13:05:34.575',None,4,7,None],
[6,'JP-006','O','target_first_edition','13:06:00.335','2133479',92,44,'123856819'],
[7,'JP-007','P','target_first_edition','13:06:01.415',None,43,35,None],
[8,'JP-033','O','target_original_starter_set','13:07:23.869','3253982',864,7661,'46739406'],
[9,'JP-004','P','target_first_edition','13:07:29.773',None,203,160,None],
[10,'EN-086','O','target_pokemon_x_van_gogh','13:08:13.802','9656727',57975,51001,'102444596'],
[11,'JP-051','O','target_art_rare','13:08:13.997','8422222',None,61004,'76264865'],
[12,'JP-005','P','target_first_edition','13:08:15.015',None,99,80,None],
[13,'JP-004','C','target_first_edition','13:08:37.176',None,310,221,None],
[14,'JP-086','O','target_yu_nagaba','13:08:37.712','5664444',7971,43336,'77148201'],
[15,'JP-056','O','target_art_rare','13:08:37.886','10648023',None,31812,'111013762'],
[16,'JP-001','P','target_first_edition','13:08:38.662',None,71,77,None],
[17,'JP-004','C','candidate_variant_2126089_edition_not_officially_verified','13:08:52.555','2126089',214,161,None],
[18,'EN-094','O','target_hidden_fates_etb','13:09:43.902','2840431',None,45276,'73161122'],
[19,'JP-080','O','target_vstar_universe','13:09:44.063','7922326',3525,36581,'119233443'],
[20,'JP-002','P','target_first_edition','13:09:44.863',None,72,104,None],
[21,'JP-001','C','target_first_edition','13:09:44.865',None,128,126,None],
[22,'JP-001','C','candidate_variant_2258428_edition_not_officially_verified','13:09:58.718','2258428',74,77,None],
[23,'JP-005','C','target_first_edition','13:10:37.603',None,134,127,None],
[24,'JP-001','O','target_first_edition','13:10:38.397','2121724',130,126,'142024073'],
[25,'JP-054','O','target_art_rare','13:10:38.615','8966939',8276,52587,'82809398'],
[26,'JP-003','P','target_first_edition','13:10:39.464',None,73,79,None],
[27,'JP-005','C','candidate_variant_2258429_edition_not_officially_verified','13:11:03.604','2258429',103,80,None],
[28,'JP-004','O','target_first_edition','13:12:10.602','2008962',None,221,'73170446'],
[29,'JP-005','O','target_first_edition','13:12:10.823','2122962',134,127,'94771267'],
[30,'JP-006','P','target_first_edition','13:12:11.321',None,46,46,None],
[31,'JP-008','C','candidate_unlimited_4890644','13:12:11.322','4890644',4,7,None],
[32,'JP-008','C','target_first_edition','13:12:30.646',None,31,66,None],
[33,'JP-007','O','target_first_edition','13:12:32.201','2133467',None,120,'74355719'],
[34,'JP-008','O','target_first_edition','13:12:32.457','1886342',None,66,'117421281'],
[35,'JP-033','P','target_original_starter_set','13:12:33.353',None,175,803,None],
[36,'JP-033','O','candidate_starter_set_2','13:12:48.266','4302255',None,822,'121431379'],
[37,'JP-033','O','separate_2022_special_deck_set','13:12:48.445','7888512',188,1364,'149221984'],
[38,'JP-033','C','target_original_starter_set','13:13:10.261','3253982',864,7658,None],
[39,'JP-033','C','candidate_starter_set_2_4302255','13:13:30.545','4302255',178,821,None],
]
CH_URLS={
'JP-007':'https://www.collectholo.com/jp/miracle-of-the-desert/46-aggron-ex',
'JP-004':'https://www.collectholo.com/jp/adv-expansion-pack/26-mewtwo-ex',
'JP-001':'https://www.collectholo.com/jp/adv-expansion-pack/36-chansey-ex',
'JP-005':'https://www.collectholo.com/jp/adv-expansion-pack/46-sneasel-ex',
'JP-008':'https://www.collectholo.com/jp/psycho-drive/5-shaymin-ex',
'JP-033':'https://www.collectholo.com/jp/charizard-vmax-starter-set/1-charizard-v'}
LABELS={
'3253982':'2020 POKEMON JAPANESE SWORD & SHIELD CHARIZARD VMAX STARTER SET #001 CHARIZARD V CHRZRD.VMAX STARTER SET',
'4302255':'2020 POKEMON JAPANESE SWORD & SHIELD CHARIZARD VMAX STARTER SET 2 #001 CHARIZARD V CHRZRD.VMAX STARTER SET 2',
'7888512':'2022 POKEMON JAPANESE CHARIZARD VSTAR VS RAYQUAZA VMAX SPECIAL DECK SET #001 CHARIZARD V CHARIZARD/RAYQUAZA SDS',
'9656727':'2023 POKEMON SVP EN-SCARLET & VIOLET BLACK STAR PROMOS #085 PIKACHU/GREY FELT HAT POKEMON X VAN GOGH',
'8422222':'2023 POKEMON JAPANESE SV1a-TRIPLET BEAT #080 MAGIKARP ART RARE',
'5664444':'2021 POKEMON JAPANESE S-P PROMO #208 PIKACHU YU NAGABA X PCG CAMPAIGN',
'10648023':'2024 POKEMON JAPANESE SV5a-CRIMSON HAZE #078 EEVEE ART RARE',
'2840431':'2019 POKEMON SUN & MOON BLACK STAR PROMOS #SM210 MLTRS/ZPDS/ARTCN.GX HIF ELITE TRAINER BOX-F.A.',
'7922326':'2022 POKEMON JAPANESE SWORD & SHIELD VSTAR UNIVERSE #221 FA/MEWTWO VSTAR VSTAR UNIVERSE',
'8966939':'2023 POKEMON JAPANESE SV2a-POKEMON CARD 151 #173 PIKACHU ART RARE'}
def fingerprint(rows):
 s=json.dumps(rows,ensure_ascii=False,separators=(',',':'));h=2166136261
 for b in s.encode('utf-8'):h=((h^b)*16777619)&0xffffffff
 return dict(rows=len(rows),fnv1a32=f'{h:08x}',utf8_bytes=len(s.encode()))
if __name__=='__main__':
 m=pd.read_csv(E/'Matched_Cards.csv',dtype=str).set_index('Sample_ID');f=pd.read_csv(L/'psa_spec_focus_review.csv',dtype=str)
 LABELS.update(dict(zip(f.psa_spec_id,f.official_psa_label)))
 rows=[];fp=[]
 for i,sid,kind,purpose,t,spec,p9,p10,cert in ROWS:
  url=f'https://www.psacard.com/cert/{cert}/psa' if kind=='O' else str(m.loc[sid,'PokeDATA_URL']) if kind=='P' else CH_URLS[sid]
  eid=f'LIVE-{i:03d}';at=f'2026-11-17T{t}Z'
  row=dict(evidence_id=eid,Sample_ID=sid,kind=kind,purpose=purpose,url=url,checked_at=at,spec_id_shown=spec,PSA9=p9,PSA10=p10,population_period='CURRENT_NOT_HISTORICAL',historical_population_verified=False)
  if kind=='O':row.update(official_label=LABELS[spec],official_spec_url=f'https://www.psacard.com/spec/psa/{spec}',source_status='LIVE_PUBLIC_OFFICIAL_CERT',provider_asof='not_disclosed_on_cert_page',edition='1st Edition' if '1ST' in LABELS[spec] else 'see_official_label')
  elif kind=='C':row.update(source_status='LIVE_PROVIDER_VARIANT_METADATA_NOT_OFFICIAL_PSA_PROOF',provider_asof='2026-11-16',edition='Unlimited Holofoil' if spec=='4890644' else '1st Edition Holofoil' if purpose=='target_first_edition' else 'Holofoil' if sid=='JP-033' else 'Variant; edition not officially verified',official_candidate_spec_url=f'https://www.psacard.com/spec/psa/{spec}' if spec else '')
  else:row.update(source_status='LIVE_POKEDATA_CARD_PAGE',spec_id_origin='NOT_EXPOSED_BY_POP_RESPONSE_OR_PAGE',provider_asof='last_history_event_is_not_fetch_time')
  rows.append(row);fp.append([eid,sid,kind,spec,p9,p10,at,url])
 save(pd.DataFrame(rows),'Official_and_Provider_Evidence.csv');dump(rows,'evidence/public_browser_observations.json');dump(fingerprint(fp),'reproducibility/browser_transfer_fingerprint.json')
 # Legacy proof is explicitly dated rather than recast as a fresh live check.
 legacy=pd.read_csv(E/'Matched_Cards.csv',dtype=str);save(legacy[['Sample_ID','PSA_Spec_ID','edition_basis','printing_evidence','official_psa_label','official_psa_cert_url','official_psa_spec_url','identity_evidence_file']],'evidence/Legacy_Identity_Evidence.csv')
 print(fingerprint(fp))
