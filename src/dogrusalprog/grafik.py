"""İki değişkenli modellerde grafik yöntem (Bölüm 3): köşe noktaları, uygun bölgenin biçimi, eş kâr doğrusu.

`grafik_coz` uygun bölgenin tüm köşelerini kesin kesirle bulur ve amaç değerini her köşede hesaplar
(klasik "birinci yol"u). Bölgenin biçimini adlandırır: "bos", "nokta", "dogru_parcasi", "cokgen",
"sinirsiz". Amaç sınırsız mı, alternatif en iyiler var mı, hangi kısıtlar gereksiz: hepsini söyler.
`ciz` matplotlib varsa grafiği dosyaya yazar.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from itertools import combinations

from .coz import coz, gereksiz_kisitlar
from .model import DPModeli
from .ortak import Sonuc, Varsayim, kesir_metni

__all__ = ["GrafikCozum", "grafik_coz", "ciz"]


@dataclass
class GrafikCozum:
    model: DPModeli
    kosegenler: list[tuple[Fraction, Fraction]] = field(default_factory=list)  # köşeler, çevre sırasıyla
    degerler: list[Fraction] = field(default_factory=list)
    bolge: str = ""
    durum: str = ""  # en_iyi | sinirsiz | uygun_degil
    en_iyi_noktalar: list[tuple[Fraction, Fraction]] = field(default_factory=list)
    z: Fraction | float | None = None
    gereksiz: list[str] = field(default_factory=list)
    sonuc: Sonuc | None = None


def _dogrular(model: DPModeli) -> list[tuple[Fraction, Fraction, Fraction, str]]:
    """a·x1 + b·x2 = c doğruları: kısıtlar ve işaret koşullarının eksenleri."""
    d = [(k.katsayilar[0], k.katsayilar[1], k.sag, k.ad) for k in model.kisitlar]
    if model.isaretler[0] != "serbest":
        d.append((Fraction(1), Fraction(0), Fraction(0), f"{model.degiskenler[0]} = 0"))
    if model.isaretler[1] != "serbest":
        d.append((Fraction(0), Fraction(1), Fraction(0), f"{model.degiskenler[1]} = 0"))
    return d


def grafik_coz(model: DPModeli) -> GrafikCozum:
    """İki değişkenli modeli grafik yöntemle çözer (kesin kesir, köşe sayımı)."""
    if model.n != 2:
        raise ValueError("grafik yöntem iki karar değişkenli modeller içindir")
    gc = GrafikCozum(model=model)
    noktalar: list[tuple[Fraction, Fraction]] = []
    for (a1, b1, c1, _), (a2, b2, c2, _) in combinations(_dogrular(model), 2):
        det = a1 * b2 - a2 * b1
        if det == 0:
            continue
        x = (c1 * b2 - c2 * b1) / det
        y = (a1 * c2 - a2 * c1) / det
        if model.uygun_mu((x, y), tol=0) and (x, y) not in noktalar:
            noktalar.append((x, y))
    # çevre sırası: ağırlık merkezine göre açı
    if noktalar:
        import math
        mx = sum(p[0] for p in noktalar) / len(noktalar)
        my = sum(p[1] for p in noktalar) / len(noktalar)
        noktalar.sort(key=lambda p: math.atan2(float(p[1] - my), float(p[0] - mx)))
    gc.kosegenler = noktalar
    gc.degerler = [model.amac_degeri(p) for p in noktalar]

    cz = coz(model, alternatif_denetle=False)
    # bölge sınırlı mı: kutu yönlerinde en büyük / en küçük değerler sonlu mu
    sinirsiz_bolge = False
    if cz.durum != "uygun_degil":
        for c in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yon = model.kopya(amac="enb", c=list(c))
            if coz(yon, alternatif_denetle=False).durum == "sinirsiz":
                sinirsiz_bolge = True
                break
    if cz.durum == "uygun_degil" or (not noktalar and not sinirsiz_bolge):
        gc.bolge, gc.durum = "bos", "uygun_degil"
    else:
        if sinirsiz_bolge:
            gc.bolge = "sinirsiz"
        elif len(noktalar) == 1:
            gc.bolge = "nokta"
        elif len(noktalar) == 2 or _dogrusal_mi(noktalar):
            gc.bolge = "dogru_parcasi"
        else:
            gc.bolge = "cokgen"
        gc.durum = cz.durum
        if cz.durum == "en_iyi":
            en = max(gc.degerler) if model.amac == "enb" else min(gc.degerler)
            gc.z = en
            gc.en_iyi_noktalar = [p for p, v in zip(noktalar, gc.degerler) if v == en]
    gc.gereksiz = gereksiz_kisitlar(model) if gc.durum != "uygun_degil" else []
    gc.sonuc = _sonuc(gc)
    return gc


def _dogrusal_mi(n: list[tuple[Fraction, Fraction]]) -> bool:
    (x0, y0), (x1, y1) = n[0], n[1]
    return all((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0) == 0 for x, y in n[2:])


_BOLGE_ADI = {"bos": "boş küme", "nokta": "tek nokta", "dogru_parcasi": "doğru parçası", "cokgen": "konveks çokgen", "sinirsiz": "sınırsız bölge"}


def _sonuc(gc: GrafikCozum) -> Sonuc:
    v = [Varsayim("uygun bölge", gc.bolge != "bos", f"uygun bölge: {_BOLGE_ADI[gc.bolge]}", "kısıtların yönlerini denetleyin")]
    if gc.durum == "uygun_degil":
        return Sonuc("Grafik yöntem", None, "Kısıtların kesişimi boş küme: uygun çözüm yok.", varsayimlar=v, ek={"bolge": gc.bolge})
    v.append(Varsayim("sınırlı amaç", gc.durum != "sinirsiz", "amaç en iyi değere bir köşede ulaşıyor" if gc.durum != "sinirsiz" else "eş kâr doğrusu bölgeyi hiç terk etmiyor: amaç sınırsız"))
    if gc.durum == "sinirsiz":
        return Sonuc("Grafik yöntem", None, "Uygun bölge sınırsız ve amaç bu yönde sonsuza gidiyor.", varsayimlar=v, ek={"bolge": gc.bolge, "kosegenler": gc.kosegenler})
    v.append(Varsayim("tek en iyi köşe", len(gc.en_iyi_noktalar) == 1,
                      "en iyi değer tek köşede" if len(gc.en_iyi_noktalar) == 1 else "en iyi değer birden çok köşede: aradaki doğru parçasının tamamı en iyi"))
    if gc.gereksiz:
        v.append(Varsayim("gereksiz kısıt yok", False, "tek başına çıkarıldığında uygun bölgeyi değiştirmeyen kısıtlar: " + ", ".join(gc.gereksiz),
                          "her seferinde birini çıkarıp yeniden denetleyin (ikisi birbirini gerektiriyor olabilir)"))
    noktalar = "; ".join(f"({kesir_metni(p[0])}, {kesir_metni(p[1])})" for p in gc.en_iyi_noktalar)
    yorum = f"Uygun bölge {_BOLGE_ADI[gc.bolge]}; en iyi Z = {kesir_metni(gc.z)}, köşe(ler): {noktalar}."
    return Sonuc("Grafik yöntem", gc.z, yorum, istatistik_adi=f"Z{gc.model.amac}", varsayimlar=v,
                 ek={"bolge": gc.bolge, "kosegenler": gc.kosegenler, "degerler": gc.degerler, "en_iyi_noktalar": gc.en_iyi_noktalar, "gereksiz": gc.gereksiz})


def ciz(gc: GrafikCozum, dosya: str, kenar: float | None = None) -> str:
    """Uygun bölgeyi, kısıt doğrularını ve en iyi eş kâr doğrusunu PNG / SVG olarak yazar (matplotlib gerekir)."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as e:  # pragma: no cover
        raise ImportError("ciz() için matplotlib kurun: pip install matplotlib") from e
    import numpy as np

    model = gc.model
    pts = [(float(x), float(y)) for x, y in gc.kosegenler]
    ust = kenar or max([1.0] + [abs(v) * 1.3 for p in pts for v in p] + [float(k.sag) / max(abs(float(a)) for a in k.katsayilar if a != 0) for k in model.kisitlar if any(k.katsayilar)])
    fig, ax = plt.subplots(figsize=(6, 6))
    xs = np.linspace(-0.05 * ust, ust, 400)
    for k in model.kisitlar:
        a, b = float(k.katsayilar[0]), float(k.katsayilar[1])
        if b != 0:
            ax.plot(xs, (float(k.sag) - a * xs) / b, label=f"{k.ad}")
        elif a != 0:
            ax.axvline(float(k.sag) / a, label=f"{k.ad}")
    if len(pts) >= 3 and gc.bolge != "sinirsiz":
        ax.fill(*zip(*pts), alpha=0.25, color="tab:gray", label="uygun bölge")
    for p in gc.en_iyi_noktalar:
        ax.plot(float(p[0]), float(p[1]), "o", color="tab:red", markersize=8)
    if gc.z is not None:
        c1, c2 = float(model.c[0]), float(model.c[1])
        if c2 != 0:
            ax.plot(xs, (float(gc.z) - c1 * xs) / c2, "--", color="tab:red", label=f"Z = {float(gc.z):.4g}")
    ax.set_xlim(-0.05 * ust, ust)
    ax.set_ylim(-0.05 * ust, ust)
    ax.set_xlabel(model.degiskenler[0])
    ax.set_ylabel(model.degiskenler[1])
    ax.legend(loc="upper right", fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(dosya, dpi=120)
    plt.close(fig)
    return dosya
