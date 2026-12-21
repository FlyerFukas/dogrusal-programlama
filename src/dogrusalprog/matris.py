"""Simpleksin matris gösterimi (Bölüm 6) ve verilen en iyi tablodan okuma (ek örnek sorusu 1).

- x_B = B⁻¹ b; Zj - Cj = C_B B⁻¹ N - C_N (temel dışı sütunlar).
- Uygunluk (oran) koşulu: θ = min { (B⁻¹b)_i / (B⁻¹P_j)_i : (B⁻¹P_j)_i > 0 }.
- `tablodan_oku`: en iyi tablo verildiğinde çözüm, alternatif çözüm varlığı, gölge fiyatlar ve bir kaynak
  değişiminin etkisini hesaplar (B⁻¹ aylak sütunlarından okunur).
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any, Sequence

from .ortak import Sonuc, Varsayim, kesir, kesir_metni
from .tablo import ters_matris

__all__ = ["temel_cozum", "indirgenmis_maliyetler", "oran_testi", "tablodan_oku"]


def _M(A: Sequence[Sequence[Any]]) -> list[list[Fraction]]:
    return [[kesir(v) for v in r] for r in A]


def temel_cozum(A: Sequence[Sequence[Any]], b: Sequence[Any], temel: Sequence[int]) -> dict:
    """Temel sütun indisleri verildiğinde B, B⁻¹ ve x_B = B⁻¹b."""
    A_ = _M(A)
    b_ = [kesir(v) for v in b]
    B = [[r[j] for j in temel] for r in A_]
    Binv = ters_matris(B)
    xB = [sum(Binv[i][k] * b_[k] for k in range(len(b_))) for i in range(len(temel))]
    return {"B": B, "B_ters": Binv, "xB": xB, "uygun": all(v >= 0 for v in xB)}


def indirgenmis_maliyetler(A: Sequence[Sequence[Any]], c: Sequence[Any], temel: Sequence[int]) -> dict[int, Fraction]:
    """Temel dışı her j için Zj - Cj = C_B B⁻¹ P_j - C_j."""
    A_ = _M(A)
    c_ = [kesir(v) for v in c]
    Binv = ters_matris([[r[j] for j in temel] for r in A_])
    cB = [c_[j] for j in temel]
    y = [sum(cB[i] * Binv[i][k] for i in range(len(temel))) for k in range(len(A_))]
    return {j: sum(y[k] * A_[k][j] for k in range(len(A_))) - c_[j] for j in range(len(c_)) if j not in temel}


def oran_testi(A: Sequence[Sequence[Any]], b: Sequence[Any], temel: Sequence[int], giren: int) -> dict:
    """Giren sütun için α = B⁻¹P_j, oranlar ve θ; çıkan temel değişkenin indisi."""
    tc = temel_cozum(A, b, temel)
    A_ = _M(A)
    Pj = [r[giren] for r in A_]
    alfa = [sum(tc["B_ters"][i][k] * Pj[k] for k in range(len(Pj))) for i in range(len(temel))]
    oranlar = [tc["xB"][i] / alfa[i] if alfa[i] > 0 else None for i in range(len(temel))]
    gecerli = [o for o in oranlar if o is not None]
    if not gecerli:
        return {"alfa": alfa, "oranlar": oranlar, "theta": None, "cikan": None, "sinirsiz": True}
    theta = min(gecerli)
    r = oranlar.index(theta)
    return {"alfa": alfa, "oranlar": oranlar, "theta": theta, "cikan": temel[r], "satir": r, "sinirsiz": False}


def tablodan_oku(
    amac: str,
    temel: Sequence[str],
    cb: Sequence[Any],
    sutunlar: Sequence[str],
    govde: Sequence[Sequence[Any]],
    cv: Sequence[Any],
    c: Sequence[Any],
    aylak_sutunlari: Sequence[str],
    kaynak_degisimi: dict[str, Any] | None = None,
) -> Sonuc:
    """Verilmiş bir en iyi simpleks tablosunu yorumlar.

    aylak_sutunlari: sırasıyla 1., 2., ... kısıtın aylak değişkeni (başlangıçtaki birim matris).
    kaynak_degisimi: {aylak_sütunu: Δb} (ör. C kaynağı 3 → 10 için {"x7": 7}).
    Tablo kendi içinde tutarlı mı (Zj = C_B · sütun) da denetlenir: not hatası yakalamak için.
    """
    G = _M(govde)
    cb_ = [kesir(v) for v in cb]
    c_ = [kesir(v) for v in c]
    cv_ = [kesir(v) for v in cv]
    zj = [sum(cb_[i] * G[i][j] for i in range(len(temel))) for j in range(len(sutunlar))]
    zc = [z - cj for z, cj in zip(zj, c_)]
    en_iyi = all((v >= 0) if amac == "enb" else (v <= 0) for v in zc)
    temel_disi_sifir = [s for s, v in zip(sutunlar, zc) if s not in temel and v == 0]
    z = sum(a * b for a, b in zip(cb_, cv_))
    golge = {s: zc[sutunlar.index(s)] for s in aylak_sutunlari}
    v = [Varsayim("en iyilik", en_iyi, "tüm Zj - Cj en iyi işaretinde" if en_iyi else "Zj - Cj satırında en iyi olmayan değer var"),
         Varsayim("uygunluk", all(x >= 0 for x in cv_), "tüm ÇV ≥ 0"),
         Varsayim("tek çözüm", not temel_disi_sifir, "temel dışı Zj - Cj = 0 yok: alternatif çözüm yok" if not temel_disi_sifir else f"Zj - Cj = 0 olan temel dışı: {', '.join(temel_disi_sifir)}")]
    ek: dict[str, Any] = {"x": dict(zip(temel, cv_)), "z": z, "zj": dict(zip(sutunlar, zj)), "zc": dict(zip(sutunlar, zc)), "golge_fiyat": golge}
    yorum = f"Z = {kesir_metni(z)}; " + ", ".join(f"{t} = {kesir_metni(x)}" for t, x in zip(temel, cv_))
    if kaynak_degisimi:
        yeni = list(cv_)
        dz = Fraction(0)
        for s, d in kaynak_degisimi.items():
            d = kesir(d)
            k = sutunlar.index(s)
            yeni = [x + d * G[i][k] for i, x in enumerate(yeni)]
            dz += d * golge[s]
        uygun = all(x >= 0 for x in yeni)
        ek.update(yeni_cv=dict(zip(temel, yeni)), yeni_z=z + dz if uygun else None, dz=dz)
        v.append(Varsayim("değişim aralıkta", uygun, "yeni B⁻¹b ≥ 0: temel değişmedi" if uygun else "yeni B⁻¹b'de negatif: dual simpleksle yeniden çözülmeli"))
        yorum += (f". Kaynak değişimiyle Z {kesir_metni(z)} → {kesir_metni(z + dz)} (artış {kesir_metni(dz)})" if uygun else ". Kaynak değişimi temeli bozuyor; yeniden çözün")
    return Sonuc("En iyi tablodan okuma", z, yorum + ".", istatistik_adi=f"Z{amac}", varsayimlar=v, ek=ek)
