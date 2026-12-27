"""QMOOD kalite nitelikleri (Bansiya ve Davis, 2002) ve toplam kalite indeksi."""
from __future__ import annotations

from typing import Dict, List

# Kalite niteliği ağırlıkları (metrik adlarıyla)
WEIGHTS: Dict[str, Dict[str, float]] = {
    "Reusability": {"DCC": -0.25, "CAM": 0.25, "CIS": 0.5, "DSC": 0.5},
    "Flexibility": {"DAM": 0.25, "DCC": -0.25, "MOA": 0.5, "NOP": 0.5},
    "Understandability": {"ANA": -0.33, "DAM": 0.33, "DCC": -0.33, "CAM": 0.33, "NOP": -0.33, "NOM": -0.33, "DSC": -0.33},
    "Functionality": {"CAM": 0.12, "NOP": 0.22, "CIS": 0.22, "DSC": 0.22, "NOH": 0.22},
    "Extendibility": {"ANA": 0.5, "DCC": -0.5, "MFA": 0.5, "NOP": 0.5},
    "Effectiveness": {"ANA": 0.2, "DAM": 0.2, "MOA": 0.2, "MFA": 0.2, "NOP": 0.2},
}

ATTRIBUTES: List[str] = list(WEIGHTS)


def normalize(values: Dict[str, float], baseline: Dict[str, float]) -> Dict[str, float]:
    """Her tasarım özelliğini taban sürümdeki değerine böler."""
    out = {}
    for k, v in values.items():
        b = baseline[k]
        if b == 0:
            raise ValueError(f"Taban sürümde {k} sıfır; normalizasyon yapılamaz")
        out[k] = v / b
    return out


def quality_attributes(normalized: Dict[str, float]) -> Dict[str, float]:
    attrs = {a: sum(w * normalized[m] for m, w in ws.items()) for a, ws in WEIGHTS.items()}
    attrs["TQI"] = sum(attrs[a] for a in ATTRIBUTES)
    return attrs


def tqi_weights() -> Dict[str, float]:
    """Bir tasarım özelliğinin TQI içindeki toplam ağırlığı (altı nitelikteki ağırlıklarının toplamı)."""
    total: Dict[str, float] = {}
    for ws in WEIGHTS.values():
        for m, w in ws.items():
            total[m] = total.get(m, 0.0) + w
    return total


def tqi_contributions(normalized: Dict[str, float]) -> Dict[str, float]:
    """TQI'nin taban sürüme göre değişiminin tasarım özelliklerine ayrıştırılması.

    TQI doğrusal olduğu için değişim, her özelliğin toplam ağırlığı ile normalize
    değerinin 1'den sapmasının çarpımlarının toplamına eşittir.
    """
    return {m: w * (normalized[m] - 1.0) for m, w in tqi_weights().items()}
