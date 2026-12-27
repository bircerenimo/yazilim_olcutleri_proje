"""Tüm sürümler için metrikleri çıkarır, QMOOD tasarım özelliklerini ve kalite niteliklerini hesaplar.

Çıktılar:
  data/metrics/ours/<sürüm>.csv              sınıf düzeyi metrikler
  results/version_summary.csv                sürüm başına dosya, satır ve tür sayıları
  results/design_properties.csv              ham tasarım özellikleri
  results/design_properties_normalized.csv   taban sürüme (ilk satır) göre normalize değerler
  results/quality_attributes.csv             altı kalite niteliği, TQI ve DSC ile NOH sabitken TQI (TQI_size_neutral)
  results/tqi_contributions.csv              TQI değişiminin tasarım özelliklerine ayrıştırılması

TQI_size_neutral sütunu, DSC ve NOH katkılarının taban sürümde sabitlendiği
duyarlılık hesabıdır. Diğer metriklerdeki boyut etkilerini ortadan kaldırmaz.
"""
from __future__ import annotations

import csv
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from qmood.javaparse import parse_errors, parse_tree  # noqa: E402
from qmood.metrics import DESIGN_PROPERTIES, compute, design_properties  # noqa: E402
from qmood.model import ATTRIBUTES, normalize, quality_attributes, tqi_contributions  # noqa: E402


def versions():
    with open(ROOT / "data" / "versions.csv", newline="") as f:
        return [row["version"] for row in csv.DictReader(f)]


def write_csv(path: Path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def fmt(x):
    return round(x, 6) if isinstance(x, float) else x


def main():
    summary, raw, norm, qual, contribs = [], [], [], [], []
    baseline = None
    # Kaynak yokken veya sözdizimi hatası varken eski sonuçların üzerine yazma.
    for v in versions():
        src = ROOT / "data" / "raw" / v / "src"
        if not any(src.rglob("*.java")):
            raise ValueError(f"{v}: Java kaynak dosyası bulunamadı: {src}")
        errors = parse_errors(src)
        if errors:
            raise ValueError(f"{v}: ayrıştırma hataları: {errors}")
    for v in versions():
        src = ROOT / "data" / "raw" / v / "src"
        files = sorted(src.rglob("*.java"))
        loc = sum(1 for p in files for line in p.read_text(encoding="utf-8").splitlines() if line.strip())
        errors = parse_errors(src)
        types = parse_tree(src)
        classes = compute(types)
        kinds = Counter(c.kind for c in classes)

        rows = [{k: fmt(val) for k, val in asdict(c).items()} for c in classes]
        write_csv(ROOT / "data" / "metrics" / "ours" / f"{v}.csv", rows, list(rows[0]))

        summary.append({
            "version": v, "java_files": len(files), "non_blank_loc": loc, "parse_errors": len(errors),
            "types": len(classes), "classes": kinds["class"], "interfaces": kinds["interface"],
            "enums": kinds["enum"], "records": kinds["record"],
        })

        dp = design_properties(classes)
        baseline = baseline or dp
        nd = normalize(dp, baseline)
        qa = quality_attributes(nd)
        contrib = tqi_contributions(nd)
        size_part = contrib["DSC"] + contrib["NOH"]
        raw.append({"version": v, **{k: fmt(dp[k]) for k in DESIGN_PROPERTIES}})
        norm.append({"version": v, **{k: fmt(nd[k]) for k in DESIGN_PROPERTIES}})
        qual.append({"version": v, **{k: fmt(qa[k]) for k in ATTRIBUTES + ["TQI"]},
                     "TQI_size_neutral": fmt(qa["TQI"] - size_part)})
        contribs.append({"version": v, **{k: fmt(contrib[k]) for k in DESIGN_PROPERTIES},
                         "total_change": fmt(qa["TQI"] - qual[0]["TQI"])})
        print(f"{v}: {len(files)} dosya, {len(classes)} tür, TQI={qa['TQI']:.3f}")

    out = ROOT / "results"
    write_csv(out / "version_summary.csv", summary, list(summary[0]))
    write_csv(out / "design_properties.csv", raw, ["version"] + DESIGN_PROPERTIES)
    write_csv(out / "design_properties_normalized.csv", norm, ["version"] + DESIGN_PROPERTIES)
    write_csv(out / "quality_attributes.csv", qual, ["version"] + ATTRIBUTES + ["TQI", "TQI_size_neutral"])
    write_csv(out / "tqi_contributions.csv", contribs, ["version"] + DESIGN_PROPERTIES + ["total_change"])


if __name__ == "__main__":
    main()
