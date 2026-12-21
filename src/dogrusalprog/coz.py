"""Gerçek boyutlu problemler için çözücü sarmalayıcı (SciPy HiGHS) ve model denetimleri.

`coz(model)` HiGHS'in ikili simpleks / iç nokta çözücüsünü kullanır; sonuç klasik işaret kurallarıyla raporlanır:

- golge_fiyat[k] = dZ / db_k: kısıtın sağ tarafı bir birim artarsa en iyi Z'nin değişimi
  (en büyüklemede ≤ kaynak için ≥ 0, en küçüklemede ≥ gereksinim için ≥ 0).
- indirgenmis[x] = klasik Zj - Cj değeri = -dZ/dx_j: temel dışı bir değişken bir birim zorlanırsa Z'nin
  ters işaretli değişimi (en büyüklemede ≥ 0, en küçüklemede ≤ 0).
- aylak[k]: ≤ kısıtta kullanılmayan kaynak, ≥ kısıtta gereksinimin aşılan kısmı (artık).

Tamsayı istenirse (`tamsayi=True` ya da değişken adları listesi) `scipy.optimize.milp` kullanılır; dual
değerler tamsayı problemde tanımlı olmadığı için raporlanmaz.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Sequence

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp

from .model import DPModeli
from .ortak import Sonuc, Varsayim

__all__ = ["DPCozumu", "coz", "gereksiz_kisitlar", "alternatif_araliklari", "TOL"]

TOL = 1e-9


@dataclass
class DPCozumu:
    """HiGHS çözümünün kaydı. durum: "en_iyi" | "uygun_degil" | "sinirsiz" | "hata"."""

    model: DPModeli
    durum: str
    z: float | None = None
    x: dict[str, float] = field(default_factory=dict)
    aylak: dict[str, float] = field(default_factory=dict)
    golge_fiyat: dict[str, float] = field(default_factory=dict)
    indirgenmis: dict[str, float] = field(default_factory=dict)
    baglayici: list[str] = field(default_factory=list)
    alternatif: dict[str, tuple[float, float]] | None = None
    tamsayi: list[str] = field(default_factory=list)
    mesaj: str = ""
    sonuc: Sonuc | None = None

    def x_dizi(self) -> np.ndarray:
        return np.array([self.x[a] for a in self.model.degiskenler])


def _sinirlar(model: DPModeli) -> list[tuple[float | None, float | None]]:
    return [(0, None) if s == ">=0" else (None, 0) if s == "<=0" else (None, None) for s in model.isaretler]


def _matrisler(model: DPModeli):
    A_ub, b_ub, A_eq, b_eq, kaynak_ub, kaynak_eq = [], [], [], [], [], []
    for i, k in enumerate(model.kisitlar):
        a = [float(v) for v in k.katsayilar]
        if k.isaret == "<=":
            A_ub.append(a); b_ub.append(float(k.sag)); kaynak_ub.append((i, 1))
        elif k.isaret == ">=":
            A_ub.append([-v for v in a]); b_ub.append(-float(k.sag)); kaynak_ub.append((i, -1))
        else:
            A_eq.append(a); b_eq.append(float(k.sag)); kaynak_eq.append(i)
    np_ = lambda v, s: np.array(v, dtype=float).reshape(s) if v else None
    return (np_(A_ub, (len(A_ub), model.n)), np_(b_ub, (len(b_ub),)), np_(A_eq, (len(A_eq), model.n)),
            np_(b_eq, (len(b_eq),)), kaynak_ub, kaynak_eq)


def coz(
    model: DPModeli,
    tamsayi: bool | Iterable[str] = False,
    alternatif_denetle: bool = True,
    tol: float = 1e-7,
) -> DPCozumu:
    """Modeli HiGHS ile çözer, durum + değerler + gölge fiyatlar + model denetimleriyle döndürür."""
    yon = -1.0 if model.amac == "enb" else 1.0
    c = yon * model.c_dizi
    A_ub, b_ub, A_eq, b_eq, kaynak_ub, kaynak_eq = _matrisler(model)
    sinir = _sinirlar(model)

    if tamsayi:
        adlar = model.degiskenler if tamsayi is True else list(tamsayi)
        bilinmeyen = set(adlar) - set(model.degiskenler)
        if bilinmeyen:
            raise ValueError(f"tamsayı istenen değişken modelde yok: {sorted(bilinmeyen)}")
        return _coz_tamsayi(model, c, yon, A_ub, b_ub, A_eq, b_eq, sinir, adlar, tol)

    r = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=sinir, method="highs")
    cz = DPCozumu(model=model, durum={0: "en_iyi", 2: "uygun_degil", 3: "sinirsiz"}.get(r.status, "hata"), mesaj=r.message)
    if cz.durum == "en_iyi":
        cz.z = float(yon * r.fun)
        cz.x = {a: _temizle(v) for a, v in zip(model.degiskenler, r.x)}
        for k in model.kisitlar:
            sol = float(k.sol(r.x))
            cz.aylak[k.ad] = _temizle(float(k.sag) - sol if k.isaret == "<=" else sol - float(k.sag) if k.isaret == ">=" else 0.0)
        # dZ/db: HiGHS marjinalleri d(fun)/d(b_ub); fun = yon·Z ve ≥ satırlar -1 ile çevrildi
        for (i, carp), mj in zip(kaynak_ub, r.ineqlin.marginals if A_ub is not None else []):
            cz.golge_fiyat[model.kisitlar[i].ad] = _temizle(yon * carp * mj)
        for i, mj in zip(kaynak_eq, r.eqlin.marginals if A_eq is not None else []):
            cz.golge_fiyat[model.kisitlar[i].ad] = _temizle(yon * mj)
        cz.golge_fiyat = {k.ad: cz.golge_fiyat[k.ad] for k in model.kisitlar}
        # Zj - Cj = -dZ/dx_j; HiGHS alt / üst sınır marjinalleri d(fun)/d(sınır)
        for j, a in enumerate(model.degiskenler):
            mj = r.lower.marginals[j] + r.upper.marginals[j]
            cz.indirgenmis[a] = _temizle(-yon * mj)
        cz.baglayici = [k for k, v in cz.aylak.items() if abs(v) <= tol] if model.m else []
        if alternatif_denetle:
            cz.alternatif = alternatif_araliklari(model, cz.z, tol=tol)
    cz.sonuc = _sonuc(cz, tol)
    return cz


def _coz_tamsayi(model, c, yon, A_ub, b_ub, A_eq, b_eq, sinir, adlar, tol) -> DPCozumu:
    kisitlar = []
    if A_ub is not None:
        kisitlar.append(LinearConstraint(A_ub, -np.inf, b_ub))
    if A_eq is not None:
        kisitlar.append(LinearConstraint(A_eq, b_eq, b_eq))
    alt = np.array([-np.inf if s[0] is None else s[0] for s in sinir], float)
    ust = np.array([np.inf if s[1] is None else s[1] for s in sinir], float)
    entegre = np.array([1 if a in adlar else 0 for a in model.degiskenler])
    r = milp(c, constraints=kisitlar, integrality=entegre, bounds=Bounds(alt, ust))
    durum = {0: "en_iyi", 2: "uygun_degil", 3: "sinirsiz"}.get(r.status, "hata")
    if r.status == 4 or (r.status not in (0, 2, 3) and "unbounded" in str(r.message).lower()):
        durum = "sinirsiz"
    cz = DPCozumu(model=model, durum=durum, mesaj=str(r.message), tamsayi=list(adlar))
    if durum == "en_iyi":
        cz.z = float(yon * r.fun)
        cz.x = {a: _temizle(v) for a, v in zip(model.degiskenler, r.x)}
        for k in model.kisitlar:
            sol = float(k.sol(r.x))
            cz.aylak[k.ad] = _temizle(float(k.sag) - sol if k.isaret == "<=" else sol - float(k.sag) if k.isaret == ">=" else 0.0)
        cz.baglayici = [k for k, v in cz.aylak.items() if abs(v) <= tol]
    cz.sonuc = _sonuc(cz, tol)
    return cz


def _temizle(v: float, tol: float = 1e-9) -> float:
    v = float(v)
    return 0.0 if abs(v) < tol else v


def alternatif_araliklari(model: DPModeli, z_en_iyi: float, tol: float = 1e-7) -> dict[str, tuple[float, float]]:
    """En iyi yüzey üzerinde her değişkenin alabileceği en küçük ve en büyük değer.

    Amaç Z = Z* eşitliğine sabitlenir ve her değişken için iki DP çözülür. Bir değişkenin aralığı
    sıfırdan genişse alternatif en iyi çözümler vardır (bozulmadan bağımsız, kesin ölçüt).
    """
    A_ub, b_ub, A_eq, b_eq, *_ = _matrisler(model)
    # Z = Z* yerine Z, Z*'dan en fazla eps kötü olsun (sayısal olarak sağlam eşdeğer)
    eps = 1e-9 * max(1.0, abs(z_en_iyi))
    yon = -1.0 if model.amac == "enb" else 1.0
    satir = (yon * model.c_dizi).reshape(1, -1)
    A_ub2 = satir if A_ub is None else np.vstack([A_ub, satir])
    b_ub2 = np.array([yon * z_en_iyi + eps]) if b_ub is None else np.r_[b_ub, yon * z_en_iyi + eps]
    sinir = _sinirlar(model)
    araliklar: dict[str, tuple[float, float]] = {}
    for j, ad in enumerate(model.degiskenler):
        e = np.zeros(model.n)
        e[j] = 1
        uclar = []
        for s in (1, -1):
            r = linprog(s * e, A_ub=A_ub2, b_ub=b_ub2, A_eq=A_eq, b_eq=b_eq, bounds=sinir, method="highs")
            if r.status == 3:
                uclar.append(-s * np.inf)
            elif r.status == 0:
                uclar.append(s * r.fun)
            else:  # sayısal sorun: eşitlik çok sıkı; aralığı bilinmiyor say
                uclar.append(np.nan)
        araliklar[ad] = (_temizle(uclar[0]), _temizle(uclar[1]))
    return araliklar


def gereksiz_kisitlar(model: DPModeli, tol: float = 1e-9) -> list[str]:
    """Uygun bölgeyi değiştirmeyen (fazlalık) kısıtların adları.

    Her kısıt için: diğer kısıtlar altında sol tarafın en büyüğü (≤ için) ya da en küçüğü (≥ için)
    sağ tarafı aşmıyorsa kısıt gereksizdir. Eşitlikler gereksiz sayılmaz. Bölüm 3 Örnek 5'teki
    "6x1 + 7x2 ≤ 42" ve "x1 ≤ 3" bu yolla bulunur. Denetim tek tek yapılır: iki kısıt birbirini
    gerektiriyorsa ikisi de listelenir ama yalnız biri çıkarılabilir (Bölüm 3 Örnek 9).
    """
    gereksiz = []
    for i, k in enumerate(model.kisitlar):
        if k.isaret == "=":
            continue
        diger = model.kopya(kisitlar=[kk for t, kk in enumerate(model.kisitlar) if t != i])
        a = np.array([float(v) for v in k.katsayilar])
        A_ub, b_ub, A_eq, b_eq, *_ = _matrisler(diger) if diger.m else (None, None, None, None)
        s = -1 if k.isaret == "<=" else 1  # ≤: sol tarafı en büyükle
        r = linprog(s * a, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=_sinirlar(model), method="highs")
        if r.status == 0:
            uc = s * r.fun
            if (k.isaret == "<=" and uc <= float(k.sag) + tol) or (k.isaret == ">=" and uc >= float(k.sag) - tol):
                gereksiz.append(k.ad)
    return gereksiz


def _sonuc(cz: DPCozumu, tol: float) -> Sonuc:
    model = cz.model
    ad = "Doğrusal programlama (HiGHS)" if not cz.tamsayi else "Tamsayılı doğrusal programlama (HiGHS dal-sınır)"
    v: list[Varsayim] = []
    v.append(Varsayim("uygun çözüm", cz.durum != "uygun_degil",
                      "kısıtlar birlikte sağlanabiliyor" if cz.durum != "uygun_degil" else "kısıtlar çelişkili: uygun bölge boş küme",
                      "kısıt yönlerini (≤ / ≥) ve sağ tarafları gözden geçirin; hangi kısıtın çeliştiğini görmek için kısıtları tek tek gevşetin"))
    v.append(Varsayim("sınırlı amaç", cz.durum != "sinirsiz",
                      "amaç sonlu bir en iyi değere ulaşıyor" if cz.durum != "sinirsiz" else "amaç sınırsız: modelde kapasite / talep kısıtı eksik olabilir",
                      "gerçekte sınırlı olan kaynağı kısıt olarak ekleyin"))
    # ölçek: katsayı büyüklükleri arasında çok fark sayısal hataya yol açar
    tum = np.abs(np.r_[model.c_dizi, model.A.ravel() if model.m else [], model.b if model.m else []])
    tum = tum[tum > 0]
    if tum.size:
        oran = tum.max() / tum.min()
        v.append(Varsayim("sayısal ölçek", bool(oran < 1e6), f"en büyük / en küçük katsayı oranı {oran:.3g}",
                          "birimleri ölçekleyin (ör. TL yerine bin TL)"))
    if cz.durum != "en_iyi":
        metin = {"uygun_degil": "Uygun çözüm yok: kısıtlar birlikte sağlanamıyor.",
                 "sinirsiz": "Amaç sınırsız: en iyi çözüm yok, model eksik kurulmuş olabilir.",
                 "hata": f"Çözücü hatası: {cz.mesaj}"}[cz.durum]
        return Sonuc(ad, None, metin, istatistik_adi=f"Z{model.amac}", varsayimlar=v, ek={"durum": cz.durum, "mesaj": cz.mesaj})

    if cz.alternatif is not None:
        # aralık genişliği, Z'ye tanınan eps payından gelen gürültüyü aşmalı (ölçeğe göre)
        genis = {a: r for a, r in cz.alternatif.items()
                 if not np.isnan(r[1] - r[0])
                 and (not np.isfinite(r[1] - r[0]) or (r[1] - r[0]) > 1e-5 * max(1.0, abs(r[0]), abs(r[1])))}
        v.append(Varsayim("tek en iyi çözüm", not genis,
                          "en iyi çözüm tek" if not genis else "alternatif en iyi çözümler var: " + ", ".join(f"{a} ∈ [{r[0]:.6g}, {r[1]:.6g}]" for a, r in genis.items()),
                          "ikincil bir ölçüt (ör. maliyet, denge) ile alternatifler arasından seçin"))
    if cz.tamsayi:
        v.append(Varsayim("dual değerler", None, "tamsayılı problemde gölge fiyat tanımlı değil",
                          "aynı modeli tamsayısız çözüp gölge fiyatları yaklaşık olarak okuyun"))
    else:
        kesirli = [a for a, x in cz.x.items() if abs(x - round(x)) > 1e-6]
        v.append(Varsayim("bölünebilirlik", None,
                          "çözüm tamsayı" if not kesirli else f"kesirli değerler: {', '.join(kesirli)}; adet / kişi gibi bölünemeyen birimse tamsayı çözün",
                          "coz(model, tamsayi=True)"))
    etki = None
    if cz.golge_fiyat:
        k, y = max(cz.golge_fiyat.items(), key=lambda kv: abs(kv[1]))
        if abs(y) > tol:
            etki = {"ad": "en yüksek gölge fiyat", "deger": y, "kisit": k,
                    "yorum": f"'{k}' sağ tarafı 1 birim artarsa en iyi Z {y:+.6g} değişir (duyarlılık aralığı içinde)"}
    parcalar = [f"En iyi Z = {cz.z:.6g}"]
    pozitif = [f"{a} = {x:.6g}" for a, x in cz.x.items() if abs(x) > tol]
    parcalar.append("çözüm: " + (", ".join(pozitif) if pozitif else "tüm değişkenler 0"))
    if cz.baglayici:
        parcalar.append(f"darboğaz (bağlayıcı) kısıtlar: {', '.join(cz.baglayici)}")
    if etki:
        parcalar.append(f"en değerli kaynak '{etki['kisit']}': bir birimi Z'yi {etki['deger']:+.6g} değiştirir")
    return Sonuc(ad, cz.z, "; ".join(parcalar) + ".", istatistik_adi=f"Z{model.amac}", etki=etki, varsayimlar=v,
                 ek={"durum": cz.durum, "x": cz.x, "aylak": cz.aylak, "golge_fiyat": cz.golge_fiyat,
                     "indirgenmis": cz.indirgenmis, "baglayici": cz.baglayici, "alternatif": cz.alternatif})
