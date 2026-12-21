"""Primal modelin duali ve dualite denetimleri (Bölüm 5).

Dual kurma kuralları (klasik tablosunun genel hali):

| Primal enb | Dual enk |      | Primal enk | Dual enb |
|---|---|---|---|---|
| i. kısıt ≤ | y_i ≥ 0 | | i. kısıt ≥ | y_i ≥ 0 |
| i. kısıt ≥ | y_i ≤ 0 | | i. kısıt ≤ | y_i ≤ 0 |
| i. kısıt = | y_i serbest | | i. kısıt = | y_i serbest |
| x_j ≥ 0 | j. dual kısıt ≥ c_j | | x_j ≥ 0 | j. dual kısıt ≤ c_j |
| x_j ≤ 0 | ≤ c_j | | x_j ≤ 0 | ≥ c_j |
| x_j serbest | = c_j | | x_j serbest | = c_j |

kaynaktaki üç özel hal bu tablodan çıkar: kanonik primal → y ≥ 0 ve ≥ kısıtlar; standart (eşitlikli)
primal → y serbest; işaretçe sınırlandırılmamış primal → eşitlik kısıtlı dual.
"""

from __future__ import annotations

from .coz import coz
from .model import DPModeli, Kisit
from .ortak import Sonuc, Varsayim

__all__ = ["dual_kur", "dualite_denetle"]


def dual_kur(model: DPModeli, ad_oneki: str = "y") -> DPModeli:
    """Modelin dualini kurar. Dual değişkenler y1..ym, dual kısıtlar primal değişken adlarını taşır."""
    enb = model.amac == "enb"
    y_isaret = []
    for k in model.kisitlar:
        if k.isaret == "=":
            y_isaret.append("serbest")
        elif (k.isaret == "<=") == enb:
            y_isaret.append(">=0")
        else:
            y_isaret.append("<=0")
    kisitlar = []
    for j, (ad, s) in enumerate(zip(model.degiskenler, model.isaretler)):
        kats = [k.katsayilar[j] for k in model.kisitlar]
        if s == "serbest":
            isaret = "="
        elif (s == ">=0") == enb:
            isaret = ">="
        else:
            isaret = "<="
        kisitlar.append(Kisit(kats, isaret, model.c[j], ad))
    return DPModeli(
        "enk" if enb else "enb",
        [k.sag for k in model.kisitlar],
        kisitlar,
        degiskenler=[f"{ad_oneki}{i + 1}" for i in range(model.m)],
        isaretler=y_isaret,
        ad=f"{model.ad} duali".strip(),
    )


def dualite_denetle(model: DPModeli, tol: float = 1e-6) -> Sonuc:
    """Primal ve duali ayrı ayrı çözer; güçlü dualite ve tamamlayıcı aylaklığı denetler.

    Ayrıca primalin gölge fiyatlarının dualin en iyi çözümüne eşit olduğunu gösterir (Bölüm 5 Kural 1-2).
    """
    d = dual_kur(model)
    p_cz, d_cz = coz(model, alternatif_denetle=False), coz(d, alternatif_denetle=False)
    v: list[Varsayim] = []
    ek = {"primal_durum": p_cz.durum, "dual_durum": d_cz.durum, "dual_model": str(d)}
    if p_cz.durum == "en_iyi" and d_cz.durum == "en_iyi":
        fark = abs(p_cz.z - d_cz.z)
        v.append(Varsayim("güçlü dualite", fark <= tol * max(1, abs(p_cz.z)), f"Z_primal = {p_cz.z:.6g}, Z_dual = {d_cz.z:.6g}"))
        y = [d_cz.x[f"y{i + 1}"] for i in range(model.m)]
        gf = [p_cz.golge_fiyat[k.ad] for k in model.kisitlar]
        v.append(Varsayim("gölge fiyat = dual çözüm", all(abs(a - b) <= 1e-6 * max(1, abs(a)) for a, b in zip(y, gf)),
                          "primal gölge fiyatları ile dualin en iyi y değerleri" + (" aynı" if y == gf else f": {gf} / {y}"),
                          "alternatif dual çözümler olabilir (primal bozulmuşsa)"))
        ihlal = []
        for i, k in enumerate(model.kisitlar):
            if abs(y[i] * p_cz.aylak[k.ad]) > 1e-6:
                ihlal.append(f"y{i + 1}·aylak({k.ad})")
        for j, a in enumerate(model.degiskenler):
            if abs(p_cz.x[a] * d_cz.aylak[a]) > 1e-6:
                ihlal.append(f"{a}·dual aylak")
        v.append(Varsayim("tamamlayıcı aylaklık", not ihlal, "y_i · aylak_i = 0 ve x_j · dual aylak_j = 0" if not ihlal else "ihlal: " + ", ".join(ihlal)))
        ek.update(primal_x=p_cz.x, dual_y=d_cz.x, golge_fiyat=p_cz.golge_fiyat)
        yorum = f"Primal ve dual en iyi değerleri eşit (Z = {p_cz.z:.6g}); dual değişkenler kaynakların gölge fiyatlarıdır."
        return Sonuc("Dualite denetimi", p_cz.z, yorum, istatistik_adi="Z", varsayimlar=v, ek=ek)
    # özel durumlar (Bölüm 5, madde 4-5)
    beklenen = {("sinirsiz", "uygun_degil"), ("uygun_degil", "sinirsiz"), ("uygun_degil", "uygun_degil")}
    durum = (p_cz.durum, d_cz.durum)
    v.append(Varsayim("dualite özel durumu", durum in beklenen, f"primal: {p_cz.durum}, dual: {d_cz.durum}"))
    yorum = {
        ("sinirsiz", "uygun_degil"): "Primal sınırsız, dualin uygun çözümü yok (dualite kuramı madde 4).",
        ("uygun_degil", "sinirsiz"): "Primalin uygun çözümü yok, dual sınırsız (madde 5).",
        ("uygun_degil", "uygun_degil"): "Primal ve dual ikisi de uygun değil (kaynakta anılmayan, mümkün durum).",
    }.get(durum, f"Beklenmeyen durum çifti: {durum}.")
    return Sonuc("Dualite denetimi", None, yorum, varsayimlar=v, ek=ek)
