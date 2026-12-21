"""Kesin kesirli simpleks tablosu: klasik Zj / Zj - Cj düzeniyle büyük M, iki aşamalı ve dual simpleks.

Bu modül öğretim ve denetim içindir: her ara tablo kesir olarak saklanır ve kaynaktaki tablolarla
hücre hücre karşılaştırılabilir. Büyük problemlerde `coz.coz` (HiGHS) kullanın; ikisi testlerde
birbirine karşı sınanır.

Klasik kuralları (Bölüm 4):
- Zj = Σ C_B,i · a_ij; satır Zj - Cj.
- En büyüklemede tüm Zj - Cj ≥ 0 ise en iyi; giren, en negatif Zj - Cj'li sütun.
- En küçüklemede tüm Zj - Cj ≤ 0 ise en iyi; giren, en pozitif Zj - Cj'li sütun.
- Çıkan, pozitif paydalı ÇV / a_ij oranlarının en küçüğü. Eşitlikte varsayılan Charnes karıştırma
  (sözlükbilimsel) kuralı: döngüye girmeyi önler.
- Yapay değişkenler: en küçüklemede +M, en büyüklemede -M (büyük M); iki aşamalı yöntemde birinci
  aşama amacı Z* = ±ΣA.
- Dual simpleks (Bölüm 7): ≥ kısıtlar (-1) ile ≤ yapılır; çıkan en negatif ÇV'li satır, giren
  |(Zj - Cj) / a_rj| oranı en küçük (a_rj < 0) sütun.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from functools import total_ordering
from typing import Any, Sequence

from .model import DPModeli
from .ortak import Sonuc, Varsayim, kesir, kesir_metni

__all__ = [
    "MSayi",
    "StandartBicim",
    "standart_bicim_kur",
    "SimpleksTablosu",
    "TabloAnlik",
    "SimpleksSonucu",
    "simpleks",
    "ters_matris",
]


# =========================================================================================
# Büyük M sayısı: a + b·M
# =========================================================================================
@total_ordering
class MSayi:
    """a + b·M biçiminde sayı; M "her sayıdan büyük" kabul edilir, karşılaştırmada önce b'ye bakılır."""

    __slots__ = ("a", "b")

    def __init__(self, a: Any = 0, b: Any = 0) -> None:
        self.a = kesir(a)
        self.b = kesir(b)

    @staticmethod
    def yap(x: Any) -> "MSayi":
        return x if isinstance(x, MSayi) else MSayi(x, 0)

    def __add__(self, o: Any) -> "MSayi":
        o = MSayi.yap(o)
        return MSayi(self.a + o.a, self.b + o.b)

    __radd__ = __add__

    def __neg__(self) -> "MSayi":
        return MSayi(-self.a, -self.b)

    def __abs__(self) -> "MSayi":
        return -self if self < 0 else self

    def __sub__(self, o: Any) -> "MSayi":
        return self + (-MSayi.yap(o))

    def __rsub__(self, o: Any) -> "MSayi":
        return MSayi.yap(o) - self

    def __mul__(self, k: Any) -> "MSayi":
        if isinstance(k, MSayi):
            if k.b != 0 and self.b != 0:
                raise ArithmeticError("M · M tanımsız (tabloda olmamalı)")
            if k.b == 0:
                return MSayi(self.a * k.a, self.b * k.a)
            return MSayi(self.a * k.a, self.a * k.b)
        k = kesir(k)
        return MSayi(self.a * k, self.b * k)

    __rmul__ = __mul__

    def __truediv__(self, k: Any) -> "MSayi":
        if isinstance(k, MSayi):
            if k.b != 0:
                raise ArithmeticError("M'li sayıya bölme tanımsız")
            k = k.a
        k = kesir(k)
        return MSayi(self.a / k, self.b / k)

    def _anahtar(self) -> tuple[Fraction, Fraction]:
        return (self.b, self.a)

    def __eq__(self, o: object) -> bool:
        if not isinstance(o, (MSayi, int, Fraction, float)):
            return NotImplemented
        return self._anahtar() == MSayi.yap(o)._anahtar()

    def __lt__(self, o: Any) -> bool:
        return self._anahtar() < MSayi.yap(o)._anahtar()

    def __hash__(self) -> int:
        return hash(self._anahtar())

    @property
    def m_yok(self) -> bool:
        return self.b == 0

    def __repr__(self) -> str:
        return f"MSayi({self})"

    def __str__(self) -> str:
        if self.b == 0:
            return kesir_metni(self.a)
        if self.b == 1:
            m = "M"
        elif self.b == -1:
            m = "-M"
        else:
            m = f"{kesir_metni(self.b)}M"
        if self.a == 0:
            return m
        return f"{m}{'+' if self.a > 0 else '-'}{kesir_metni(abs(self.a))}"


# =========================================================================================
# Standart biçim
# =========================================================================================
@dataclass
class StandartBicim:
    """Modelin simpleks için eşitlik biçimi.

    sutunlar: sütun adları; turler: "karar" | "aylak" | "artik" | "yapay".
    satir_kaynagi[i] = (özgün kısıt no, çarpan): satır i, özgün kısıtın çarpanla (+1 / -1) çarpılmış hali.
    degisken_haritasi[j] = [(sütun, çarpan), ...]: özgün x_j = Σ çarpan · sütun.
    """

    amac: str
    sutunlar: list[str]
    turler: list[str]
    c: list[Fraction]
    A: list[list[Fraction]]
    b: list[Fraction]
    satir_kaynagi: list[tuple[int, int]]
    degisken_haritasi: list[list[tuple[int, int]]]
    baslangic_temel: list[int]

    def yapay_sutunlar(self) -> list[int]:
        return [j for j, t in enumerate(self.turler) if t == "yapay"]

    def metin(self) -> str:
        satirlar = [f"Z{self.amac} = " + " + ".join(f"{kesir_metni(c)}{s}" for c, s in zip(self.c, self.sutunlar) if c != 0)]
        for r, bi in zip(self.A, self.b):
            terimler = [f"{kesir_metni(a)}{s}" for a, s in zip(r, self.sutunlar) if a != 0]
            satirlar.append("  " + " + ".join(terimler).replace("+ -", "- ") + f" = {kesir_metni(bi)}")
        return "\n".join(satirlar)


def standart_bicim_kur(model: DPModeli, yontem: str = "buyuk_m") -> StandartBicim:
    """Modeli simpleks başlangıç tablosuna hazır eşitlik biçimine çevirir.

    yontem "buyuk_m" / "iki_asamali": negatif sağ taraflı satırlar (-1) ile çarpılır; ≤ aylak, ≥ artık + yapay,
    = yapay alır. yontem "dual": ≥ satırlar (-1) ile ≤ yapılır, = iki eşitsizliğe ayrılır; yapay yoktur.
    """
    if yontem not in ("buyuk_m", "iki_asamali", "dual"):
        raise ValueError("yontem 'buyuk_m', 'iki_asamali' ya da 'dual' olmalı")
    # -- karar sütunları
    sutunlar: list[str] = []
    turler: list[str] = []
    harita: list[list[tuple[int, int]]] = []
    cevrim: list[list[tuple[int, int]]] = []  # özgün değişken -> (sütun, çarpan) katsayı dağıtımı
    for ad, s in zip(model.degiskenler, model.isaretler):
        if s == ">=0":
            harita.append([(len(sutunlar), 1)])
            sutunlar.append(ad)
        elif s == "<=0":
            harita.append([(len(sutunlar), -1)])
            sutunlar.append(ad + "'")
        else:
            harita.append([(len(sutunlar), 1), (len(sutunlar) + 1, -1)])
            sutunlar += [ad + "+", ad + "-"]
        turler += ["karar"] * len(harita[-1])
        cevrim.append(harita[-1])
    n_karar = len(sutunlar)

    def karar_satiri(kats: Sequence[Fraction]) -> list[Fraction]:
        satir = [Fraction(0)] * n_karar
        for j, a in enumerate(kats):
            for sut, carpan in cevrim[j]:
                satir[sut] += a * carpan
        return satir

    c = karar_satiri(model.c)
    # -- satırlar
    satirlar: list[tuple[list[Fraction], str, Fraction, int, int]] = []  # (katsayı, işaret, sağ, kaynak, çarpan)
    for i, k in enumerate(model.kisitlar):
        kats, isaret, sag = karar_satiri(k.katsayilar), k.isaret, k.sag
        if yontem == "dual":
            parcalar = [(kats, "<=", sag, 1), (kats, ">=", sag, 1)] if isaret == "=" else [(kats, isaret, sag, 1)]
            for kk, isr, ss, carp in parcalar:
                if isr == ">=":
                    satirlar.append(([-a for a in kk], "<=", -ss, i, -carp))
                else:
                    satirlar.append((list(kk), "<=", ss, i, carp))
        else:
            carpan = 1
            if sag < 0:
                kats, sag, carpan = [-a for a in kats], -sag, -1
                isaret = {"<=": ">=", ">=": "<=", "=": "="}[isaret]
            satirlar.append((kats, isaret, sag, i, carpan))

    x_adli = all(_x_numarasi(a) is not None for a in model.degiskenler)
    sayac = model.n
    aylak_no = 0
    ek_sutun: list[tuple[str, str, int, int]] = []  # (ad, tür, satır, katsayı)
    for r, (_, isaret, _, _, _) in enumerate(satirlar):
        if isaret in ("<=", ">="):
            sayac += 1
            aylak_no += 1
            ad = f"x{sayac}" if x_adli else f"s{aylak_no}"
            ek_sutun.append((ad, "aylak" if isaret == "<=" else "artik", r, 1 if isaret == "<=" else -1))
    yapay_no = 0
    for r, (_, isaret, _, _, _) in enumerate(satirlar):
        if isaret in (">=", "="):
            yapay_no += 1
            ek_sutun.append((f"A{yapay_no}", "yapay", r, 1))

    m = len(satirlar)
    A = [list(s[0]) + [Fraction(0)] * len(ek_sutun) for s in satirlar]
    for k, (ad, tur, r, katsayi) in enumerate(ek_sutun):
        sutunlar.append(ad)
        turler.append(tur)
        A[r][n_karar + k] = Fraction(katsayi)
        c.append(Fraction(0))
    b = [s[2] for s in satirlar]
    temel = []
    for r in range(m):
        aday = [n_karar + k for k, (_, tur, rr, kat) in enumerate(ek_sutun) if rr == r and kat == 1]
        temel.append(aday[-1])  # yapay varsa o, yoksa aylak
    return StandartBicim(
        amac=model.amac,
        sutunlar=sutunlar,
        turler=turler,
        c=c,
        A=A,
        b=b,
        satir_kaynagi=[(s[3], s[4]) for s in satirlar],
        degisken_haritasi=harita,
        baslangic_temel=temel,
    )


def _x_numarasi(ad: str) -> int | None:
    if len(ad) > 1 and ad[0] in "xX" and ad[1:].isdigit():
        return int(ad[1:])
    return None


# =========================================================================================
# Tablo
# =========================================================================================
@dataclass
class TabloAnlik:
    """Bir simpleks tablosunun dondurulmuş kopyası (klasik tablosu düzeninde)."""

    baslik: str
    sutunlar: list[str]
    temel: list[str]
    cb: list[MSayi]
    govde: list[list[Fraction]]
    cv: list[Fraction]
    zj: list[MSayi]
    zc: list[MSayi]
    z: MSayi
    giren: str | None = None
    cikan: str | None = None
    not_: str = ""

    def hucre(self, temel_ad: str, sutun: str) -> Fraction:
        return self.govde[self.temel.index(temel_ad)][self.sutunlar.index(sutun)]

    def cv_degeri(self, temel_ad: str) -> Fraction:
        return self.cv[self.temel.index(temel_ad)]

    def zc_degeri(self, sutun: str) -> MSayi:
        return self.zc[self.sutunlar.index(sutun)]

    def metin(self) -> str:
        """Markdown tablosu: TDV | sütunlar | ÇV; altında Zj ve Zj - Cj."""
        bas = "| TDV | " + " | ".join(self.sutunlar) + " | ÇV |"
        ayr = "|" + "---|" * (len(self.sutunlar) + 2)
        satirlar = [f"**{self.baslik}**", "", bas, ayr]
        for cb, ad, r, v in zip(self.cb, self.temel, self.govde, self.cv):
            satirlar.append(f"| {cb} {ad} | " + " | ".join(kesir_metni(a) for a in r) + f" | {kesir_metni(v)} |")
        satirlar.append("| Zj | " + " | ".join(str(z) for z in self.zj) + f" | {self.z} |")
        satirlar.append("| Zj - Cj | " + " | ".join(str(z) for z in self.zc) + " | - |")
        if self.giren or self.cikan:
            satirlar.append(f"\nGiren: {self.giren}, çıkan: {self.cikan}. {self.not_}".rstrip())
        return "\n".join(satirlar)

    def __str__(self) -> str:
        return self.metin()


class SimpleksTablosu:
    """Durumlu simpleks tablosu. Elle pivot (`pivot`) ya da otomatik adım (`adim`) yapılabilir."""

    def __init__(
        self,
        sb: StandartBicim,
        maliyet: Sequence[MSayi],
        amac: str,
        govde: Sequence[Sequence[Fraction]] | None = None,
        cv: Sequence[Fraction] | None = None,
        temel: Sequence[int] | None = None,
    ) -> None:
        self.sb = sb
        self.amac = amac
        self.maliyet = [MSayi.yap(c) for c in maliyet]
        self.govde = [list(r) for r in (govde if govde is not None else sb.A)]
        self.cv = list(cv if cv is not None else sb.b)
        self.temel = list(temel if temel is not None else sb.baslangic_temel)
        self.aktif = [True] * len(sb.sutunlar)  # iki aşamalıda yapay sütunlar kapatılır

    # ---- hesaplar -----------------------------------------------------------------------
    @property
    def m(self) -> int:
        return len(self.govde)

    def cb(self) -> list[MSayi]:
        return [self.maliyet[j] for j in self.temel]

    def zj(self) -> list[MSayi]:
        cb = self.cb()
        return [sum((cb[i] * self.govde[i][j] for i in range(self.m)), MSayi()) for j in range(len(self.sb.sutunlar))]

    def zc(self) -> list[MSayi]:
        return [z - c for z, c in zip(self.zj(), self.maliyet)]

    def z(self) -> MSayi:
        cb = self.cb()
        return sum((cb[i] * self.cv[i] for i in range(self.m)), MSayi())

    def en_iyi_mi(self) -> bool:
        zc = self.zc()
        aday = [j for j in range(len(zc)) if self.aktif[j] and j not in self.temel]
        if self.amac == "enb":
            return all(zc[j] >= 0 for j in aday)
        return all(zc[j] <= 0 for j in aday)

    # ---- seçimler -----------------------------------------------------------------------
    def giren_sec(self, kural: str = "dantzig", esitlik: str = "ilk") -> int | None:
        """Giren sütun. kural: "dantzig" (klasik) ya da "bland" (en küçük indis, döngü önleyici).
        esitlik (Dantzig'de eşit Zj - Cj): "ilk" (en soldaki) ya da "kucuk_eleman" (Bölüm 4.3 Örnek 1:
        gövdesinde en küçük elemanı olan sütun)."""
        zc = self.zc()
        aday = [j for j in range(len(zc)) if self.aktif[j] and j not in self.temel]
        iyilesen = [j for j in aday if (zc[j] < 0 if self.amac == "enb" else zc[j] > 0)]
        if not iyilesen:
            return None
        if kural == "bland":
            return min(iyilesen)
        if self.amac == "enb":
            en = min(zc[j] for j in iyilesen)
        else:
            en = max(zc[j] for j in iyilesen)
        esitler = [j for j in iyilesen if zc[j] == en]
        if len(esitler) == 1 or esitlik == "ilk":
            return esitler[0]
        if esitlik == "kucuk_eleman":
            return min(esitler, key=lambda j: (min(self.govde[i][j] for i in range(self.m)), j))
        raise ValueError("esitlik 'ilk' ya da 'kucuk_eleman' olmalı")

    def oranlar(self, j: int) -> list[Fraction | None]:
        return [self.cv[i] / self.govde[i][j] if self.govde[i][j] > 0 else None for i in range(self.m)]

    def cikan_sec(self, j: int, esitlik: str = "charnes") -> int | None:
        """Çıkan satır. esitlik: "charnes" (sözlükbilimsel karıştırma), "ilk" ya da "bland"."""
        oran = self.oranlar(j)
        gecerli = [i for i, o in enumerate(oran) if o is not None]
        if not gecerli:
            return None
        en = min(oran[i] for i in gecerli)
        esit = [i for i in gecerli if oran[i] == en]
        if len(esit) == 1 or esitlik == "ilk":
            return esit[0]
        if esitlik == "bland":
            return min(esit, key=lambda i: self.temel[i])
        if esitlik != "charnes":
            raise ValueError("esitlik 'charnes', 'ilk' ya da 'bland' olmalı")
        # Charnes: önce başlangıç birim matrisinin sütunları (sıralı), sonra gövde sütunları
        sira = list(self.sb.baslangic_temel) + [k for k in range(len(self.sb.sutunlar)) if k not in self.sb.baslangic_temel]
        for k in sira:
            degerler = {i: self.govde[i][k] / self.govde[i][j] for i in esit}
            enk = min(degerler.values())
            esit = [i for i in esit if degerler[i] == enk]
            if len(esit) == 1:
                return esit[0]
        return esit[0]

    # ---- pivot --------------------------------------------------------------------------
    def pivot(self, satir: int | str, sutun: int | str) -> None:
        """satir: çıkan temel değişkenin satır no'su ya da adı; sutun: giren sütun no'su ya da adı."""
        if isinstance(sutun, str):
            sutun = self.sb.sutunlar.index(sutun)
        if isinstance(satir, str):
            satir = [self.sb.sutunlar[t] for t in self.temel].index(satir)
        anahtar = self.govde[satir][sutun]
        if anahtar == 0:
            raise ZeroDivisionError("anahtar sayı sıfır olamaz")
        self.govde[satir] = [a / anahtar for a in self.govde[satir]]
        self.cv[satir] = self.cv[satir] / anahtar
        for i in range(self.m):
            if i != satir and self.govde[i][sutun] != 0:
                carpan = self.govde[i][sutun]
                self.govde[i] = [a - carpan * p for a, p in zip(self.govde[i], self.govde[satir])]
                self.cv[i] = self.cv[i] - carpan * self.cv[satir]
        self.temel[satir] = sutun

    def anlik(self, baslik: str, giren: int | None = None, cikan: int | None = None, not_: str = "") -> TabloAnlik:
        sut = [s for s, a in zip(self.sb.sutunlar, self.aktif) if a]
        idx = [k for k, a in enumerate(self.aktif) if a]
        zj, zc = self.zj(), self.zc()
        return TabloAnlik(
            baslik=baslik,
            sutunlar=sut,
            temel=[self.sb.sutunlar[t] for t in self.temel],
            cb=self.cb(),
            govde=[[r[k] for k in idx] for r in self.govde],
            cv=list(self.cv),
            zj=[zj[k] for k in idx],
            zc=[zc[k] for k in idx],
            z=self.z(),
            giren=self.sb.sutunlar[giren] if giren is not None else None,
            cikan=self.sb.sutunlar[self.temel[cikan]] if cikan is not None else None,
            not_=not_,
        )

    def cozum(self) -> list[Fraction]:
        """Standart biçim sütunlarının değerleri."""
        x = [Fraction(0)] * len(self.sb.sutunlar)
        for i, t in enumerate(self.temel):
            x[t] = self.cv[i]
        return x


# =========================================================================================
# Sonuç ve sürücü
# =========================================================================================
@dataclass
class SimpleksSonucu:
    """Kesin simpleks çözümünün kaydı.

    durum: "en_iyi" | "sinirsiz" | "uygun_degil" | "dual_uygun_degil" | "yineleme_siniri".
    x: özgün değişkenlerin değerleri (kesir). z: en iyi amaç. tablolar: tüm ara tablolar.
    golge_fiyat: her özgün kısıt için dZ/db_i (bir birim daha kaynağın amaca etkisi).
    indirgenmis: her özgün değişken sütununun en iyi tablodaki Zj - Cj değeri (klasik işaretiyle).
    """

    model: DPModeli
    yontem: str
    durum: str
    x: dict[str, Fraction] = field(default_factory=dict)
    z: Fraction | None = None
    tablolar: list[TabloAnlik] = field(default_factory=list)
    tablo: SimpleksTablosu | None = None
    golge_fiyat: dict[str, Fraction] = field(default_factory=dict)
    aylak: dict[str, Fraction] = field(default_factory=dict)
    indirgenmis: dict[str, Fraction] = field(default_factory=dict)
    alternatif: bool = False
    bozulma: bool = False
    notlar: list[str] = field(default_factory=list)
    sonuc: Sonuc | None = None

    @property
    def son_tablo(self) -> TabloAnlik:
        return self.tablolar[-1]

    def alternatif_cozum(self) -> "SimpleksSonucu | None":
        """En iyi tabloda Zj - Cj = 0 olan temel dışı değişkeni temele alıp diğer köşeyi verir (Bölüm 4.3)."""
        if self.durum != "en_iyi" or not self.alternatif or self.tablo is None:
            return None
        t = _kopya_tablo(self.tablo)
        zc = t.zc()
        for j in range(len(zc)):
            if t.aktif[j] and j not in t.temel and t.sb.turler[j] != "yapay" and zc[j] == 0:
                i = t.cikan_sec(j)
                if i is None:
                    continue  # bu yönde alternatif ışın: köşe değil
                t.pivot(i, j)
                return _sonuc_derle(self.model, self.yontem, t, list(self.tablolar) + [t.anlik("Alternatif en iyi tablo")], "en_iyi", list(self.notlar))
        return None


def _kopya_tablo(t: SimpleksTablosu) -> SimpleksTablosu:
    k = SimpleksTablosu(t.sb, t.maliyet, t.amac, t.govde, t.cv, t.temel)
    k.aktif = list(t.aktif)
    return k


def simpleks(
    model: DPModeli,
    yontem: str = "buyuk_m",
    giren_kurali: str = "dantzig",
    giren_esitligi: str = "ilk",
    cikan_esitligi: str = "charnes",
    en_fazla: int | None = None,
) -> SimpleksSonucu:
    """Modeli kesin kesirli simpleksle çözer ve tüm tabloları kaydeder.

    yontem: "buyuk_m" (Bölüm 4), "iki_asamali" ya da "dual" (Bölüm 7).
    giren_kurali: "dantzig" (klasik) | "bland". giren_esitligi: "ilk" | "kucuk_eleman" (Bölüm 4.3).
    cikan_esitligi: "charnes" (varsayılan, sözlükbilimsel) | "ilk" | "bland".
    """
    sb = standart_bicim_kur(model, "dual" if yontem == "dual" else yontem)
    en_fazla = en_fazla or 50 * (len(sb.sutunlar) + len(sb.b))
    notlar: list[str] = []
    tablolar: list[TabloAnlik] = []

    if yontem == "buyuk_m":
        M = MSayi(0, 1)
        maliyet = [MSayi(c) if t != "yapay" else (M if model.amac == "enk" else -M) for c, t in zip(sb.c, sb.turler)]
        t = SimpleksTablosu(sb, maliyet, model.amac)
        durum = _primal_dongu(t, tablolar, "Büyük M", giren_kurali, giren_esitligi, cikan_esitligi, en_fazla)
        if durum == "en_iyi" and any(sb.turler[j] == "yapay" and t.cv[i] > 0 for i, j in enumerate(t.temel)):
            durum = "uygun_degil"
            notlar.append("En iyi tabloda pozitif değerli yapay değişken var: kısıtlar birlikte sağlanamaz.")
        return _sonuc_derle(model, yontem, t, tablolar, durum, notlar)

    if yontem == "iki_asamali":
        isaret = 1 if model.amac == "enk" else -1
        maliyet1 = [MSayi(isaret if tur == "yapay" else 0) for tur in sb.turler]
        t = SimpleksTablosu(sb, maliyet1, model.amac)
        yapaylar = sb.yapay_sutunlar()
        if yapaylar:
            durum = _primal_dongu(t, tablolar, "1. aşama", giren_kurali, giren_esitligi, cikan_esitligi, en_fazla)
            if durum != "en_iyi" or t.z() != 0:
                notlar.append("Birinci aşamanın en iyi değeri sıfır değil: uygun çözüm yok.")
                return _sonuc_derle(model, yontem, t, tablolar, "uygun_degil", notlar)
            _yapaylari_cikar(t, notlar)
            for j in yapaylar:
                t.aktif[j] = False
        t.maliyet = [MSayi(c) for c in sb.c]
        durum = _primal_dongu(t, tablolar, "2. aşama", giren_kurali, giren_esitligi, cikan_esitligi, en_fazla)
        return _sonuc_derle(model, yontem, t, tablolar, durum, notlar)

    if yontem == "dual":
        t = SimpleksTablosu(sb, [MSayi(c) for c in sb.c], model.amac)
        if not t.en_iyi_mi():
            tablolar.append(t.anlik("Dual simpleks başlangıç tablosu", not_="Başlangıç çözümü en iyi (dual uygun) değil."))
            notlar.append("Dual simpleks için başlangıç tablosu en iyi olmalı; büyük M ya da iki aşamalı yöntemi kullanın.")
            return _sonuc_derle(model, yontem, t, tablolar, "dual_uygun_degil", notlar)
        durum = _dual_dongu(t, tablolar, en_fazla)
        return _sonuc_derle(model, yontem, t, tablolar, durum, notlar)

    raise ValueError("yontem 'buyuk_m', 'iki_asamali' ya da 'dual' olmalı")


def _primal_dongu(t, tablolar, etiket, giren_kurali, giren_esitligi, cikan_esitligi, en_fazla) -> str:
    for adim in range(en_fazla):
        if t.en_iyi_mi():
            tablolar.append(t.anlik(f"{etiket}: {'başlangıç' if adim == 0 else f'{adim}. çözüm'} (en iyi) tablosu"))
            return "en_iyi"
        j = t.giren_sec(giren_kurali, giren_esitligi)
        i = t.cikan_sec(j, cikan_esitligi)
        if i is None:
            tablolar.append(t.anlik(f"{etiket}: {adim}. tablo", giren=j, not_="Anahtar sütunda pozitif eleman yok: amaç sınırsız."))
            return "sinirsiz"
        oran = t.oranlar(j)
        esit = sum(1 for o in oran if o is not None and o == oran[i])
        not_ = "Oranlarda eşitlik (bozulma)." if esit > 1 else ""
        tablolar.append(t.anlik(f"{etiket}: {'başlangıç' if adim == 0 else f'{adim}. çözüm'} tablosu", giren=j, cikan=i, not_=not_))
        t.pivot(i, j)
    tablolar.append(t.anlik(f"{etiket}: yineleme sınırı"))
    return "yineleme_siniri"


def _dual_dongu(t, tablolar, en_fazla) -> str:
    for adim in range(en_fazla):
        negatif = [i for i in range(t.m) if t.cv[i] < 0]
        if not negatif:
            tablolar.append(t.anlik(f"Dual simpleks: {'başlangıç' if adim == 0 else f'{adim}. çözüm'} (en iyi) tablosu"))
            return "en_iyi"
        en = min(t.cv[i] for i in negatif)
        i = [k for k in negatif if t.cv[k] == en][0]
        zc = t.zc()
        aday = [j for j in range(len(zc)) if t.aktif[j] and j not in t.temel and t.govde[i][j] < 0]
        if not aday:
            tablolar.append(t.anlik(f"Dual simpleks: {adim}. tablo", cikan=i, not_="Anahtar satırda negatif eleman yok: uygun çözüm yok."))
            return "uygun_degil"
        oran = {j: abs(zc[j] / t.govde[i][j]) for j in aday}
        en_oran = min(oran.values())
        j = [k for k in aday if oran[k] == en_oran][0]
        tablolar.append(t.anlik(f"Dual simpleks: {'başlangıç' if adim == 0 else f'{adim}. çözüm'} tablosu", giren=j, cikan=i))
        t.pivot(i, j)
    tablolar.append(t.anlik("Dual simpleks: yineleme sınırı"))
    return "yineleme_siniri"


def _yapaylari_cikar(t: SimpleksTablosu, notlar: list[str]) -> None:
    """Birinci aşama sonunda sıfır düzeyinde temelde kalan yapayları temelden çıkarır; olmazsa satırı siler."""
    i = 0
    while i < t.m:
        j = t.temel[i]
        if t.sb.turler[j] == "yapay":
            aday = [k for k in range(len(t.sb.sutunlar)) if t.sb.turler[k] != "yapay" and k not in t.temel and t.govde[i][k] != 0]
            if aday:
                t.pivot(i, aday[0])
                notlar.append(f"Sıfır düzeyindeki {t.sb.sutunlar[j]} temelden çıkarıldı (bozulmuş pivot).")
            else:
                notlar.append(f"{t.sb.sutunlar[j]} satırı fazlalık kısıt: tablodan silindi.")
                del t.govde[i]
                del t.cv[i]
                del t.temel[i]
                continue
        i += 1


def ters_matris(B: Sequence[Sequence[Fraction]]) -> list[list[Fraction]]:
    """Kesin Gauss-Jordan ile ters matris."""
    n = len(B)
    a = [list(map(kesir, r)) + [Fraction(int(i == j)) for j in range(n)] for i, r in enumerate(B)]
    for k in range(n):
        p = next((i for i in range(k, n) if a[i][k] != 0), None)
        if p is None:
            raise ZeroDivisionError("matris tekil: temel bağımsız sütunlardan oluşmuyor")
        a[k], a[p] = a[p], a[k]
        piv = a[k][k]
        a[k] = [v / piv for v in a[k]]
        for i in range(n):
            if i != k and a[i][k] != 0:
                f = a[i][k]
                a[i] = [v - f * w for v, w in zip(a[i], a[k])]
    return [r[n:] for r in a]


def _sonuc_derle(model, yontem, t: SimpleksTablosu, tablolar, durum, notlar) -> SimpleksSonucu:
    sb = t.sb
    ss = SimpleksSonucu(model=model, yontem=yontem, durum=durum, tablolar=tablolar, tablo=t, notlar=notlar)
    ss.bozulma = any(v == 0 for anl in tablolar for v in anl.cv)
    if durum == "en_iyi":
        xs = t.cozum()
        for j, ad in enumerate(model.degiskenler):
            ss.x[ad] = sum((carp * xs[s] for s, carp in sb.degisken_haritasi[j]), Fraction(0))
        ss.z = sum((ci * ss.x[ad] for ci, ad in zip(model.c, model.degiskenler)), Fraction(0))
        # gölge fiyat: y = C_B B^-1 (yapay maliyeti 0), özgün kısıta satır çarpanıyla toplanır
        cb = [sb.c[j] if sb.turler[j] != "yapay" else Fraction(0) for j in t.temel]
        B = [[sb.A[r][j] for j in t.temel] for r in range(len(sb.A))]
        if len(t.temel) == len(sb.A):
            Binv = ters_matris(B)
            y = [sum(cb[i] * Binv[i][r] for i in range(len(cb))) for r in range(len(sb.A))]
            for k in model.kisitlar:
                ss.golge_fiyat[k.ad] = Fraction(0)
            for r, (kaynak, carp) in enumerate(sb.satir_kaynagi):
                ss.golge_fiyat[model.kisitlar[kaynak].ad] += y[r] * carp
        else:
            notlar.append("Fazlalık satır silindiği için gölge fiyatlar hesaplanmadı; coz() kullanın.")
        for k in model.kisitlar:
            sol = k.sol([ss.x[a] for a in model.degiskenler])
            ss.aylak[k.ad] = (k.sag - sol) if k.isaret == "<=" else (sol - k.sag) if k.isaret == ">=" else Fraction(0)
        zc = t.zc()
        for j, ad in enumerate(model.degiskenler):
            s, _ = sb.degisken_haritasi[j][0]
            ss.indirgenmis[ad] = zc[s].a
        ss.alternatif = any(
            t.aktif[j] and j not in t.temel and sb.turler[j] != "yapay" and zc[j] == 0 for j in range(len(zc))
        )
        ss.bozulma = ss.bozulma or any(v == 0 for v in t.cv)
    ss.sonuc = _sonuc_nesnesi(ss)
    return ss


def _sonuc_nesnesi(ss: SimpleksSonucu) -> Sonuc:
    model = ss.model
    yontem_adi = {"buyuk_m": "Simpleks (büyük M)", "iki_asamali": "Simpleks (iki aşamalı)", "dual": "Dual simpleks"}[ss.yontem]
    vars_ = [
        Varsayim("uygun çözüm", ss.durum not in ("uygun_degil",), "kısıtlar birlikte sağlanabiliyor" if ss.durum != "uygun_degil" else "kısıtlar çelişkili", "kısıt yönlerini ve sağ tarafları gözden geçirin"),
        Varsayim("sınırlı amaç", ss.durum != "sinirsiz", "amaç sonlu bir en iyi değere ulaşıyor" if ss.durum != "sinirsiz" else "amaç sınırsız artıyor / azalıyor", "eksik kısıt (kapasite, talep) olabilir"),
    ]
    if ss.durum == "en_iyi":
        vars_.append(Varsayim("tek en iyi çözüm", not ss.alternatif, "alternatif en iyi köşe yok" if not ss.alternatif else "Zj - Cj = 0 olan temel dışı değişken var: alternatif en iyi çözümler", "alternatif_cozum() ile diğer köşeyi inceleyin; ikincil bir amaçla seçim yapın"))
        vars_.append(Varsayim("bozulmamışlık", not ss.bozulma, "hiçbir tabloda sıfır değerli temel değişken yok" if not ss.bozulma else "sıfır değerli temel değişken (bozulma) görüldü", "gölge fiyatlar tek yönlü geçerli olabilir"))
    if ss.durum == "en_iyi":
        en_ad, en_y = max(ss.golge_fiyat.items(), key=lambda kv: abs(kv[1]), default=(None, None))
        etki = {"ad": "en yüksek gölge fiyat", "deger": en_y, "kisit": en_ad, "yorum": f"'{en_ad}' kısıtının sağ tarafı 1 birim artarsa Z yaklaşık {kesir_metni(en_y)} değişir"} if en_ad else None
        bag = [k for k, v in ss.aylak.items() if v == 0]
        yorum = (
            f"En iyi Z = {kesir_metni(ss.z)}; " + ", ".join(f"{a} = {kesir_metni(v)}" for a, v in ss.x.items())
            + (f". Bağlayıcı kısıtlar: {', '.join(bag)}" if bag else "")
            + (f"; en değerli kaynak '{en_ad}' (gölge fiyat {kesir_metni(en_y)})." if en_ad and en_y else ".")
        )
        return Sonuc(yontem_adi, ss.z, yorum, istatistik_adi=f"Z{model.amac}", etki=etki, varsayimlar=vars_,
                     ek={"x": ss.x, "golge_fiyat": ss.golge_fiyat, "aylak": ss.aylak, "indirgenmis": ss.indirgenmis, "tablo_sayisi": len(ss.tablolar), "notlar": ss.notlar})
    durum_metni = {"sinirsiz": "Amaç sınırsız: en iyi çözüm yok.", "uygun_degil": "Uygun çözüm yok: kısıtlar birlikte sağlanamıyor.",
                   "dual_uygun_degil": "Dual simpleks uygulanamaz: başlangıç tablosu en iyi değil.", "yineleme_siniri": "Yineleme sınırına ulaşıldı."}[ss.durum]
    return Sonuc(yontem_adi, None, durum_metni, istatistik_adi=f"Z{model.amac}", varsayimlar=vars_, ek={"durum": ss.durum, "notlar": ss.notlar})
