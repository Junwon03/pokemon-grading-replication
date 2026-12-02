from collections import Counter
from csv import DictReader
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from lxml import etree
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Patch
from matplotlib.ticker import PercentFormatter

src = Path('@DESKTOP@/Pokemon_JCE_Manuscript_v5/Pokemon_JCE_Short_Paper_KO_v5.docx')
out = Path('outputs/Pokemon_JCE_Manuscript_v5_1/Pokemon_JCE_Short_Paper_KO_v5.1.docx')
work = Path('work/jce_v51')
figure_path = work / 'Figure_1_Drawdown_Bins.png'
source_digest = sha256(src.read_bytes()).hexdigest()
font_path, = Path('/System/Library/AssetsV2/com_apple_MobileAsset_Font8').glob('*.asset/AssetData/NanumGothic.ttc')
font = FontProperties(fname=str(font_path))
figure_width, figure_height = 5.82, 2.27

def count_events():
    events = Path('outputs/Pokemon_Heterogeneity_Analysis/Event_Stability_Results.csv')
    counts = Counter()
    with events.open(encoding='utf-8-sig', newline='') as source:
        for row in DictReader(source):
            grade = int(row['grade'])
            decline = float(row['drawdown'])
            assert decline >= 0
            bucket = 0 if decline <= 5 else 1 if decline <= 15 else 2
            counts[grade,bucket] += 1
    assert [counts[9,k] for k in range(3)] == [31,22,33]
    assert [counts[10,k] for k in range(3)] == [99,54,37]
    return counts

def plot(counts):
    colors = ['#DDE7ED', '#8CA8B9', '#24475E']
    labels = ['5% 이하', '5% 초과~15% 이하', '15% 초과']
    fig = plt.figure(figsize=(figure_width,figure_height),dpi=450)
    ax = fig.add_axes((.185,.27,.77,.46))
    ax.set_xlim(0,100)
    ax.set_ylim(-.58,1.58)
    for grade, y in [(9,1),(10,0)]:
        n = sum(counts[grade,k] for k in range(3))
        left = 0.0
        ax.text(-.035,y,f'PSA {grade}\n(n = {n})',
                transform=ax.get_yaxis_transform(),ha='right',va='center',
                fontproperties=font,fontsize=10,color='#192832',linespacing=1.25)
        for k, color in enumerate(colors):
            count = counts[grade,k]
            share = 100*count/n
            ax.barh(y, share, left=left, height=.66, color=color,
                    edgecolor='white', linewidth=1)
            ax.text(left+share/2,y,f'{share:.1f}%\n({count}건)',
                    ha='center',va='center',fontproperties=font,fontsize=10,
                    color='white' if k==2 else '#15242D',linespacing=1.2)
            left += share
        assert abs(left-100) < 1e-12
    ax.set_yticks([])
    ax.set_xticks([0,25,50,75,100])
    ax.xaxis.set_major_formatter(PercentFormatter(100,decimals=0))
    ax.tick_params(axis='x',labelsize=9,length=3,color='#536572',pad=4)
    ax.set_xlabel('등급별 접근 사건 비중',fontproperties=font,fontsize=9.5,labelpad=6)
    for side in ('top','left','right'):
        ax.spines[side].set_visible(False)
    ax.spines['bottom'].set_color('#768791')
    fig.legend(handles=[Patch(facecolor=color,label=label) for color,label in zip(colors,labels,strict=True)],
               loc='upper center',bbox_to_anchor=(.56,.965),ncols=3,frameon=False,
               prop=font.copy(), handlelength=1.14,handletextpad=.45,columnspacing=1.65)
    legend=fig.legends[0]
    for entry in legend.get_texts():
        entry.set_fontsize(9.5)
    fig.savefig(figure_path,facecolor='white')
    plt.close(fig)

counts = count_events()
plot(counts)

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
WP = 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'
ns = {'w':W,'wp':WP,'m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}

def texts(p):
    return p.xpath('.//w:t',namespaces=ns)

def replace(p, old, new):
    nodes = [node for node in texts(p) if old in (node.text or '')]
    assert len(nodes)==1 and nodes[0].text.count(old)==1,old
    nodes[0].text = nodes[0].text.replace(old,new,1)

with ZipFile(src) as zin:
    document = etree.fromstring(zin.read('word/document.xml'))
    paragraphs = document.xpath('./w:body/w:p',namespaces=ns)
    assert len(paragraphs)==73
    replace(paragraphs[8],
            '신규 감정 신청자의 비용 회수 조건은 이미 감정된 카드의 재판매가격과 어떤 관계를 갖는가?',
            '감정된 카드의 가격이 하락하면서 미감정 표시가격과 공식 감정료를 더한 비용 기준선에 가까워질 때, 유사한 하락 사례에 비해 이후 추가 하락폭은 작아지는가?')
    replace(paragraphs[9],
            '본 연구는 적용기간과 서비스 조건을 확인한 PSA 공식료를 동일 카드·월의 PSA 9·10 가격에 연결한다.',
            '이 질문을 검토하기 위해 영어판과 일본판을 각 100종씩 선정했다. 표본은 일반 카드 85개 영문·일문 대응쌍과 프로모 카드 30종으로 구성된다. 적용기간과 서비스 조건을 확인한 PSA 공식료를 동일 카드·월의 PSA 9·10 표시가격에 연결한다.')
    replace(paragraphs[46],
            '갱신 하위표본은 후속 자료로 정했으므로 그림 1에서 전체 사건의 분포와 함께 제시했다(보충자료 S5).',
            '갱신 하위표본은 사건 후 자료로 분류했다. 전체와 갱신 하위표본의 누적분포는 보충자료 S5에 제시한다.')
    alt, = paragraphs[47].xpath('.//wp:docPr',namespaces=ns)
    alt.set('descr','28일 최대 추가 하락폭의 등급별 누적막대. 5% 이하, 5% 초과 15% 이하, 15% 초과 순서로 PSA 9는 31·22·33건, PSA 10은 99·54·37건이다.')
    assert len(texts(paragraphs[48])) == 2
    texts(paragraphs[48])[1].text = (
        '  비용 기준선 접근 후 28일 최대 추가 하락폭의 등급별 분포. '
        'Strict Value Bulk의 전체 접근 사건 276건(PSA 9 86건, PSA 10 190건)을 포함한다. '
        '막대 안의 비중은 각 등급의 사건 수를 분모로 계산했다. '
        '유사한 가격 하락 대비 비용선 접근의 추가 예측력은 비교 조건 미달로 추정하지 못했다'
    )
    replace(paragraphs[50],
            '동일한 카드·월에서 PSA 9가 공식료를 충당하지 못하는 경우는 흔했다.',
            '같은 170종의 1,982개 카드·월에 공식 Value Bulk 요금을 적용했을 때 비용 기준선에 미달한 비율은 PSA 9에서 82.29%, PSA 10에서 5.15%였다.')
    replace(paragraphs[51],
            '비용선 접근 후에는 표시가격의 중간 하락과 종점 상승이 함께 관측됐으며, 대조 사례의 부족으로 접근의 추가 예측력은 추정하지 못했다. 이 증거로 크기가 작은 하방 지지 효과까지 배제할 수는 없다.',
            '비용 기준선에 접근한 276건 중 21건은 이후 28일 동안 표시가격이 접근일 대비 15% 넘게 하락하고도 28일째에는 5% 이상 상승했다. 이 사건에서는 종점 수익률만 보면 중간 손실이 드러나지 않는다. 비교 가능한 하락 사례가 부족해 비용선 접근이 유사한 하락에 비해 후속 하방위험을 완화하는지는 판정하지 못했다.')
    patches = {'word/document.xml':etree.tostring(document,xml_declaration=True,encoding='UTF-8',standalone=True),
               'word/media/image1.png':figure_path.read_bytes()}
    with ZipFile(out,'w') as zout:
        for item in zin.infolist():
            payload = patches[item.filename] if item.filename in patches else zin.read(item)
            zout.writestr(item,payload)

with ZipFile(src) as original, ZipFile(out) as edited:
    assert edited.testzip() is None
    assert original.namelist() == edited.namelist()
    assert {name for name in original.namelist() if original.read(name)!=edited.read(name)}==set(patches)
    baseline_xml = etree.fromstring(original.read('word/document.xml'))
    revised_xml = etree.fromstring(edited.read('word/document.xml'))
    a = baseline_xml.xpath('./w:body/*',namespaces=ns)
    b = revised_xml.xpath('./w:body/*',namespaces=ns)
    paragraph_num = -1
    changed = set()
    for before,after in zip(a,b,strict=True):
        assert before.tag == after.tag
        if before.tag == f'{{{W}}}p':
            paragraph_num += 1
        if etree.tostring(before) != etree.tostring(after):
            assert before.tag == f'{{{W}}}p'
            changed.add(paragraph_num)
    assert changed == {8,9,46,47,48,50,51},changed
    assert sha256(src.read_bytes()).hexdigest()==source_digest
print(f'Verified {out}: frozen figure counts; only picture and paragraphs {sorted(changed)} edited')
