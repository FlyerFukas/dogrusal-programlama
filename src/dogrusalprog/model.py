"""Doğrusal programlama modeli: amaç, kısıtlar, değişken işaretleri.

Model iki yolla kurulur:

1. Doğrudan: `DPModeli("enb", c=[2, 3], kisitlar=[Kisit([6, 4], "<=", 20, "bakır"), ...])`
2. Metinden (kaynaktaki yazımla):

       DPModeli.metinden('''
           enb: 2x1 + 3x2
           bakır: 6x1 + 4x2 <= 20
           3x1 + x2 <= 30
           x1 + x2 <= 40
       ''')

Katsayılar kesin kesir (`Fraction`) olarak saklanır: 0.15 ondalığı 3/20 olur, simpleks tabloları elle çözülen
kaynaktaki kesirleri aynen üretir. Varsayılan değişken işareti `>=0` (negatif olmama koşulu);
`x3 serbest` ya da `x3 <= 0` satırları işareti değiştirir.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Iterable, Sequence

import numpy as np

from .ortak import kesir, kesir_metni

__all__ = ["Kisit", "DPModeli", "ISARETLER", "DEGISKEN_ISARETLERI"]

ISARETLER = ("<=", ">=", "=")
DEGISKEN_ISARETLERI = (">=0", "<=0", "serbest")

_AMAC_ESANLAM = {
    "enb": "enb", "max": "enb", "maks": "enb", "zenb": "enb", "zmax": "enb", "maksimum": "enb",
    "enk": "enk", "min": "enk", "zenk": "enk", "zmin": "enk", "minimum": "enk",
}


@dataclass
class Kisit:
    """Tek kısıt: Σ katsayilar[j] x_j (isaret) sag."""

    katsayilar: list[Fraction]
    isaret: str
    sag: Fraction
    ad: str = ""

    def __post_init__(self) -> None:
        isaret = self.isaret.replace("≤", "<=").replace("≥", ">=").replace("==", "=").strip()
        if isaret not in ISARETLER:
            raise ValueError(f"kısıt işareti {self.isaret!r} tanınmadı; '<=', '>=' ya da '=' olmalı")
        self.isaret = isaret
        self.katsayilar = [kesir(a) for a in self.katsayilar]
        self.sag = kesir(self.sag)

    def sol(self, x: Sequence) -> Fraction | float:
        return sum(a * xi for a, xi in zip(self.katsayilar, x))


@dataclass
class DPModeli:
    """Doğrusal programlama modeli.

    amac: "enb" (en büyükleme) ya da "enk" (en küçükleme); "max" / "min" de kabul edilir.
    c: amaç katsayıları. kisitlar: `Kisit` listesi.
    degiskenler: adlar (varsayılan x1..xn). isaretler: her değişken için ">=0", "<=0" ya da "serbest".
    """

    amac: str
    c: list[Fraction]
    kisitlar: list[Kisit]
    degiskenler: list[str] = field(default_factory=list)
    isaretler: list[str] = field(default_factory=list)
    ad: str = ""

    def __post_init__(self) -> None:
        amac = _AMAC_ESANLAM.get(str(self.amac).lower().strip())
        if amac is None:
            raise ValueError(f"amaç {self.amac!r} tanınmadı; 'enb' / 'max' ya da 'enk' / 'min' olmalı")
        self.amac = amac
        self.c = [kesir(ci) for ci in self.c]
        n = len(self.c)
        if n == 0:
            raise ValueError("modelde en az bir karar değişkeni olmalı")
        if not self.degiskenler:
            self.degiskenler = [f"x{j + 1}" for j in range(n)]
        if len(self.degiskenler) != n:
            raise ValueError(f"{n} amaç katsayısı ama {len(self.degiskenler)} değişken adı var")
        if len(set(self.degiskenler)) != n:
            raise ValueError("değişken adları tekrar ediyor")
        if not self.isaretler:
            self.isaretler = [">=0"] * n
        self.isaretler = [_isaret_normalle(s) for s in self.isaretler]
        if len(self.isaretler) != n:
            raise ValueError("her değişken için bir işaret verilmeli")
        for i, k in enumerate(self.kisitlar):
            if not isinstance(k, Kisit):
                raise TypeError("kisitlar Kisit nesnelerinden oluşmalı")
            if len(k.katsayilar) != n:
                raise ValueError(
                    f"{i + 1}. kısıtta {len(k.katsayilar)} katsayı var, model {n} değişkenli"
                )
            if not k.ad:
                k.ad = f"K{i + 1}"

    # ---- boyutlar ve matris görünümleri -------------------------------------------------
    @property
    def n(self) -> int:
        return len(self.c)

    @property
    def m(self) -> int:
        return len(self.kisitlar)

    @property
    def A(self) -> np.ndarray:
        return np.array([[float(a) for a in k.katsayilar] for k in self.kisitlar], dtype=float).reshape(self.m, self.n)

    @property
    def b(self) -> np.ndarray:
        return np.array([float(k.sag) for k in self.kisitlar], dtype=float)

    @property
    def c_dizi(self) -> np.ndarray:
        return np.array([float(ci) for ci in self.c], dtype=float)

    # ---- değerlendirme ------------------------------------------------------------------
    def amac_degeri(self, x: Sequence) -> Fraction | float:
        return sum(ci * xi for ci, xi in zip(self.c, x))

    def uygun_mu(self, x: Sequence, tol: float = 1e-9) -> bool:
        """x tüm kısıtları ve işaret koşullarını sağlıyor mu?"""
        for xi, s in zip(x, self.isaretler):
            if s == ">=0" and xi < -tol:
                return False
            if s == "<=0" and xi > tol:
                return False
        for k in self.kisitlar:
            sol = k.sol(x)
            if k.isaret == "<=" and sol > k.sag + tol:
                return False
            if k.isaret == ">=" and sol < k.sag - tol:
                return False
            if k.isaret == "=" and abs(sol - k.sag) > tol:
                return False
        return True

    def kopya(self, **degisiklik) -> "DPModeli":
        alanlar = dict(
            amac=self.amac,
            c=list(self.c),
            kisitlar=[Kisit(list(k.katsayilar), k.isaret, k.sag, k.ad) for k in self.kisitlar],
            degiskenler=list(self.degiskenler),
            isaretler=list(self.isaretler),
            ad=self.ad,
        )
        alanlar.update(degisiklik)
        return DPModeli(**alanlar)

    # ---- yazım --------------------------------------------------------------------------
    def __str__(self) -> str:
        satirlar = [f"Z{self.amac} = {_ifade(self.c, self.degiskenler)}"]
        for k in self.kisitlar:
            isaret = {"<=": "≤", ">=": "≥", "=": "="}[k.isaret]
            satirlar.append(f"  {k.ad}: {_ifade(k.katsayilar, self.degiskenler)} {isaret} {kesir_metni(k.sag)}")
        gruplar: dict[str, list[str]] = {}
        for ad, s in zip(self.degiskenler, self.isaretler):
            gruplar.setdefault(s, []).append(ad)
        for s, adlar in gruplar.items():
            satirlar.append(f"  {', '.join(adlar)} {'≥ 0' if s == '>=0' else '≤ 0' if s == '<=0' else 'serbest'}")
        return "\n".join(satirlar)

    # ---- metinden kurma -----------------------------------------------------------------
    @classmethod
    def metinden(cls, metin: str, ad: str = "") -> "DPModeli":
        """kaynaktaki yazımla model kurar.

        Satırlar yeni satır ya da ';' ile ayrılır. İlk anlamlı satır amaçtır: "enb: 2x1 + 3x2",
        "Zmax = 2x1 + 3x2", "min 5x1 + 3x2". Kısıtlarda iki taraf da doğrusal olabilir
        ("x4 >= 0.1x2 + 0.1x5"); "ad: ..." öneki kısıta ad verir; "#" sonrası yorumdur.
        "x1, x2 >= 0" satırları varsayılanı tekrarlar ve yok sayılır; "x3 serbest" ya da
        "x3 <= 0" işaret koşulu koyar. Parantez desteklenmez (açık yazın).
        """
        satirlar = []
        for ham in re.split(r"[;\n]", metin):
            s = ham.split("#")[0].strip()
            if s:
                satirlar.append(s)
        if not satirlar:
            raise ValueError("boş model metni")

        amac_satir = satirlar[0]
        eslesme = re.match(r"^\s*([A-Za-zçğıöşüÇĞİÖŞÜ]+)\s*[:=]?\s*(.*)$", amac_satir)
        if not eslesme or _AMAC_ESANLAM.get(eslesme.group(1).lower()) is None:
            raise ValueError(f"ilk satır amaç olmalı ('enb: ...' ya da 'enk: ...'), gelen: {amac_satir!r}")
        amac = _AMAC_ESANLAM[eslesme.group(1).lower()]
        amac_ifade = eslesme.group(2).lstrip("=:").strip()
        sira: list[str] = []
        amac_kats, amac_sabit = _dogrusal_coz(amac_ifade, sira)
        if amac_sabit != 0:
            raise ValueError("amaç fonksiyonunda sabit terim desteklenmez (en iyi noktayı değiştirmez, çıkarın)")

        ham_kisitlar: list[tuple[dict, str, Fraction, str]] = []
        isaret_atamalari: dict[str, str] = {}
        for s in satirlar[1:]:
            k_ad = ""
            m_ad = re.match(r"^([A-Za-zçğıöşüÇĞİÖŞÜ_][\wçğıöşüÇĞİÖŞÜ .\-]*?)\s*:\s*(.+)$", s)
            if m_ad and not re.search(r"(<=|>=|=|≤|≥)", m_ad.group(1)):
                k_ad, s = m_ad.group(1).strip(), m_ad.group(2)
            s = s.replace("≤", "<=").replace("≥", ">=").replace("==", "=")
            m_serbest = re.match(r"^([\w\s,çğıöşüÇĞİÖŞÜ]+?)\s+(serbest|sınırsız|sinirsiz|işaretçe sınırlandırılmamış)$", s, re.I)
            if m_serbest:
                for v in _ad_listesi(m_serbest.group(1)):
                    isaret_atamalari[v] = "serbest"
                continue
            m_isaret = re.match(r"^([A-Za-zçğıöşüÇĞİÖŞÜ_][\wçğıöşüÇĞİÖŞÜ]*(?:\s*,\s*[A-Za-zçğıöşüÇĞİÖŞÜ_][\wçğıöşüÇĞİÖŞÜ]*)*)\s*(>=|<=)\s*0$", s)
            if m_isaret:
                for v in _ad_listesi(m_isaret.group(1)):
                    isaret_atamalari[v] = ">=0" if m_isaret.group(2) == ">=" else "<=0"
                continue
            parca = re.split(r"(<=|>=|=)", s)
            if len(parca) != 3:
                raise ValueError(f"kısıt anlaşılamadı (tek bir <=, >= ya da = olmalı): {s!r}")
            sol_k, sol_s = _dogrusal_coz(parca[0], sira)
            sag_k, sag_s = _dogrusal_coz(parca[2], sira)
            kats = dict(sol_k)
            for v, a in sag_k.items():
                kats[v] = kats.get(v, Fraction(0)) - a
            ham_kisitlar.append((kats, parca[1], sag_s - sol_s, k_ad))

        for v in isaret_atamalari:
            if v not in sira:
                sira.append(v)
        c = [amac_kats.get(v, Fraction(0)) for v in sira]
        kisitlar = [Kisit([k.get(v, Fraction(0)) for v in sira], isr, sag, kad) for k, isr, sag, kad in ham_kisitlar]
        isaretler = [isaret_atamalari.get(v, ">=0") for v in sira]
        return cls(amac, c, kisitlar, degiskenler=sira, isaretler=isaretler, ad=ad)


# ---- yardımcılar ---------------------------------------------------------------------------
_TERIM = re.compile(
    r"([+\-−])?\s*(\d+(?:[.,]\d+)?(?:\s*/\s*\d+(?:[.,]\d+)?)?)?\s*\*?\s*([A-Za-zçğıöşüÇĞİÖŞÜ_][\wçğıöşüÇĞİÖŞÜ]*)?"
)


def _dogrusal_coz(ifade: str, sira: list[str]) -> tuple[dict[str, Fraction], Fraction]:
    """'2x1 - 3/2 x2 + 4' gibi bir ifadeyi ({değişken: katsayı}, sabit) olarak çözer."""
    if "(" in ifade or ")" in ifade:
        raise ValueError(f"parantez desteklenmez, ifadeyi açık yazın: {ifade!r}")
    kats: dict[str, Fraction] = {}
    sabit = Fraction(0)
    s = ifade.strip()
    if not s:
        return kats, sabit
    poz = 0
    while poz < len(s):
        if s[poz].isspace():
            poz += 1
            continue
        m = _TERIM.match(s, poz)
        if not m or m.end() == poz or (m.group(2) is None and m.group(3) is None):
            raise ValueError(f"ifade anlaşılamadı: {ifade!r} (konum {poz})")
        isaret = -1 if m.group(1) in ("-", "−") else 1
        if m.group(2):
            pay_payda = m.group(2).replace(",", ".").replace(" ", "")
            if "/" in pay_payda:
                p, q = pay_payda.split("/")
                sayi = Fraction(p) / Fraction(q)
            else:
                sayi = Fraction(pay_payda)
        else:
            sayi = Fraction(1)
        if m.group(3):
            v = m.group(3)
            if v not in sira:
                sira.append(v)
            kats[v] = kats.get(v, Fraction(0)) + isaret * sayi
        else:
            sabit += isaret * sayi
        poz = m.end()
    return kats, sabit


def _ad_listesi(metin: str) -> list[str]:
    return [p.strip() for p in re.split(r"[,\s]+", metin) if p.strip()]


def _isaret_normalle(s: str) -> str:
    s2 = str(s).replace(" ", "").replace("≥", ">=").replace("≤", "<=").lower()
    es = {">=0": ">=0", "<=0": "<=0", "serbest": "serbest", "free": "serbest", "sinirsiz": "serbest", "sınırsız": "serbest"}
    if s2 not in es:
        raise ValueError(f"değişken işareti {s!r} tanınmadı; {DEGISKEN_ISARETLERI} olmalı")
    return es[s2]


def _ifade(kats: Iterable[Fraction], adlar: Sequence[str]) -> str:
    parcalar = []
    for a, v in zip(kats, adlar):
        if a == 0:
            continue
        isaret = "-" if a < 0 else "+"
        mutlak = -a if a < 0 else a
        sayi = "" if mutlak == 1 else kesir_metni(mutlak)
        parcalar.append(f"{isaret} {sayi}{v}")
    if not parcalar:
        return "0"
    metin = " ".join(parcalar)
    return metin[2:] if metin.startswith("+ ") else "-" + metin[2:]
