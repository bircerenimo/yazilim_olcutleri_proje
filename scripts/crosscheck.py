"""Çıkarıcının ürettiği sınıf düzeyi sayımları CK aracının çıktısıyla karşılaştırır.

Karşılaştırılan çiftler (NOM ve ALAN'da birebir eşleşme beklenir. CIS ve DIT'te tanım farkı
vardır: CK, açıkça public yazılmamış arayüz metotlarını saymaz ve DIT'e proje dışındaki üst
sınıfları da katar):
  NOM  : yapıcılar dahil metot sayısı        <-> CK totalMethodsQty
  CIS  : yapıcılar dahil public metot sayısı <-> CK publicMethodsQty
  ALAN : alan sayısı                         <-> CK totalFieldsQty
  DIT  : proje içi extends derinliği         <-> CK dit - 1 (CK, java.lang.Object'i de sayar)
Ayrıca tanımı farklı olan DCC ile CK'nın CBO metriği arasındaki sıra korelasyonu (Spearman) verilir.

Çıktı: results/crosscheck.csv ve results/crosscheck_mismatches.csv
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PAIRS = [
    ("NOM", "nom_with_ctors", "totalMethodsQty", 0),
    ("CIS", "public_with_ctors", "publicMethodsQty", 0),
    ("ALAN", "n_fields", "totalFieldsQty", 0),
    ("DIT", "dit", "dit", -1),
]


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def spearman(xs, ys):
    rx, ry = ranks(xs), ranks(ys)
    n = len(xs)
    mx, my = sum(rx) / n, sum(ry) / n
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    vx = sum((a - mx) ** 2 for a in rx) ** 0.5
    vy = sum((b - my) ** 2 for b in ry) ** 0.5
    return cov / (vx * vy) if vx and vy else float("nan")


def load(path, key):
    with open(path, newline="") as f:
        return {key(r): r for r in csv.DictReader(f)}


def main():
    with open(ROOT / "data" / "versions.csv", newline="") as f:
        versions = [r["version"] for r in csv.DictReader(f)]
    rows, mismatches = [], []
    for v in versions:
        ours = load(ROOT / "data" / "metrics" / "ours" / f"{v}.csv", lambda r: r["fqn"])
        ck_all = load(ROOT / "data" / "metrics" / "ck" / v / "class.csv", lambda r: r["class"].replace("$", "."))
        ck = {k: r for k, r in ck_all.items() if r["type"] != "anonymous"}
        common = sorted(set(ours) & set(ck))
        only_ours = sorted(set(ours) - set(ck))
        only_ck = sorted(set(ck) - set(ours))
        base = {"version": v, "ours_types": len(ours), "ck_types": len(ck), "matched": len(common),
                "only_ours": len(only_ours), "only_ck": len(only_ck)}
        for name, ok, ck_key, offset in PAIRS:
            agree = 0
            for c in common:
                a = int(float(ours[c][ok]))
                b = int(float(ck[c][ck_key])) + offset
                if a == b:
                    agree += 1
                else:
                    mismatches.append({"version": v, "metric": name, "class": c, "ours": a, "ck": b})
            rows.append({**base, "metric": name, "agreement_pct": round(100 * agree / len(common), 2),
                         "spearman": round(spearman([float(ours[c][ok]) for c in common],
                                                    [float(ck[c][ck_key]) for c in common]), 4)})
        rows.append({**base, "metric": "DCC~CBO", "agreement_pct": "",
                     "spearman": round(spearman([float(ours[c]["dcc"]) for c in common],
                                                [float(ck[c]["cbo"]) for c in common]), 4)})
        print(f"{v}: eşleşen {len(common)}, yalnız bizde {len(only_ours)}, yalnız CK'da {len(only_ck)}"
              + (f" (ör. {only_ours[:2]} / {only_ck[:2]})" if only_ours or only_ck else ""))
    out = ROOT / "results"
    with open(out / "crosscheck.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(out / "crosscheck_mismatches.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["version", "metric", "class", "ours", "ck"])
        w.writeheader()
        w.writerows(mismatches)


if __name__ == "__main__":
    sys.exit(main())
