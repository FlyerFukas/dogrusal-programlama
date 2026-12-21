"""Duyarlılık analizi: en iyi temelin geçerli kaldığı katsayı ve sağ taraf aralıkları (kesin kesirle).

Excel Çözücü "Duyarlılık Raporu"nun karşılığı. En iyi tablodan B⁻¹ alınır (Bölüm 5 ve 6):

- Sağ taraf b_i: x_B = B⁻¹ b ≥ 0 kaldıkça temel değişmez; gölge fiyat bu aralıkta geçerlidir.
- Amaç katsayısı c_j: tüm temel dışı indirgenmiş maliyetler en iyi işaretini korudukça çözüm değişmez.
- Sağ taraf aralık dışına çıkarsa (B⁻¹b'de negatif) dual simpleks en iyi tablodan devam eder (Bölüm 7);
  amaç katsayısı aralık dışına çıkarsa primal simpleks devam eder.

Aralıklarda `None` "sınırsız" demektir. Bozulmuş (dejenere) en iyi çözümde aralıklar tek temel için
geçerlidir; başka bir en iyi temel farklı aralık verebilir (uyarı olarak raporlanır).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Mapping, Sequence

from .model import DPModeli
from .ortak import Sonuc, Varsayim, kesir, kesir_metni
from .tablo import MSayi, SimpleksSonucu, SimpleksTablosu, _dual_dongu, _primal_dongu, _sonuc_derle, simpleks, ters_matris

__all__ = ["DegiskenAraligi", "KisitAraligi", "DuyarlilikRaporu", "duyarlilik", "sag_taraf_degistir", "amac_degistir"]


@dataclass
class DegiskenAraligi:
    ad: str
    deger: Fraction
    c: Fraction
    indirgenmis: Fraction  # klasik Zj - Cj'si
    artis: Fraction | None  # izin verilen artış (None = sınırsız)
    azalis: Fraction | None
    temelde: bool

    @property
    def aralik(self) -> tuple[Fraction | None, Fraction | None]:
        return (None if self.azalis is None else self.c - self.azalis, None if self.artis is None else self.c + self.artis)


@dataclass
class KisitAraligi:
    ad: str
    sol: Fraction
    sag: Fraction
    golge_fiyat: Fraction  # dZ/db
    artis: Fraction | None
    azalis: Fraction | None

    @property
    def aralik(self) -> tuple[Fraction | None, Fraction | None]:
        return (None if self.azalis is None else self.sag - self.azalis, None if self.artis is None else self.sag + self.artis)


@dataclass
class DuyarlilikRaporu:
    cozum: SimpleksSonucu
    degiskenler: list[DegiskenAraligi] = field(default_factory=list)
    kisitlar: list[KisitAraligi] = field(default_factory=list)
    sonuc: Sonuc | None = None

    def degisken(self, ad: str) -> DegiskenAraligi:
        return next(d for d in self.degiskenler if d.ad == ad)

    def kisit(self, ad: str) -> KisitAraligi:
        return next(k for k in self.kisitlar if k.ad == ad)

    def metin(self) -> str:
        sinir = lambda v: "sınırsız" if v is None else kesir_metni(v)
        s = ["Değişkenler", "| Ad | Değer | c | Zj - Cj | İzin verilen artış | İzin verilen azalış |", "|---|---|---|---|---|---|"]
        for d in self.degiskenler:
            s.append(f"| {d.ad} | {kesir_metni(d.deger)} | {kesir_metni(d.c)} | {kesir_metni(d.indirgenmis)} | {sinir(d.artis)} | {sinir(d.azalis)} |")
        s += ["", "Kısıtlar", "| Ad | Sol taraf | Gölge fiyat | Sağ taraf | İzin verilen artış | İzin verilen azalış |", "|---|---|---|---|---|---|"]
        for k in self.kisitlar:
            s.append(f"| {k.ad} | {kesir_metni(k.sol)} | {kesir_metni(k.golge_fiyat)} | {kesir_metni(k.sag)} | {sinir(k.artis)} | {sinir(k.azalis)} |")
        return "\n".join(s)


def _en_iyi(model: DPModeli) -> SimpleksSonucu:
    if any(s != ">=0" for s in model.isaretler):
        raise NotImplementedError("duyarlılık aralıkları yalnız x ≥ 0 değişkenli modeller için; serbest değişkeni x = x' - x'' ile açın")
    ss = simpleks(model, yontem="iki_asamali")
    if ss.durum != "en_iyi":
        raise ValueError(f"model en iyi çözüme ulaşmadı ({ss.durum}); duyarlılık analizi yapılamaz")
    if len(ss.tablo.temel) != len(ss.tablo.sb.A):
        raise ValueError("fazlalık eşitlik satırı silindi; duyarlılık aralıkları bu modelde hesaplanmadı")
    return ss


def _min_or_none(degerler: list[Fraction]) -> Fraction | None:
    return min(degerler) if degerler else None


def duyarlilik(model: DPModeli) -> DuyarlilikRaporu:
    """En iyi çözümün katsayı ve sağ taraf aralıklarını hesaplar."""
    ss = _en_iyi(model)
    t = ss.tablo
    sb = t.sb
    temel = t.temel
    Binv = ters_matris([[sb.A[r][j] for j in temel] for r in range(len(sb.A))])
    xB = list(t.cv)
    rapor = DuyarlilikRaporu(cozum=ss)

    # ---- sağ taraf aralıkları
    for k_no, k in enumerate(model.kisitlar):
        artis, azalis = [], []
        for r, (kaynak, carp) in enumerate(sb.satir_kaynagi):
            if kaynak != k_no:
                continue
            for p in range(len(temel)):
                d = carp * Binv[p][r]
                if d > 0:
                    azalis.append(xB[p] / d)
                elif d < 0:
                    artis.append(-xB[p] / d)
        sol = k.sol([ss.x[a] for a in model.degiskenler])
        rapor.kisitlar.append(KisitAraligi(k.ad, sol, k.sag, ss.golge_fiyat[k.ad], _min_or_none(artis), _min_or_none(azalis)))

    # ---- amaç katsayısı aralıkları; d_j = c_j - C_B B⁻¹ A_j = -(Zj - Cj)
    zc = t.zc()
    d = [-z.a for z in zc]
    temel_disi = [j for j in range(len(sb.sutunlar)) if t.aktif[j] and j not in temel and sb.turler[j] != "yapay"]
    for jm, ad in enumerate(model.degiskenler):
        j = sb.degisken_haritasi[jm][0][0]
        if j in temel:
            p = temel.index(j)
            artis, azalis = [], []
            for k in temel_disi:
                alfa = t.govde[p][k]
                if alfa == 0:
                    continue
                oran = d[k] / alfa
                if model.amac == "enb":
                    (azalis if alfa > 0 else artis).append(-oran if alfa > 0 else oran)
                else:
                    (artis if alfa > 0 else azalis).append(oran if alfa > 0 else -oran)
            rapor.degiskenler.append(DegiskenAraligi(ad, ss.x[ad], model.c[jm], zc[j].a, _min_or_none(artis), _min_or_none(azalis), True))
        else:
            if model.amac == "enb":
                artis, azalis = -d[j], None
            else:
                artis, azalis = None, d[j]
            rapor.degiskenler.append(DegiskenAraligi(ad, ss.x[ad], model.c[jm], zc[j].a, artis, azalis, False))

    v = [Varsayim("bozulmamışlık", not any(x == 0 for x in xB),
                  "en iyi temelde sıfır değerli temel değişken yok" if not any(x == 0 for x in xB) else "en iyi çözüm bozulmuş: aralıklar bu temel için geçerli, gölge fiyat tek yönlü olabilir",
                  "aralık sınırındaki değişiklikleri modeli yeniden çözerek doğrulayın"),
         Varsayim("tek değişiklik", None, "aralıklar her seferinde tek katsayı değişirken geçerlidir",
                  "birden çok değişiklikte yüzde 100 kuralını uygulayın ya da yeniden çözün")]
    gf = [k for k in rapor.kisitlar if k.golge_fiyat != 0]
    if gf:
        en = max(gf, key=lambda k: abs(k.golge_fiyat))
        etki = {"ad": "en yüksek gölge fiyat", "deger": en.golge_fiyat, "kisit": en.ad,
                "aralik": en.aralik, "yorum": f"'{en.ad}' sağ tarafı {_aralik_metni(en.aralik)} aralığında kaldıkça her birim Z'yi {kesir_metni(en.golge_fiyat)} değiştirir"}
        yorum = f"En değerli kaynak '{en.ad}': gölge fiyatı {kesir_metni(en.golge_fiyat)}, geçerli olduğu sağ taraf aralığı {_aralik_metni(en.aralik)}."
    else:
        etki, yorum = None, "Hiçbir kısıtın gölge fiyatı yok: kaynak artışı Z'yi değiştirmez."
    rapor.sonuc = Sonuc("Duyarlılık analizi (en iyi temel aralıkları)", ss.z, yorum, istatistik_adi=f"Z{model.amac}", etki=etki, varsayimlar=v,
                        ek={"degiskenler": [d.__dict__ for d in rapor.degiskenler], "kisitlar": [k.__dict__ for k in rapor.kisitlar]})
    return rapor


def _aralik_metni(a) -> str:
    alt, ust = a
    return f"[{'-∞' if alt is None else kesir_metni(alt)}, {'∞' if ust is None else kesir_metni(ust)}]"


def _yeni_b(model: DPModeli, yeni_b: Mapping[str, object] | Sequence) -> list[Fraction]:
    if isinstance(yeni_b, Mapping):
        adlar = {k.ad for k in model.kisitlar}
        bilinmeyen = set(yeni_b) - adlar
        if bilinmeyen:
            raise KeyError(f"modelde olmayan kısıt: {sorted(bilinmeyen)}")
        return [kesir(yeni_b.get(k.ad, k.sag)) for k in model.kisitlar]
    if len(yeni_b) != model.m:
        raise ValueError(f"{model.m} sağ taraf bekleniyordu")
    return [kesir(v) for v in yeni_b]


def sag_taraf_degistir(model: DPModeli, yeni_b: Mapping[str, object] | Sequence) -> SimpleksSonucu:
    """Sağ tarafları değiştirir; x_B = B⁻¹ b_yeni uygunsa sonucu verir, değilse dual simpleksle devam eder."""
    ss = _en_iyi(model)
    t0 = ss.tablo
    sb = t0.sb
    b = _yeni_b(model, yeni_b)
    b_norm = [carp * b[kaynak] for kaynak, carp in sb.satir_kaynagi]
    Binv = ters_matris([[sb.A[r][j] for j in t0.temel] for r in range(len(sb.A))])
    xB = [sum(Binv[p][r] * b_norm[r] for r in range(len(b_norm))) for p in range(len(t0.temel))]
    t = SimpleksTablosu(sb, t0.maliyet, model.amac, t0.govde, xB, t0.temel)
    t.aktif = list(t0.aktif)
    yeni_model = model.kopya(kisitlar=[type(k)(list(k.katsayilar), k.isaret, bi, k.ad) for k, bi in zip(model.kisitlar, b)])
    tablolar = [t.anlik("Sağ taraf değişimi: B⁻¹b ile güncellenmiş en iyi tablo")]
    if all(v >= 0 for v in xB):
        durum, notlar = "en_iyi", ["B⁻¹b ≥ 0: en iyi temel değişmedi (Bölüm 5 kuralı)."]
    else:
        notlar = ["B⁻¹b'de negatif değer: temel uygunluğunu yitirdi, dual simpleksle devam edildi (Bölüm 7)."]
        durum = _dual_dongu(t, tablolar, 50 * (len(sb.sutunlar) + len(sb.b)))
    return _sonuc_derle(yeni_model, "iki_asamali", t, tablolar, durum, notlar)


def amac_degistir(model: DPModeli, yeni_c: Mapping[str, object]) -> SimpleksSonucu:
    """Amaç katsayılarını değiştirir; en iyi tablo artık en iyi değilse primal simpleksle devam eder."""
    ss = _en_iyi(model)
    t0 = ss.tablo
    sb = t0.sb
    bilinmeyen = set(yeni_c) - set(model.degiskenler)
    if bilinmeyen:
        raise KeyError(f"modelde olmayan değişken: {sorted(bilinmeyen)}")
    c = [kesir(yeni_c.get(a, ci)) for a, ci in zip(model.degiskenler, model.c)]
    yeni_model = model.kopya(c=c)
    maliyet = list(t0.maliyet)
    for jm, a in enumerate(model.degiskenler):
        maliyet[sb.degisken_haritasi[jm][0][0]] = MSayi(c[jm])
    t = SimpleksTablosu(sb, maliyet, model.amac, t0.govde, t0.cv, t0.temel)
    t.aktif = list(t0.aktif)
    tablolar: list = []
    durum = _primal_dongu(t, tablolar, "Amaç değişimi", "dantzig", "ilk", "charnes", 50 * (len(sb.sutunlar) + len(sb.b)))
    notlar = ["Eski en iyi temel korundu." if len(tablolar) == 1 else "Eski temel en iyi değildi; primal simpleks devam etti."]
    return _sonuc_derle(yeni_model, "iki_asamali", t, tablolar, durum, notlar)
