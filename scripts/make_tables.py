"""results/ altındaki CSV dosyalarından LaTeX tabloları üretir.

Rakamlar elle kopyalanmadığı için tablo ile veri arasında tutarsızlık oluşmaz.
Çıktı klasörü: results/tables/
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = RES / "tables"

ATTR_TR = [
    ("Reusability", "Yeniden kullanılabilirlik"),
    ("Flexibility", "Esneklik"),
    ("Understandability", "Anlaşılabilirlik"),
    ("Functionality", "İşlevsellik"),
    ("Extendibility", "Genişletilebilirlik"),
    ("Effectiveness", "Etkinlik"),
]
PROPS = ["DSC", "NOH", "ANA", "DAM", "DCC", "CAM", "MOA", "MFA", "NOP", "CIS", "NOM"]


def read(name):
    with open(RES / name, newline="") as f:
        return list(csv.DictReader(f))


def num(x, d=3):
    s = f"{float(x):.{d}f}".replace(".", "{,}")
    return s.replace("-", "$-$")


def write(name, body):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(body, encoding="utf-8")


def version_summary():
    rows = read("version_summary.csv")
    with open(ROOT / "data" / "versions.csv", newline="") as f:
        dates = {r["version"]: r["release_date"] for r in csv.DictReader(f)}
    lines = []
    for r in rows:
        y, m, d = dates[r["version"]].split("-")
        lines.append(f"{r['version']} & {d}.{m}.{y} & {r['java_files']} & {int(r['non_blank_loc']):,} & "
                     f"{r['types']} & {r['classes']}/{r['interfaces']}/{r['enums']}/{r['records']} \\\\".replace(",", "."))
    body = "\n".join([
        r"\begin{table}[!t]",
        r"\centering",
        r"\caption{İncelenen sürümler ve çekirdek modüllerin büyüklüğü}",
        r"\label{tab:surumler}",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{3.5pt}",
        r"\begin{tabular}{|l|c|r|r|r|c|}",
        r"\hline",
        r"\textbf{Sürüm} & \textbf{Tarih} & \textbf{Dosya} & \textbf{Satır} & \textbf{Tür} & \textbf{S/A/E/R} \\",
        r"\hline",
        *lines,
        r"\hline",
        r"\end{tabular}",
        r"\\[2pt]\parbox{\columnwidth}{\scriptsize Satır: boş olmayan kaynak satırı. S/A/E/R: sınıf, arayüz, enum ve record sayısı.}",
        r"\end{table}",
        "",
    ])
    write("surumler.tex", body)


def design_properties():
    rows = read("design_properties.csv")
    versions = [r["version"] for r in rows]
    lines = []
    for p in PROPS:
        cells = [str(int(float(r[p]))) if p in ("DSC", "NOH") else num(r[p]) for r in rows]
        lines.append(f"{p} & " + " & ".join(cells) + r" \\")
    head = " & ".join(rf"\textbf{{{v}}}" for v in versions)
    body = "\n".join([
        r"\begin{table}[!t]",
        r"\centering",
        r"\caption{Sürümlere göre tasarım özelliklerinin ham değerleri}",
        r"\label{tab:ozellikler}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{2.2pt}",
        r"\begin{tabular}{|l|" + "r" * len(versions) + "|}",
        r"\hline",
        rf"\textbf{{Metrik}} & {head} \\",
        r"\hline",
        *lines,
        r"\hline",
        r"\end{tabular}",
        r"\end{table}",
        "",
    ])
    write("ozellikler.tex", body)


def quality_attributes():
    rows = read("quality_attributes.csv")
    versions = [r["version"] for r in rows]
    lines = []
    for key, label in ATTR_TR:
        lines.append(f"{label} & " + " & ".join(num(r[key], 2) for r in rows) + r" \\")
    lines.append(r"\hline")
    lines.append(r"\textbf{TQI} & " + " & ".join(rf"\textbf{{{num(r['TQI'], 2)}}}" for r in rows) + r" \\")
    lines.append(r"TQI (DSC ve NOH sabit) & " + " & ".join(num(r["TQI_size_neutral"], 2) for r in rows) + r" \\")
    head = " & ".join(rf"\textbf{{{v}}}" for v in versions)
    body = "\n".join([
        r"\begin{table*}[!t]",
        r"\centering",
        r"\caption{Normalize tasarım özelliklerinden hesaplanan kalite nitelikleri ve TQI (taban: 0.24.0)}",
        r"\label{tab:nitelikler}",
        r"\footnotesize",
        r"\begin{tabular}{|l|" + "r" * len(versions) + "|}",
        r"\hline",
        rf"\textbf{{Kalite niteliği}} & {head} \\",
        r"\hline",
        *lines,
        r"\hline",
        r"\end{tabular}",
        r"\end{table*}",
        "",
    ])
    write("nitelikler.tex", body)


def crosscheck():
    rows = read("crosscheck.csv")
    labels = {
        "NOM": "Metot sayısı (yapıcılar dâhil)",
        "ALAN": "Alan sayısı",
        "CIS": "Public metot sayısı (yapıcılar dâhil)",
        "DIT": "Kalıtım derinliği (DIT)",
        "DCC~CBO": "DCC ile CBO",
    }
    lines = []
    for metric, label in labels.items():
        sel = [r for r in rows if r["metric"] == metric]
        sp = [float(r["spearman"]) for r in sel]
        if metric == "DCC~CBO":
            agree = "--"
        else:
            ag = [float(r["agreement_pct"]) for r in sel]
            agree = f"{num(min(ag), 1)}--{num(max(ag), 1)}"
        lo, hi = num(min(sp), 2), num(max(sp), 2)
        rho = lo if lo == hi else f"{lo}--{hi}"
        lines.append(f"{label} & {agree} & {rho} \\\\")
    matched = [int(r["matched"]) for r in rows if r["metric"] == "NOM"]
    ours = [int(r["ours_types"]) for r in rows if r["metric"] == "NOM"]
    body = "\n".join([
        r"\begin{table}[!t]",
        r"\centering",
        r"\caption{Çıkarıcı ile CK aracının sınıf düzeyinde karşılaştırılması (yedi sürüm)}",
        r"\label{tab:capraz}",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{3pt}",
        r"\begin{tabular}{|l|c|c|}",
        r"\hline",
        r"\textbf{Ölçüm} & \textbf{Bire bir aynı (\%)} & \textbf{Spearman $\rho$} \\",
        r"\hline",
        *lines,
        r"\hline",
        r"\end{tabular}",
        r"\\[2pt]\parbox{\columnwidth}{\scriptsize Aralıklar yedi sürümdeki en düşük ve en yüksek değerlerdir. "
        rf"Eşleşen tür sayısı: {min(matched)}--{max(matched)} (her sürümde çıkarıcının bulduğu türlerin en az "
        rf"\%{math.floor(100 * min(m / o for m, o in zip(matched, ours)))}'si).}}",
        r"\end{table}",
        "",
    ])
    write("capraz.tex", body)


if __name__ == "__main__":
    version_summary()
    design_properties()
    quality_attributes()
    crosscheck()
    print("Tablolar:", ", ".join(sorted(p.name for p in OUT.glob("*.tex"))))
