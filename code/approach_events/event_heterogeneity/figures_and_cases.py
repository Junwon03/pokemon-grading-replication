"""Render the prespecified cases and the grade-specific drawdown distributions."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
FIGURES = OUT / "figures"
COLORS = {9: "#146F98", 10: "#A54925"}
TIES = ["Sample_ID", "grade", "date"]


def near_median(g):
    return g.assign(distance_from_median=g.drawdown.sub(g.drawdown.median()).abs()).sort_values(
        ["distance_from_median", *TIES]).iloc[0]


def choose_cases(d):
    used = set()
    cases = []
    for role, rule in [
        ("stable", "갱신 2회 이상·하락폭 5% 이하 중 해당 집단 중앙 하락폭에 가장 가까움"),
        ("large_decline", "하락폭 15% 초과 집단의 중앙 하락폭에 가장 가까움"),
        ("repeated", "가장 많은 사건을 가진 카드·등급 중 해당 카드의 중앙 하락폭에 가장 가까움"),
        ("counterexample", "하락폭 15% 초과 및 28일 종점 5% 이상 상승 사례 중 중앙 하락폭에 가장 가까움"),
    ]:
        r = d[~d.Sample_ID.isin(used) & d.drawdown.notna()]
        if role == "stable":
            chosen = near_median(r[r.follow_updates.ge(2) & r.drawdown.le(5)])
        elif role == "large_decline":
            chosen = near_median(r[r.drawdown.gt(15)])
        elif role == "repeated":
            groups = r.groupby(["Sample_ID", "grade"]).size().rename("events").reset_index()
            leader = groups.sort_values(["events", "Sample_ID", "grade"], ascending=[False, True, True]).iloc[0]
            assert leader.events >= 2
            r = r[r.Sample_ID.eq(leader.Sample_ID) & r.grade.eq(leader.grade)]
            chosen = near_median(r)
        else:
            r = r[r.drawdown.gt(15)]
            reversed_endpoint = r[r.return28.ge(5)]
            if reversed_endpoint.empty:
                rule = "예정된 반례 조건 미충족. 큰 하락 집단 중 종점 수익률이 가장 높은 사례"
                chosen = r.sort_values(["return28", *TIES], ascending=[False, True, True, True]).iloc[0]
            else:
                chosen = near_median(reversed_endpoint)
        used.add(chosen.Sample_ID)
        cases.append((role, rule, chosen))
    return cases


def render_case(role, chosen, events, prices, fees):
    t = chosen.date
    relevant = (events[events.Sample_ID.eq(chosen.Sample_ID) & events.grade.eq(chosen.grade)]
                if role=="repeated" else events.loc[[chosen.name]])
    first = relevant.date.min() - pd.Timedelta(days=28)
    last = relevant.date.max() + pd.Timedelta(days=28)
    window = prices.loc[first:last].copy()
    window["cost"] = window.raw_price + fees.reindex(window.index)
    fig, ax = plt.subplots(figsize=(10,4.4), layout="constrained")
    ax.plot(window.index, window.psa_9_price, label="PSA 9", color=COLORS[9], linewidth=1.6)
    ax.plot(window.index, window.psa_10_price, label="PSA 10", color=COLORS[10], linewidth=1.6)
    ax.plot(window.index, window.cost, label="Raw + confirmed Value Bulk fee",
            color="#1E3C31", linewidth=1.8, linestyle="--")
    unsupported = window.cost.isna()
    ends = window.index[unsupported & ~unsupported.shift(-1, fill_value=False)]
    starts = window.index[unsupported & ~unsupported.shift(fill_value=False)]
    for a, b in zip(starts, ends):
        ax.axvspan(a-pd.Timedelta(hours=12), b+pd.Timedelta(hours=12), color="#E5E5E5", zorder=0)
    for row in relevant.itertuples():
        ax.axvspan(row.date, row.date+pd.Timedelta(days=28), color="#DCEBF5", alpha=.45, zorder=.2)
        ax.axvline(row.date, color="#394956", linewidth=.8, alpha=.75)
        ax.scatter(row.date, row.grade_price, color=COLORS[row.grade], edgecolors="white", zorder=5, s=38)
        if pd.notna(row.first_min_date):
            ax.scatter(row.first_min_date, row.future_min_price, color=COLORS[row.grade],
                       marker="v", edgecolors="white", zorder=5, s=44)
    ax.set_xlim(first, last)
    ax.set_ylabel("Displayed price (USD)")
    ax.set_xlabel("Date (UTC)")
    ax.set_title(f"{chosen.Sample_ID}  |  {chosen.Card_Title}  |  focal grade PSA {chosen.grade}", loc="left")
    locator = mdates.AutoDateLocator(minticks=4, maxticks=8)
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    ax.grid(axis="y", color="#EFEFEF", linewidth=.8)
    handles, labels = ax.get_legend_handles_labels()
    handles.extend([Patch(facecolor="#E5E5E5", label="Cost line unavailable"),
                    Patch(facecolor="#DCEBF5", label="28-day follow-up")])
    ax.legend(handles=handles, frameon=False, fontsize=8, ncol=2)
    file = FIGURES / f"{role}_{chosen.Sample_ID}.png"
    fig.savefig(file, dpi=180)
    plt.close(fig)
    return window.reset_index(names="date").assign(role=role, Sample_ID=chosen.Sample_ID,
           fee_supported=fees.reindex(window.index).notna().to_numpy(), price_missing=window[
               ["raw_price","psa_9_price","psa_10_price"]].isna().any(axis=1).to_numpy())


def render_all(d, prices, fees):
    FIGURES.mkdir(exist_ok=True)
    fig, axes = plt.subplots(1,2, figsize=(10,3.9), sharex=True, sharey=True, layout="constrained")
    for grade, ax in zip((9,10), axes):
        q = d[d.grade.eq(grade) & d.drawdown.notna()]
        rows = [("All events", q, COLORS[grade], "-"),
                ("At least 2 later value changes", q[q.follow_updates.ge(2)], "#6D6D6D", "--")]
        for label, g, color, style in rows:
            x = np.sort(g.drawdown)
            ax.step(np.r_[0, x], np.arange(len(x)+1)/len(x)*100, where="post",
                    label=f"{label} (n={len(x)})", color=color, linestyle=style, linewidth=1.7)
        for cutoff in (5,15):
            ax.axvline(cutoff, color="#C8C8C8", linewidth=.8, zorder=0)
        ax.set_title(f"PSA {grade}")
        ax.set_xlabel("Maximum subsequent 28-day decline (%)")
        ax.legend(frameon=False, fontsize=8, loc="lower right")
        ax.grid(axis="y", color="#EAEAEA", linewidth=.8)
    axes[0].set_ylabel("Cumulative share of events (%)")
    fig.savefig(FIGURES / "Drawdown_Distributions.png", dpi=180)
    plt.close(fig)

    text = ["# 동적 원가선 접근의 대표 사례", "",
            "모든 사례는 미리 고정한 순서로 골랐다. 그래프의 점은 접근일, 삼각형은 이후 28일 안의 첫 최저 표시가격이다. "
            "회색 구간에서는 공식 Value Bulk 원가선을 구성할 수 없다. 표시가격의 결측도 선을 끊었다. "
            "그림은 사후 경로의 예시다.", ""]
    labels = {"stable":"안정", "large_decline":"큰 추가 하락", "repeated":"반복 접근", "counterexample":"종점 기준의 반례"}
    interpretation = {
        "stable":"표시가격이 여러 차례 달라졌지만 관측한 추가 손실은 작았다. 인접 원가선이 가격을 지지했는지는 비교되지 않았다.",
        "large_decline":"접근한 뒤에도 상당한 추가 하락이 관측됐다. 접근만으로 안전한 가격 수준을 정할 수 없음을 보여준다.",
        "repeated":"같은 카드에서 접근이 되풀이됐다. 선의 위치와 가격 모두 움직이므로 각 접근을 별개의 카드 특성으로 해석하기 어렵다.",
        "counterexample":"종점의 양의 수익률만 보면 중간 하락을 놓친다. 회고적으로 나타난 반등은 사건 당시 저점을 알 수 있었다는 증거가 아니다.",
    }
    series, selected = [], []
    for role, rule, row in choose_cases(d):
        series.append(render_case(role, row, d, prices[row.Sample_ID], fees))
        selected.append(row.to_dict() | {"case":role, "selection_rule":rule})
        file = f"figures/{role}_{row.Sample_ID}.png"
        field = lambda x: "미관측" if pd.isna(x) else f"{x:,.0f}"
        text.extend([
            f"## {labels[role]} — {row.Sample_ID} {row.Card_Title}",
            "",
            f"{row.Language} · {row.Category} · PSA {row.grade} · {row.date.date()}. {rule}.",
            f"접근일 표시가격 ${row.grade_price:.2f}, 원가선 ${row.raw_price+row.official_fee:.2f}. "
            f"최대 추가 하락 {row.drawdown:.2f}%, 28일 종점 수익률 {row.return28:+.2f}%, 후속 표시값 변경 {int(row.follow_updates)}회. "
            f"Raw의 사전 28일 일간 로그수익률 표준편차 {row.raw_volatility:.2f}%.",
            f"기록 POP은 접근일 PSA 9 {field(row.psa_9_pop)}·PSA 10 {field(row.psa_10_pop)}, "
            f"28일 후 PSA 9 {field(row.future_psa_9_pop)}·PSA 10 {field(row.future_psa_10_pop)}였다. "
            f"POP 상태 조회 시각은 사례 CSV에 보존했다. {interpretation[role]}",
            "",
            f"![{labels[role]} 가격경로]({file})",
            "",
        ])
        if role=="repeated":
            same = d[d.Sample_ID.eq(row.Sample_ID) & d.grade.eq(row.grade)].sort_values("date")
            detail = ", ".join(f"{x.date.date()} {x.drawdown:.1f}%" for x in same.itertuples())
            text.extend([f"유지된 반복 사건의 날짜와 최대 추가 하락폭은 {detail}였다.", ""])
    (OUT / "Representative_Cards.md").write_text("\n".join(text))
    pd.DataFrame(selected).to_csv(OUT/"Representative_Cards.csv",index=False,encoding="utf-8-sig")
    pd.concat(series, ignore_index=True).to_csv(OUT/"Representative_Price_Paths.csv",index=False,encoding="utf-8-sig")
