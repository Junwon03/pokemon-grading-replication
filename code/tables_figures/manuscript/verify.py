"""Check original objects, manuscript insertions, aggregate cells and rendered pagination."""
from difflib import SequenceMatcher
import json
from hashlib import file_digest
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

from docx import Document
from lxml import etree
import pandas as pd
from pypdf import PdfReader

from integrate import (
    C, CAPTION, DESKTOP, DISCUSSION, MAIN_NEW, MAIN_OLD, METHOD, RESULT, S6, SI_NEW, SI_OLD,
    WORK, ci, one, pretty, verify_c,
)


def sha(path):
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def canonical(node):
    return etree.tostring(node,method='c14n',exclusive=True)


def package_parts(before, after):
    with ZipFile(before) as a, ZipFile(after) as b:
        assert b.testzip() is None
        assert set(a.namelist()) == set(b.namelist())
        changed = sorted(k for k in a.namelist() if a.read(k) != b.read(k))
        assert changed == ['docProps/core.xml','word/document.xml'],changed
        return len(a.namelist()),sum(k.startswith('word/media/') for k in a.namelist())


def delete(doc, prefix):
    p = one(doc,prefix)._p
    p.getparent().remove(p)


def replace_affected(before,after,prefix):
    target = one(after,prefix)._p
    target.getparent().replace(target,one(before,prefix)._p)


def equal_contents(a,b):
    u = [canonical(e) for e in a._element.body]
    v = [canonical(e) for e in b._element.body]
    diffs = SequenceMatcher(None,u,v,autojunk=False).get_opcodes()
    assert u == v, diffs


def old_input_checks():
    old = pd.read_csv(C/'results/Input_Integrity.csv').set_index('input_role')
    for role in ['manuscript','si','cost_protocol','cost_coefficients','approach_status','manifest']:
        r=old.loc[role]
        assert sha(Path(r.path)) == r.sha256_before == r.sha256_after
    for group,file in [('main_ready', MAIN_OLD),('si_ready',SI_OLD)]:
        filename=file.replace('.docx','.pdf')
        assert sha(DESKTOP/filename) == sha(WORK.parent/'cij_v7'/group/filename)
    return {key:sha(DESKTOP/key) for key in [MAIN_OLD,SI_OLD,MAIN_OLD.replace('.docx','.pdf'),SI_OLD.replace('.docx','.pdf')]}


def verify_main():
    old,now = (Document(path) for path in (DESKTOP/MAIN_OLD,WORK/'out'/MAIN_NEW))
    assert len(old.tables)==len(now.tables)==2
    assert len(old.inline_shapes)==len(now.inline_shapes)==1
    for a,b in zip(old.tables,now.tables):
        assert canonical(a._tbl)==canonical(b._tbl)
    math = lambda d:[canonical(x) for x in d._element.xpath('.//m:oMath')]
    assert math(old)==math(now) and len(math(old))==5
    assert one(now,'포켓몬 카드는 세계적으로 재판매되는').text == one(old,'포켓몬 카드는 세계적으로 재판매되는').text
    for value in (METHOD,RESULT,DISCUSSION):
        delete(now,value)
    assert 'S1~S6' in one(now,'주 분석에 사용한 가격과 역사적 POP은').text
    replace_affected(old,now,'주 분석에 사용한 가격과 역사적 POP은')
    old = Document(DESKTOP/MAIN_OLD)
    equal_contents(old,now)


def verify_si(frame,pairs):
    old,now = (Document(path) for path in (DESKTOP/SI_OLD,WORK/'out'/SI_NEW))
    assert len(old.tables)==26 and len(now.tables)==27
    count=0
    for index in range(1,26):
        assert canonical(old.tables[index]._tbl)==canonical(now.tables[index]._tbl),index
        if 13 <= index <= 18:
            count += len(now.tables[index].rows)-1
    assert count==144 and len(old.inline_shapes)==len(now.inline_shapes)==3
    assert [canonical(e) for e in old._element.xpath('.//m:oMath')] == [canonical(e) for e in now._element.xpath('.//m:oMath')]
    assert sum(p.text.startswith('Figure S') for p in now.paragraphs)==3
    assert sum(p.text.startswith('Table S') for p in now.paragraphs)==26
    assert one(now,'Table S26').text==CAPTION
    table=now.tables[-1]
    assert len(table.rows)==11
    for k,r in enumerate(frame.itertuples(index=False)):
        index=k+(2 if k<5 else 3)
        cells=[c.text for c in table.rows[index].cells]
        assert cells[1] == f'{r.units:,} / {r.rows:,}'
        assert cells[4] == ci(r.obs_gap,r.obs_gap_lo,r.obs_gap_hi,k==7)
        assert cells[5] == ci(r.equal_gap,r.equal_gap_lo,r.equal_gap_hi,k==7)
        assert cells[2:4]==[pretty(r.obs_psa9),pretty(r.obs_psa10)]
    note=one(now,'미충당률은 %, 격차와 EN−JP 대비는').text
    for metric in ('diff_short_9','diff_short_10'):
        r=pairs.loc[('observation',metric)]
        assert f'{pretty(r.lower)}~{pretty(r.upper)}' in note
    # Strip only the verified S6 block and declared metadata/TOC edits, then compare the XML body.
    start=one(now,S6)._p
    refs=one(now,'참고 출처와 자료 접근')._p
    nodes=list(now._element.body)
    for node in nodes[nodes.index(start):nodes.index(refs)]:
        now._element.body.remove(node)
    now.tables[0]._tbl.getparent().replace(now.tables[0]._tbl,old.tables[0]._tbl)
    for value in ('포켓몬 카드 재판매시장의 제3자 인증과 등급별 감정료 충당 비대칭성',
                  '최종 카드 200종의 구성과 자료 가공을 설명하고','이 보충자료와 별도 부속자료는 집계'):
        replace_affected(old,now,value)
    old=Document(DESKTOP/SI_OLD)
    equal_contents(old,now)


def text_from_pdf(path):
    poppler = Path('@RUNTIME@/native/poppler/poppler/bin/pdftotext')
    text=subprocess.check_output([str(poppler),'-layout',str(path),'-'],text=True)
    return [p for p in text.split('\f') if p.strip()]


def page_check(d,pages,is_si):
    for j,p in enumerate(pages,1):
        lines=[line.strip() for line in p.splitlines() if line.strip()]
        assert len(lines)>=9 and lines[-1]==str(j),(j,lines[-4:])
        assert '\ufffd' not in p
    if not is_si:
        assert sum('68쌍·819쌍·월' in page for page in pages)==1
        for caption in ['표 1 Strict Value Bulk', '표 2 Strict 주 검정의 유의 결과와', '그림 1']:
            assert any(caption in re.sub(r' +',' ',p) for p in pages),caption
        return len(pages)
    # The original SI section headings explicitly start new pages.
    labels = {f'S{i}':[] for i in range(1,7)}
    refs = None
    for idx,p in enumerate(pages[1:],2):
        lines=[x.strip() for x in p.splitlines() if x.strip()]
        title=lines[1]
        match=re.match(r'(S[1-6])\b',title)
        if match:
            labels[match[1]].append(idx)
        if title == '참고 출처와 자료 접근':
            refs=idx
    assert all(labels[k] for k in labels) and refs==len(pages)
    start6=labels['S6'][0]
    labels['S6']=list(range(start6,refs))
    expected=[str(v[0]) if len(v)==1 else f'{v[0]}–{v[-1]}' for v in labels.values()] + [str(refs)]
    saved=[r.cells[2].text for r in d.tables[0].rows[1:]]
    assert expected == saved,(expected,saved)
    assert sum('Table S26 카드 유형별 비용 미충당률' in re.sub(' +',' ',page) for page in pages)==1
    s26_pages=[i for i,page in enumerate(pages,1) if 'Panel A. 공통표본의 하위집단' in re.sub(' +',' ',page) or
               'Panel B. 동일 월·동일 공식료' in re.sub(' +',' ',page)]
    assert len(s26_pages)==1,s26_pages
    return dict(page_count=len(pages),toc=saved,table_s26_page=s26_pages[0])


def main():
    frame,pairs=verify_c()
    original=old_input_checks()
    package_main=package_parts(DESKTOP/MAIN_OLD,WORK/'out'/MAIN_NEW)
    package_si=package_parts(DESKTOP/SI_OLD,WORK/'out'/SI_NEW)
    verify_main()
    verify_si(frame,pairs)
    files=[(main,WORK/f'render_{folder}_final'/main.replace('.docx','.pdf')) for main,folder in
           [(MAIN_NEW,'manuscript'),(SI_NEW,'si')]]
    reports=[]
    for name,path in files:
        p=PdfReader(path)
        pages=text_from_pdf(path)
        assert len(pages)==len(p.pages)
        reports.append(page_check(Document(WORK/'out'/name),pages,name==SI_NEW))
    new={p.name:sha(p) for p in [WORK/'out'/MAIN_NEW,WORK/'out'/SI_NEW,files[0][1],files[1][1]]}
    assert old_input_checks()==original
    (WORK/'verification.json').write_text(json.dumps(dict(original_sha256=original,delivery_sha256=new,
         package_main_parts_media=package_main,package_si_parts_media=package_si,
         main_pages=reports[0],si=reports[1]),indent=2)+'\n')
    print('PASS: core and document XML only; original subtrees, 27 existing numbered tables, 4 figures, 5 main equations identical.')
    print('PASS: original hashes, all 144 strict test rows, captions and final TOC, S26 cell values, PDF page numbers.')
    print(reports)


if __name__=='__main__':
    main()
