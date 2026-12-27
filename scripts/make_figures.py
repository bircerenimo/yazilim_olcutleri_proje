"""results/ altındaki CSV dosyalarından grafikleri PDF (vektör) ve PNG olarak üretir.

Serilerin renk dışında da ayırt edilebilmesi için her seri farklı bir işaretçiyle çizilir.
"""
from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = RES / "figures"

SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300"]
MARKERS = ["o", "s", "^", "D", "v", "P"]
INK, INK2, GRID = "#1f1f1e", "#5f5e58", "#e4e3de"
POS, NEG = "#2a78d6", "#e34948"

ATTR_TR = {
    "Reusability": "Yeniden kullanılabilirlik",
    "Flexibility": "Esneklik",
    "Understandability": "Anlaşılabilirlik",
    "Functionality": "İşlevsellik",
    "Extendibility": "Genişletilebilirlik",
    "Effectiveness": "Etkinlik",
}


def tr_num(v, fmt="{:.2f}"):
    """Türkçe yazım: ondalık ayırıcı virgül, eksi işareti tipografik."""
    return fmt.format(v).replace(".", ",").replace("-", "−")


TR_TICKS = matplotlib.ticker.FuncFormatter(lambda v, _: tr_num(v, "{:g}"))


def read(name):
    with open(RES / name, newline="") as f:
        return list(csv.DictReader(f))


def style(ax):
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
        ax.spines[s].set_linewidth(0.6)
    ax.tick_params(colors=INK2, labelsize=7, width=0.6)


def mark_v1(ax, versions):
    i = versions.index("1.0.0")
    ax.axvline(i, color=INK2, linewidth=0.6, linestyle=(0, (3, 3)))
    ax.text(i + 0.06, ax.get_ylim()[1], "1.0.0", color=INK2, fontsize=6.5, va="top")


def save(fig, stem):
    OUT.mkdir(parents=True, exist_ok=True)
    # Üretim tarihi yazılmaz; aynı veriden her çalıştırmada aynı dosya çıkar.
    fig.savefig(OUT / f"{stem}.pdf", bbox_inches="tight", metadata={"CreationDate": None})
    fig.savefig(OUT / f"{stem}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def quality_attributes():
    rows = read("quality_attributes.csv")
    versions = [r["version"] for r in rows]
    x = range(len(versions))
    fig, ax = plt.subplots(figsize=(3.5, 2.55))
    for i, (attr, label) in enumerate(ATTR_TR.items()):
        y = [float(r[attr]) for r in rows]
        ax.plot(x, y, color=SERIES[i], linewidth=1.4, marker=MARKERS[i], markersize=3.6,
                markeredgecolor="white", markeredgewidth=0.5, label=label)
    ax.axhline(0, color=INK2, linewidth=0.6)
    ax.set_xticks(list(x))
    ax.set_xticklabels(versions, rotation=0, fontsize=6.5)
    ax.set_ylabel("Normalize değer", fontsize=7, color=INK)
    style(ax)
    ax.yaxis.set_major_formatter(TR_TICKS)
    mark_v1(ax, versions)
    ax.legend(fontsize=6, frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.12),
              handlelength=1.8, columnspacing=1.0, labelcolor=INK)
    save(fig, "kalite_nitelikleri")


def tqi():
    rows = read("quality_attributes.csv")
    versions = [r["version"] for r in rows]
    x = list(range(len(versions)))
    series = [("TQI", "TQI", SERIES[0], "o"), ("TQI_size_neutral", "DSC ve NOH sabit", SERIES[1], "s")]
    fig, ax = plt.subplots(figsize=(3.5, 2.1))
    for key, label, color, m in series:
        y = [float(r[key]) for r in rows]
        ax.plot(x, y, color=color, linewidth=1.6, marker=m, markersize=3.8, markeredgecolor="white",
                markeredgewidth=0.5, label=label)
        ax.annotate(tr_num(y[-1]), (x[-1], y[-1]), xytext=(4, 0), textcoords="offset points",
                    fontsize=6.5, color=INK, va="center")
    ax.set_xticks(x)
    ax.set_xticklabels(versions, fontsize=6.5)
    ax.set_ylabel("TQI", fontsize=7, color=INK)
    ax.set_xlim(-0.3, len(x) - 0.4)
    style(ax)
    ax.yaxis.set_major_formatter(TR_TICKS)
    mark_v1(ax, versions)
    ax.legend(fontsize=6.5, frameon=False, loc="upper left", labelcolor=INK)
    save(fig, "tqi")


def contributions():
    rows = read("tqi_contributions.csv")
    last = rows[-1]
    props = ["DSC", "NOH", "ANA", "DAM", "DCC", "CAM", "MOA", "MFA", "NOP", "CIS", "NOM"]
    vals = [float(last[p]) for p in props]
    order = sorted(range(len(props)), key=lambda i: vals[i])
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    ys = range(len(order))
    for yi, i in zip(ys, order):
        v = vals[i]
        ax.barh(yi, v, height=0.62, color=POS if v >= 0 else NEG, edgecolor="white", linewidth=0.8)
        ax.text(v + (0.03 if v >= 0 else -0.03), yi, tr_num(v, "{:+.2f}"), va="center",
                ha="left" if v >= 0 else "right", fontsize=6.3, color=INK)
    ax.set_yticks(list(ys))
    ax.set_yticklabels([props[i] for i in order], fontsize=6.5)
    ax.axvline(0, color=INK2, linewidth=0.6)
    lo, hi = min(vals), max(vals)
    ax.set_xlim(lo - 0.55, hi + 0.4)
    ax.set_xlabel(f"TQI değişimine katkı ({rows[0]['version']} → {last['version']})", fontsize=7, color=INK)
    style(ax)
    ax.xaxis.set_major_formatter(TR_TICKS)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=0.6)
    save(fig, "tqi_katkilari")


if __name__ == "__main__":
    plt.rcParams["font.family"] = "DejaVu Sans"
    quality_attributes()
    tqi()
    contributions()
    print("Grafikler:", ", ".join(sorted(p.name for p in OUT.glob("*.pdf"))))
