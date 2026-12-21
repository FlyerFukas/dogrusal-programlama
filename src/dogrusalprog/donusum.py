"""Biçim dönüşümleri (Bölüm 4.2): kanonik biçim, standart biçim, mutlak değerli kısıt.

- Kanonik: amaç en büyükleme, tüm kısıtlar ≤, tüm değişkenler ≥ 0. En küçükleme (-1) ile, ≥ kısıt (-1) ile,
  eşitlik iki ≤ ile, serbest değişken x = x⁺ - x⁻ ile, x ≤ 0 değişken x = -x' ile çevrilir.
- Standart: tüm kısıtlar eşitlik (aylak / artık değişkenle), değişkenler ≥ 0; amaç yönü korunur.
- |Σ a_j x_j| ≤ b  ⇔  Σ a_j x_j ≤ b ve -Σ a_j x_j ≤ b.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Sequence

from .model import DPModeli, Kisit
from .ortak import kesir

__all__ = ["kanonik_bicim", "standart_bicim", "mutlak_kisit", "en_iyilemenin_yonunu_cevir"]


def _acilmis_degiskenler(model: DPModeli) -> tuple[list[str], list[list[tuple[int, int]]]]:
    adlar: list[str] = []
    harita: list[list[tuple[int, int]]] = []
    for ad, s in zip(model.degiskenler, model.isaretler):
        if s == ">=0":
            harita.append([(len(adlar), 1)])
            adlar.append(ad)
        elif s == "<=0":
            harita.append([(len(adlar), -1)])
            adlar.append(ad + "'")
        else:
            harita.append([(len(adlar), 1), (len(adlar) + 1, -1)])
            adlar += [ad + "+", ad + "-"]
    return adlar, harita


def _ac(kats: Sequence[Fraction], harita, n: int) -> list[Fraction]:
    yeni = [Fraction(0)] * n
    for j, a in enumerate(kats):
        for s, carp in harita[j]:
            yeni[s] += a * carp
    return yeni


def en_iyilemenin_yonunu_cevir(model: DPModeli) -> DPModeli:
    """Z_enk = Σc x  ⇔  Z_enb = Σ(-c) x (en iyi nokta aynı, değer ters işaretli)."""
    return model.kopya(amac="enb" if model.amac == "enk" else "enk", c=[-c for c in model.c])


def kanonik_bicim(model: DPModeli) -> DPModeli:
    """kaynaktaki kanonik biçim: Z_enb, tüm kısıtlar ≤, tüm değişkenler ≥ 0."""
    adlar, harita = _acilmis_degiskenler(model)
    n = len(adlar)
    c = _ac(model.c, harita, n)
    if model.amac == "enk":
        c = [-v for v in c]
    kisitlar: list[Kisit] = []
    for k in model.kisitlar:
        a = _ac(k.katsayilar, harita, n)
        if k.isaret == "<=":
            kisitlar.append(Kisit(a, "<=", k.sag, k.ad))
        elif k.isaret == ">=":
            kisitlar.append(Kisit([-v for v in a], "<=", -k.sag, k.ad))
        else:
            kisitlar.append(Kisit(a, "<=", k.sag, k.ad + "(≤)"))
            kisitlar.append(Kisit([-v for v in a], "<=", -k.sag, k.ad + "(≥)"))
    return DPModeli("enb", c, kisitlar, degiskenler=adlar, ad=f"{model.ad} kanonik".strip())


def standart_bicim(model: DPModeli) -> DPModeli:
    """kaynaktaki standart biçim: eşitlik kısıtları, aylak (+) / artık (-) değişkenler, x ≥ 0.

    Aylak / artık değişkenler x_{n+1}, x_{n+2}, ... adıyla kısıt sırasında eklenir (değişken adları x1..xn
    değilse s1, s2, ...).
    """
    adlar, harita = _acilmis_degiskenler(model)
    n = len(adlar)
    x_adli = all(len(a) > 1 and a[0] == "x" and a[1:].isdigit() for a in model.degiskenler)
    ekler = [i for i, k in enumerate(model.kisitlar) if k.isaret != "="]
    ek_ad = [f"x{model.n + t + 1}" if x_adli else f"s{t + 1}" for t in range(len(ekler))]
    c = _ac(model.c, harita, n) + [Fraction(0)] * len(ekler)
    kisitlar = []
    for i, k in enumerate(model.kisitlar):
        a = _ac(k.katsayilar, harita, n) + [Fraction(0)] * len(ekler)
        if i in ekler:
            a[n + ekler.index(i)] = Fraction(1 if k.isaret == "<=" else -1)
        kisitlar.append(Kisit(a, "=", k.sag, k.ad))
    return DPModeli(model.amac, c, kisitlar, degiskenler=adlar + ek_ad, ad=f"{model.ad} standart".strip())


def mutlak_kisit(katsayilar: Sequence, sag, ad: str = "") -> list[Kisit]:
    """|Σ a_j x_j| ≤ b kısıtını iki doğrusal kısıta açar."""
    a = [kesir(v) for v in katsayilar]
    return [Kisit(a, "<=", sag, f"{ad}(+)" if ad else ""), Kisit([-v for v in a], "<=", sag, f"{ad}(-)" if ad else "")]
