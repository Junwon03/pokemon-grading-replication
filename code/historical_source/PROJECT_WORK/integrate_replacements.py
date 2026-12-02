import pathlib,csv,json,shutil,hashlib
base=pathlib.Path(__file__).parent/'collection200'
new=pathlib.Path(__file__).parent/'replacement_20261114'
archive=base/'03_revisions/2026-11-14/pre_replacement'
ids={'EN-059','JP-059','EN-089'}
assert not archive.exists(),'Revision already integrated; inspect before repeating.'
q=json.loads((new/'replacement_validation.json').read_text())
assert len(q)==3 and all(x['verified_complete'] and not x['missing_source_series'] for x in q)
archive.mkdir(parents=True)
for name in ['00_manifest','02_combined']:
    shutil.copytree(base/name,archive/name)
for name in ['FINAL_SUMMARY.json','HANDOFF.md','issues.csv','issues.json','progress.json','collection_validation.json','collection_status.csv','resume_status.json']:
    if (base/name).exists():shutil.copy2(base/name,archive/name)
old=json.loads((base/'00_manifest/cards200.json').read_text())
revised=json.loads((new/'00_manifest/cards200.json').read_text())
changes=[]
for folder in sorted((new/'01_cards').iterdir()):
    card=json.loads((folder/'card.json').read_text());sid=card['Sample_ID'];assert sid in ids
    prior=next(c for c in old if c['Sample_ID']==sid)
    (archive/'01_cards').mkdir(exist_ok=True)
    (base/'01_cards'/folder.name).rename(archive/'01_cards'/folder.name)
    shutil.copytree(folder,base/'01_cards'/folder.name)
    changes.append({'Sample_ID':sid,'old_card':prior['Card_Title'],'new_card':card['Card_Title'],'old_psa_spec_id':prior['PSA_Spec_ID'],'new_psa_spec_id':card['PSA_Spec_ID'],'status':'all_six_series_collected_and_verified'})
(base/'00_manifest/cards200.json').write_text(json.dumps(revised,ensure_ascii=False,indent=2)+'\n')
src=pathlib.Path('@DESKTOP@/Pokemon_Sample_Master_200_Revised_2026-11-14.csv')
shutil.copy2(src,base/'00_manifest'/src.name)
(base/'03_revisions/2026-11-14/replacement_log.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2)+'\n')
shutil.copy2(new/'replacement_validation.json',base/'03_revisions/2026-11-14/replacement_validation.json')
ledger=json.loads((base/'progress.json').read_text());ledger['source_manifest']=src.name
ledger['revision']='2026-11-14';ledger['replacement_ids']=sorted(ids)
ledger.setdefault('operational_issues',[]).append({'scope':'replacement_2026-11-14','issue':'Original EN-059 and EN-089 had empty POP; paired JP-059 was also replaced by user decision','resolution':'Replaced three cards from revised manifest; all six series collected and last PSA 9/10 POP matched the page. Previous originals, master and combined data archived.','status':'resolved_by_replacement'})
(base/'progress.json').write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n')
readme=base/'README_재개.md'
text=readme.read_text().replace('00_manifest/Pokemon_Sample_Master_200_Collection_Ready_2026-11-13.csv','00_manifest/'+src.name)
text+='\n## 2026-11-14 교체 반영\n\nEN-059=Mew GG10, JP-059=Mew 183, EN-089=Vaporeon VMAX SWSH182. 이전 세 카드의 원본과 이전 통합본은 03_revisions/2026-11-14/pre_replacement에 보존했다. active 01_cards와 02_combined는 수정된 200장 목록 기준이다. 이전 결측 이력을 새 카드에 적용하지 않는다.\n'
readme.write_text(text)
print(json.dumps(changes,ensure_ascii=False))
