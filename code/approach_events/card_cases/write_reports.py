"""Generate the Korean narrative, case tables, and publication figures."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

from deep_dive import OUT, HET, LABELS, day, fmt

FOLDER = OUT/"figures"
COLORS = {"psa_9_price":"#126A94","psa_10_price":"#AA4828","raw_price":"#758290","cost":"#215943"}


def label(row):
    return f"{row.Card_Title} ({row.Sample_ID})"


def event_table(g):
    lines = ["| 카드 | 등급·UTC 접근일 | 원가선 / 등급가 USD | 최대 하락 / 종점 | 해당 등급 POP 변화 사전 / 사후 | 후속 표시값 변경 |",
             "|---|---|---:|---:|---:|---:|"]
    for x in g.itertuples():
        lines.append(f"| {label(x)} | {x.grade} · {day(x.date)} | {fmt(x.cost_line_at_event)} / {fmt(x.grade_price)} | "
                     f"{fmt(x.drawdown)}% / {x.return28:+.2f}% | {fmt(x.focal_pre_pop_delta,0)} / "
                     f"{fmt(x.focal_follow_pop_delta,0)} | {x.follow_updates} |")
    return lines


def signs(x):
    return "미관측" if pd.isna(x) else f"{x:+,.2f}%"


def write_case_figure(row, relevant, prices, fee):
    first = relevant.date.min()-pd.Timedelta(days=28)
    last = relevant.date.max()+pd.Timedelta(days=28)
    p = prices.loc[first:last].reindex(pd.date_range(first,last)).copy()
    p["cost"] = p.raw_price + fee.reindex(p.index)
    fig, ax = plt.subplots(figsize=(10.8,4.4),layout="constrained")
    gaps = p.cost.isna()
    start_gap = gaps & ~gaps.shift(fill_value=False)
    end_gap = gaps & ~gaps.shift(-1,fill_value=False)
    for a,b in zip(p.index[start_gap],p.index[end_gap]):
        ax.axvspan(a-pd.Timedelta(hours=12),b+pd.Timedelta(hours=12),color="#E5E5E5",zorder=0)
    for entry in relevant.itertuples():
        ax.axvspan(entry.date,entry.date+pd.Timedelta(days=28),color="#DDECF5",alpha=.55,zorder=.2)
        ax.axvline(entry.date,color="#597078",linewidth=.85,zorder=1)
    for column,name in [("psa_9_price","PSA 9"),("psa_10_price","PSA 10"),
                        ("raw_price","Raw"),("cost","Raw + Strict Value Bulk fee")]:
        ax.plot(p.index,p[column],label=name,color=COLORS[column],
                linewidth=1.7 if column!="raw_price" else 1.05,
                linestyle="--" if column=="cost" else ":" if column=="raw_price" else "-")
    for entry in relevant.itertuples():
        color = COLORS[f"psa_{entry.grade}_price"]
        ax.scatter(entry.date,entry.grade_price,color=color,edgecolors="white",zorder=5,s=36)
        ax.scatter(entry.first_min_date,entry.future_min_price,marker="v",color=color,
                   edgecolors="white",zorder=5,s=43)
        if pd.notna(entry.first_below_cost_date):
            ax.scatter(entry.first_below_cost_date,p.at[entry.first_below_cost_date,f"psa_{entry.grade}_price"],
                       facecolors="none",edgecolors="#99223C",zorder=6,s=62)
    vals = p[["psa_9_price","psa_10_price","raw_price","cost"]].to_numpy()
    log = np.nanmax(vals)/np.nanmin(vals)>8
    if log:
        ax.set_yscale("log")
    ax.set_title(f"{row.Sample_ID}  |  {row.Card_Title}  |  focal PSA {row.grade}",loc="left")
    ax.set_ylabel("Displayed price (USD, log scale)" if log else "Displayed price (USD)")
    ax.set_xlabel("Date in UTC")
    ax.set_xlim(first,last)
    loc = mdates.AutoDateLocator(minticks=4,maxticks=8)
    ax.xaxis.set_major_locator(loc)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
    ax.grid(axis="y",color="#eee",linewidth=.8)
    handles,_ = ax.get_legend_handles_labels()
    handles.extend([Patch(facecolor="#E5E5E5",label="Cost line unavailable"),
                    Patch(facecolor="#DDECF5",label="28-day outcome window")])
    ax.legend(handles=handles,loc="upper left",bbox_to_anchor=(0,-.17),ncol=3,fontsize=8,frameon=False)
    name = "figures/"+row.Sample_ID+".png"
    fig.savefig(OUT/name,dpi=160)
    plt.close(fig)
    return name


INTERPRETATIONS = {
    "prior_EN-016":"다수의 표시값 변경 속에서 손실이 없었다. 원가선의 역할과 일반 가격 회복은 이 카드만으로 구분할 수 없다.",
    "prior_JP-034":"접근 후 추가 손실이 컸다. 해당 등급 가격이 원가선에 가까웠다는 사실만으로 안전 수준을 추론하기 어렵다.",
    "prior_JP-064":"같은 카드·등급이 서로 다른 손실을 보였다. 시기별 수요, Raw 경로, 갱신 방법은 가능한 설명이다.",
    "prior_JP-069":"종점 상승과 상당한 중간 손실이 공존한다. 이 경로만으로 저점 예측 신호를 얻을 수 없다.",
    "stable":"표시값 변경이 잦았던 무손실 접근 사례다. 넓은 시장 가격 회복이나 가격 산출 방식도 같은 관측을 만들 수 있다.",
    "large":"가장 큰 쪽의 추가 손실이 접근 후에 발생했다. 시장 수요의 급변이나 희소한 거래로 인한 표시값 점프도 가능하다.",
    "repeat_stable":"여러 차례 안정이 반복됐다. 일부 사건에서는 값이 드물게 갱신될 수 있어 개별 갱신 횟수를 함께 읽어야 한다.",
    "mixed":"같은 카드·등급이라도 손실이 크게 달라져 카드 자체의 고정적인 안정성을 주장하기 어렵다.",
    "below_cost":"지원되는 날짜 안에서 등급 가격이 실제로 게시 비용 기준을 밑돌았다. 차이는 시장가격과 수수료를 결합한 기준에 관한 관측이다.",
    "sparse":"표시값이 잘 바뀌지 않으면 관측 낙폭이 작게 기록될 수 있다. 숨은 거래가나 실제 변동을 복원할 근거는 없다.",
    "pop_large":"가격 하락에 앞서 해당 등급 기록 POP이 빠르게 늘었던 사례다. 신규 매물 유입, 수요의 되돌림, 처리·기록 시차를 서로 구분할 수 없다.",
    "pop_stable":"기록 POP이 빠르게 증가해도 낮은 후속 낙폭이 관측된 반례다. 시장 흡수나 지표의 움직임이 원인인지는 미확인이다.",
}


def case_studies(e, cases, prices, fee):
    out = ["# 카드별 심층 사례 12장", "",
           "동그라미는 기존 접근일, 삼각형은 이후 28일의 첫 최저 표시값, 붉은 빈 원은 지원일 중 첫 원가선 하회다. 회색 띠는 공식 비용선을 구성할 수 없는 날짜이고, 파란 띠는 후속 기간이다. 자료가 없는 날짜는 선을 끊었다. 최저점은 사후 확인했다.", ""]
    for row in cases.itertuples():
        repeat = row.key in {"repeat_stable","mixed","prior_JP-064"}
        card_rows = e[e.Sample_ID.eq(row.Sample_ID)&e.grade.eq(row.grade)].sort_values("date")
        relevant = card_rows if repeat else card_rows[card_rows.date.eq(row.date)]
        graph = write_case_figure(row,relevant,prices[row.Sample_ID],fee)
        path = prices[row.Sample_ID]
        endpoint = row.date + pd.Timedelta(days=28)
        cost_end = path.raw_price.get(endpoint,np.nan) + fee.get(endpoint,np.nan)
        terminal_gap = path[f"psa_{row.grade}_price"].get(endpoint,np.nan) - cost_end
        exit_note = (f" 종점 원가선은 ${cost_end:.2f}이고 해당 등급가−원가선은 ${terminal_gap:+.2f}였다."
                     if pd.notna(terminal_gap) else " 공식 비용선이 후속 종점에는 확인되지 않았다.")
        if row.known_days_below_cost:
            low_day = row.deepest_below_cost_date
            low_raw = path.at[low_day,"raw_price"]
            low_price = path.at[low_day,f"psa_{row.grade}_price"]
            low_fee = fee.at[low_day]
            exit_note += (f" 가장 깊게 하회한 {day(low_day)}의 등급가는 ${low_price:.2f}, "
                          f"Raw는 ${low_raw:.2f}, 요금은 ${low_fee:.2f}, 원가선은 ${low_raw+low_fee:.2f}였다.")
        out += [f"## {label(row)} · PSA {row.grade}", "",
                f"{row.Language} · {row.Category} · {row.reason}. 이 등급의 유효 사건은 {len(card_rows)}건이고, "
                f"낙폭 범위는 {card_rows.drawdown.min():.2f}~{card_rows.drawdown.max():.2f}%였다.",
                "",
                f"**{day(row.date)} 접근.** Raw ${row.raw_price:.2f}에 공식료 ${row.official_fee:.2f}를 더한 원가선은 "
                f"${row.cost_line_at_event:.2f}, 해당 등급가는 ${row.grade_price:.2f}였다. 전일 대비 등급 가격은 "
                f"${row.grade_change:+.2f}, Raw 가격은 ${row.raw_change:+.2f} 움직였다. 수수료로 나눈 원가선 위 마진은 "
                f"{row.distance_lag:.2f}에서 {row.distance:.2f}로 줄었다. 사전 Raw 28일 일간 변동성은 {fmt(row.raw_volatility)}%였다.",
                "",
                f"**후속 경로.** 최대 추가 하락 {row.drawdown:.2f}%, 종점 {row.return28:+.2f}%. 최초 후속 최저 표시값은 "
                f"{day(row.first_min_date)}의 ${row.future_min_price:.2f}였다. 접근일부터 후속 종점까지 Raw {signs(row.raw_price_return28)}, "
                f"PSA 9 {signs(row.psa_9_price_return28)}, PSA 10 {signs(row.psa_10_price_return28)}. "
                f"후속 28일 중 공식 비용선 확인 {row.cost_supported_follow_days}일, 그중 실제 하회 {row.known_days_below_cost}일."
                + (f" 첫 하회는 {day(row.first_below_cost_date)}, 최대 하회 깊이는 {row.max_under_cost_pct:.2f}%였다."
                   if row.known_days_below_cost else "") + exit_note,
                "",
                f"**기록 POP.** PSA 9는 {fmt(row.psa_9_pop_lag28,0)} → {fmt(row.psa_9_pop,0)} → {fmt(row.future_psa_9_pop,0)}, "
                f"PSA 10은 {fmt(row.psa_10_pop_lag28,0)} → {fmt(row.psa_10_pop,0)} → {fmt(row.future_psa_10_pop,0)} "
                f"(28일 전, 접근일, 28일 후). 표시가격 변경은 사전 {row.pre_updates}회, 사후 {row.follow_updates}회였다. "
                f"거래량의 커버리지가 확인되지 않아 실제 거래 빈도로 해석할 수 없다.",
                "",
                INTERPRETATIONS[row.key], "", f"![{label(row)} 가격경로]({graph})", ""]
        if repeat:
            lo = card_rows.sort_values(["drawdown","date"]).iloc[0]
            hi = card_rows.sort_values(["drawdown","date"],ascending=[False,True]).iloc[0]
            if hi.drawdown>lo.drawdown:
                out += [f"**같은 카드의 두 시점 비교.** {day(lo.date)}과 {day(hi.date)}의 낙폭은 "
                        f"{lo.drawdown:.2f}%와 {hi.drawdown:.2f}%였다. 그 전에 관측한 Raw 변동성은 "
                        f"{lo.raw_volatility:.2f}%와 {hi.raw_volatility:.2f}%, 해당 등급의 28일 사전 POP 증가는 "
                        f"{lo.focal_pre_pop_pct:+.2f}%와 {hi.focal_pre_pop_pct:+.2f}%, 후속 표시값 변경은 "
                        f"{lo.follow_updates}회와 {hi.follow_updates}회였다. 이 항목들이 무엇 때문에 달랐는지는 알 수 없다.",""]
            out += event_table(relevant)+[""]
    (OUT/"Card_Case_Studies.md").write_text("\n".join(out)+"\n")


def top10(cases, e):
    keys = ["large","stable","mixed","repeat_stable","below_cost","sparse",
            "pop_large","pop_stable","prior_JP-069","prior_JP-064"]
    indexed = cases.set_index("key")
    out = []
    for pos, key in enumerate(keys,1):
        x = indexed.loc[key]
        card_grade = e[e.Sample_ID.eq(x.Sample_ID)&e.grade.eq(x.grade)]
        if key=="below_cost":
            metric=f"지원 후속 {x.cost_supported_follow_days}일 중 {x.known_days_below_cost}일 하회, 최대 하회 깊이 {x.max_under_cost_pct:.2f}%"
        elif key in {"repeat_stable","mixed","prior_JP-064"}:
            metric=f"동일 등급 {len(card_grade)}건에서 최대 낙폭 범위 {card_grade.drawdown.min():.2f}~{card_grade.drawdown.max():.2f}%"
        elif key.startswith("pop_"):
            metric=f"사전 해당 등급 POP {x.focal_pre_pop_delta:+.0f}장({x.focal_pre_pop_pct:+.2f}%), 후속 낙폭 {x.drawdown:.2f}%"
        elif key=="prior_JP-069":
            metric=f"중간 {x.drawdown:.2f}% 하락 뒤 종점 {x.return28:+.2f}%"
        else:
            metric=f"최대 추가 하락 {x.drawdown:.2f}%, 28일 종점 {x.return28:+.2f}%, 표시값 변경 {x.follow_updates}회"
        out.append(f"{pos}. **{x.Card_Title} ({x.Sample_ID}) · PSA {x.grade} · {day(x.date)}**. {metric}. {INTERPRETATIONS[key]}")
    return out


def one_event(x):
    return f"{x.Card_Title} ({x.Sample_ID}, PSA {x.grade})"


def report_main(m, e, notable, cases, cutoffs):
    with_events = m[m.all_approach_events.gt(0)]
    strongest = cases.set_index("key")
    total_groups = e.groupby("grade")
    lines = ["# Pokémon 카드별 가격 하방 경로", "",
             f"최종 200장 중 {len(with_events)}장에서 기존 Strict Value Bulk 접근 사건 276건이 관측됐다. "
             f"사건 없는 {200-len(with_events)}장은 안정·불안정 판단을 보류했다. "
             f"카드당 사건 수가 한 건인 카드는 {int(m.all_approach_events.eq(1).sum())}장이다. "
             "같은 카드도 접근 시점에 따라 후속 하락폭이 달랐다.", "",
             "## 200장 자료와 새 계산", "",
             "[전수 마스터 표](All_200_Cards_Detailed.csv)에 200장의 실제 이름, 세트, 카드 번호, PSA Spec ID와 전체·등급별 사건 수, 낙폭 통계, "
             "안정·큰 하락 횟수, 사전 POP 및 Raw 변동성을 넣었다. 사건이 없는 행은 횟수 0과 결측 낙폭으로 구분된다. "
             "별도 고정 비교일(2026-04-30)의 가격·POP 열은 사건이 없어도 카드 배경을 확인하는 용도다.", "",
             "기존 이질성 분석의 사건·낙폭·종점·갱신·조정 결과를 사용했다. 새로 집계한 것은 카드별 최소·최대, 지원 구간에서의 하회 깊이, "
             "사전·사후 가격과 POP의 카드별 정리, 사례 순위다. 날짜와 가격·POP은 저장 원자료로 대조했다. [사건 전수](Deep_Dive_Events.csv)", "",
             "| 등급 | 사건/카드 | 낙폭 중앙값 | 안정 | 큰 하락 | 후속 하회 확인 사건 | 후속 원가선 지원 완전/부분 |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for g,d in total_groups:
        lines.append(f"| PSA {g} | {len(d)} / {d.Sample_ID.nunique()} | {d.drawdown.median():.2f}% | "
                     f"{d.drawdown.le(5).sum()} | {d.drawdown.gt(15).sum()} | {d.known_days_below_cost.gt(0).sum()} | "
                     f"{d.cost_supported_follow_days.eq(28).sum()} / {d.cost_supported_follow_days.between(1,27).sum()} |")
    lines += ["", f"하회 건수는 확인 가능한 비용선의 결과다. 지원이 0일인 사건도 {e.cost_supported_follow_days.eq(0).sum()}건 있었다. "
              "날짜 전부를 확인할 수 없던 사례에 대해 28일 내 한 번도 하회하지 않았다고 판단할 수 없다.", "",
              "## 어떤 카드가 각 유형에 속했나", "",
              "유형별 최대 8장이다. 같은 카드가 여러 유형에 속할 수 있다. POP 열은 해당 등급의 등록 누적값 변화로, 사전·사후 각각 28일이다. "
              "반복 안정 행은 가장 큰 낙폭 사건, 상반된 경로 행은 같은 카드·등급의 양 극점이다. [선정 규칙](Method_and_Selection.md) · [사건 수치와 선정 순서](Notable_Cards_Ranking.csv)", ""]
    for key,name in LABELS.items():
        if key=="pop_large":
            lines += ["**⑦ 사전 POP 고성장의 결과와 반례.** 상위 사분위는 PSA 9 "
                      f"log(1+POP) 변화 {cutoffs.loc[9]:.4f} 이상, PSA 10 {cutoffs.loc[10]:.4f} 이상이다.", ""]
        lines += [f"**{name}**",""]+event_table(notable[notable.type.eq(key)])+[""]
        if key=="below_cost":
            info = notable[notable.type.eq(key)]
            lines += ["하회 깊이와 지원일. "+ "; ".join(
                f"{x.Card_Title} {x.max_under_cost_pct:.1f}% ({x.known_days_below_cost}/{x.cost_supported_follow_days}일, 첫 {day(x.first_below_cost_date)})"
                for x in info.itertuples())+".",""]
    lines += ["## 카드 특성과 공통점", "",
              "| 특성 | PSA 9 안정 / 큰 하락 | PSA 10 안정 / 큰 하락 |",
              "|---|---:|---:|"]
    metrics = [
        ("raw_price","Raw 가격 중앙값 USD"),("raw_volatility","Raw 사전 일간 변동성 중앙값 %"),
        ("premium_9","PSA 9 프리미엄 중앙값 USD"),("premium_10","PSA 10 프리미엄 중앙값 USD"),
        ("psa_9_pop","PSA 9 POP 중앙값"),("psa_10_pop","PSA 10 POP 중앙값"),
        ("focal_pre_pop_pct","해당 등급 사전 28일 POP 증가율 중앙값 %"),
        ("grade_r28","과거 28일 등급 로그수익률 중앙값 %"),("follow_updates","후속 표시값 변경 중앙값")]
    for col, title in metrics:
        values = []
        for d in [e[e.grade.eq(9)],e[e.grade.eq(10)]]:
            parts = [d.loc[test,col].dropna() for test in [d.drawdown.le(5),d.drawdown.gt(15)]]
            values.append(" / ".join(f"{fmt(item.median())} (n={len(item)})" for item in parts))
        lines.append(f"| {title} | {values[0]} | {values[1]} |")
    for field,names in [("Language",["EN","JP"]),("Category",["General","Promo"])]:
        for name in names:
            values = []
            for g in (9,10):
                d=e[e.grade.eq(g)&e[field].eq(name)]
                values.append(f"{d.drawdown.le(5).sum()} / {d.drawdown.gt(15).sum()} (전체 n={len(d)})")
            lines.append(f"| {name} 사건 수 | {values[0]} | {values[1]} |")
    a,b = (strongest.loc[k] for k in ("pop_large","pop_stable"))
    low,high = (strongest.loc[k] for k in ("stable","large"))
    mixed = strongest.loc["mixed"]
    stable_other_day = e[e.Sample_ID.eq(mixed.Sample_ID)&e.grade.eq(mixed.grade)&
                         e.date.eq(mixed.counterpart_stable_date)].iloc[0]
    lines += ["",
              f"- **가격 경로.** {one_event(low)}의 안정 사건은 사전 Raw 변동성 {low.raw_volatility:.2f}%, "
              f"직전 28일 등급 로그수익률 {low.grade_r28:+.2f}%였다. {one_event(high)}의 큰 하락 사건은 각각 "
              f"{high.raw_volatility:.2f}%, {high.grade_r28:+.2f}%였다. 집단 중앙값에 나타난 차이는 결과 그룹 내 모든 카드에서 성립하지 않는다.",
              f"- **POP과 예외.** {one_event(a)}는 사전 POP {a.focal_pre_pop_pct:+.2f}% 뒤 {a.drawdown:.2f}% 하락한 반면, "
              f"{one_event(b)}는 사전 POP {b.focal_pre_pop_pct:+.2f}% 뒤 {b.drawdown:.2f}% 하락에 그쳤다. "
              "기존 등급별 조정 모형의 POP 성장 계수는 같은 양의 방향이나 Holm p=.094, .083이다. 수준과 Raw 변동성의 독립 관계도 불확실하다.",
              f"- **같은 카드의 반례.** {one_event(mixed)}는 {day(stable_other_day.date)}에 낙폭 "
              f"{stable_other_day.drawdown:.2f}%, {day(mixed.date)}에는 {mixed.drawdown:.2f}%였다. 표시값 변경은 두 경우 모두 "
              f"{stable_other_day.follow_updates}회였고 사전 Raw 변동성은 {stable_other_day.raw_volatility:.2f}%와 "
              f"{mixed.raw_volatility:.2f}%, 사전 POP 증가는 {stable_other_day.focal_pre_pop_pct:+.2f}%와 "
              f"{mixed.focal_pre_pop_pct:+.2f}%였다. 관측된 차이는 Raw 변동성에서 더 눈에 띄지만, 원인을 비교할 대조군은 없다.",
              f"- **움직이는 원가선.** {one_event(low)}의 접근일 대비 낙폭은 {low.drawdown:.2f}%였지만 원가선 하회가 "
              f"{low.known_days_below_cost}/{low.cost_supported_follow_days} 지원일에 관측됐다. 접근일 가격 대비 손실과 움직이는 원가선 대비 "
              "하회는 다른 결과이며 두 경우를 따로 해석해야 한다.",
              "- **구성과 발매 방식.** PSA 10 EN은 23건이며 모두 일반 카드, 프로모 10건은 모두 JP다. "
              "같은 등급·월에 짝 양쪽 사건을 확보한 비교는 PSA 10 4쌍·5쌍×월, PSA 9 0건이었다. 언어·프로모·발매 방식의 효과를 분리할 근거가 부족하다.",
              "- **거래활동 및 가격 갱신.** 기존 1,453페이지 감사에서 Grade 9와 10의 `volume` 비결측은 각각 44.87%, 49.66%였다. "
              "null, 집계 범위 및 누락 원인이 검증되지 않아 거래량과 인기도를 부여하지 않았다. 표시값 변경은 사후 품질 지표이며 실제 거래수와 같지 않다.", "",
              "## 연구자의 질문에 대한 판단", "",
              f"갱신이 잦고 추가 하락이 작았던 사례는 **{one_event(low)}**로, 28일 동안 {low.follow_updates}회 값이 바뀌었다. "
              f"가장 강한 최대 낙폭 반례는 **{one_event(high)}**의 {high.drawdown:.2f}%다. "
              "같은 카드에서 시점별 결과가 달라진다는 사실은 반복 관측으로 확인할 수 있다. "
              "가격·Raw·POP·갱신이 함께 움직였지만 각각의 인과 기여는 분리할 수 없다.",
              "",
              "기존 평균에서 보이지 않았던 정보는 ① 같은 카드·등급의 시점별 낙폭 범위, ② 비용선을 실제로 밑돈 지원일, "
              "③ 종점 상승에 가려진 중간 손실이다. 개별 거래의 판매일·실제 체결가·판본, 데이터 제공업체의 과거 지표 버전과 누락 규칙, "
              "취소·재게시를 구분한 거래량과 매물 깊이, 제출과 감정 완료를 연결한 시점 자료가 있어야 거래활동 또는 공급 설명을 더 검증할 수 있다.",
              "",
              "[12장과 가격경로 그림](Card_Case_Studies.md) · [원고 배치와 TOP 10](Card_Level_Research_Insights.md)", ""]
    text = "\n".join(lines)
    (OUT/"Pokemon_Card_Level_Deep_Dive.md").write_text(text)


def insights(cases,e):
    ix=cases.set_index("key")
    lines=["# 원고 편집안과 카드별 발견 TOP 10","",
           "**본문에 추천하는 관측.** 접근 이후 28일 종점이 5% 이상 올랐는데 중간에는 15% 넘게 하락한 사건은 21건이었다. "
           "Dusknoir JP-069(중간 −19.40%, 종점 +15.29%)를 한 그림의 대표로 쓰고, 왼쪽에 등급별 전체 낙폭 분포를 함께 두면 "
           "사례 선택과 관측 분모를 모두 드러낼 수 있다. Flareon JP-064의 8건을 한 문장으로 덧붙이면 같은 카드 내 이질성이 설명된다.","",
           "| 원고 위치 | 제시할 내용 | 증거 범위 |","|---|---|---|",
           "| 본문 | 등급별 86·190건의 연속 낙폭 분포, Dusknoir 사례와 큰 하락 반례 | 저장된 표시가격 경로의 관측 사실 |",
           "| 탐색 결과 | 가격 이력, Raw 변동성, 기록 POP 성장의 기존 조정 결과 | 소수 월 군집 및 Holm 보정 후 확정 관계 없음 |",
           "| Supporting Information | 200장 전수표, 276건 사건표, 12장 사례, 비용선 지원 날짜와 거래 필드 감사 | 분모·누락·판본을 추적할 수 있는 기술자료 |",
           "| 해석 한계 | 거래 깊이와 인기도, 실제 감정 제출·인증·매도 경로, 비용의 인과효과 | 현 자료로 구별할 수 없음 |","",
           "원고에 사용할 수 있는 좁은 질문은 **‘동적 인증비용 기준선 접근 이후 종점 수익률이 수집품의 중간 하방위험을 얼마나 놓치는가’**다. "
           "이번 사례 검토의 기여는 경로와 예외의 측정이다. 기존 D 판정은 대조군 부족, 기존 144개 주 검정은 다른 결과변수의 분석으로 각각 보존했다. "
           "같은 시장의 사후 사례만으로 게재 가능성이나 새로운 비용 메커니즘을 판단하기는 어렵다.","",
           "## 카드별 발견 TOP 10","",
           "사례 선정 순서는 설명용이다. 통계적 유의성이나 투자가치의 순위와 무관하다.",""]
    lines += top10(cases,e)
    lines += ["","[전체 사례와 그래프](Card_Case_Studies.md) · [전수표](All_200_Cards_Detailed.csv)"]
    (OUT/"Card_Level_Research_Insights.md").write_text("\n".join(lines)+"\n")


def reports(m,e,notable,cases,prices,fee,cutoffs):
    FOLDER.mkdir(exist_ok=True)
    report_main(m,e,notable,cases,cutoffs)
    case_studies(e,cases,prices,fee)
    insights(cases,e)
