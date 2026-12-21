"""Konvekslik denetimi (Bölüm 2): Hessian asal minörleri, tek değişkenli uç nokta testi.

Ölçüt (klasik teoremleri):
- Tüm asal minörler ≥ 0 ⇒ konveks (yarı tanımlı pozitif). Başta gelen asal minörlerin hepsi > 0 ⇒ kesin konveks.
- Sıfırdan farklı her k. asal minör (-1)^k işaretinde ⇒ konkav. Başta gelenler (-1)^k işaretinde, sıfırdan
  farklı ⇒ kesin konkav.
- İkisi de değilse ne konveks ne konkav.

Not: "başta gelen" (leading) minörlerin ≥ 0 olması tek başına konveksliği göstermez; tüm asal minörlere
bakılır ([[0, 0], [0, -1]] örneği). Fonksiyon sembolik verilirse (sympy) Hessian kendiliğinden kurulur.
"""

from __future__ import annotations

from fractions import Fraction
from itertools import combinations
from typing import Any, Sequence

from .ortak import Sonuc, Varsayim, kesir, kesir_metni

__all__ = ["asal_minorler", "basta_gelen_minorler", "hessian_siniflandir", "konvekslik", "uc_nokta_testi"]


def _det(M: list[list[Fraction]]) -> Fraction:
    n = len(M)
    a = [list(r) for r in M]
    det = Fraction(1)
    for k in range(n):
        p = next((i for i in range(k, n) if a[i][k] != 0), None)
        if p is None:
            return Fraction(0)
        if p != k:
            a[k], a[p] = a[p], a[k]
            det = -det
        det *= a[k][k]
        for i in range(k + 1, n):
            f = a[i][k] / a[k][k]
            a[i] = [x - f * y for x, y in zip(a[i], a[k])]
    return det


def _kare(H: Sequence[Sequence[Any]]) -> list[list[Fraction]]:
    M = [[kesir(v) for v in r] for r in H]
    if any(len(r) != len(M) for r in M):
        raise ValueError("Hessian kare matris olmalı")
    if any(M[i][j] != M[j][i] for i in range(len(M)) for j in range(len(M))):
        raise ValueError("Hessian simetrik olmalı (ikinci kısmi türevler sürekliyse ∂²f/∂xi∂xj = ∂²f/∂xj∂xi)")
    return M


def asal_minorler(H: Sequence[Sequence[Any]]) -> dict[int, list[tuple[tuple[int, ...], Fraction]]]:
    """k = 1..n için tüm k x k asal minörler: {k: [(indisler, değer), ...]}."""
    M = _kare(H)
    n = len(M)
    return {k: [(s, _det([[M[i][j] for j in s] for i in s])) for s in combinations(range(n), k)] for k in range(1, n + 1)}


def basta_gelen_minorler(H: Sequence[Sequence[Any]]) -> list[Fraction]:
    M = _kare(H)
    return [_det([r[:k] for r in M[:k]]) for k in range(1, len(M) + 1)]


def hessian_siniflandir(H: Sequence[Sequence[Any]]) -> Sonuc:
    """Sabit (sayısal) Hessian'a göre fonksiyonun konveks / konkav sınıfı."""
    tum = asal_minorler(H)
    bas = basta_gelen_minorler(H)
    konveks = all(v >= 0 for k in tum for _, v in tum[k])
    konkav = all(v == 0 or (v > 0) == (k % 2 == 0) for k in tum for _, v in tum[k])
    kesin_konveks = all(v > 0 for v in bas)
    kesin_konkav = all(v != 0 and (v > 0) == (k % 2 == 0) for k, v in enumerate(bas, start=1))
    if kesin_konveks:
        sinif = "kesin konveks"
    elif kesin_konkav:
        sinif = "kesin konkav"
    elif konveks and konkav:
        sinif = "hem konveks hem konkav (doğrusal)"
    elif konveks:
        sinif = "konveks"
    elif konkav:
        sinif = "konkav"
    else:
        sinif = "ne konveks ne konkav"
    v = [Varsayim("simetrik Hessian", True, "ikinci kısmi türevler sürekli kabul edildi")]
    yorum = {
        "kesin konveks": "Fonksiyon kesin konveks: yerel en küçük, mutlak en küçüktür ve tektir.",
        "konveks": "Fonksiyon konveks: her yerel en küçük, mutlak en küçüktür.",
        "kesin konkav": "Fonksiyon kesin konkav: yerel en büyük, mutlak en büyüktür ve tektir.",
        "konkav": "Fonksiyon konkav: her yerel en büyük, mutlak en büyüktür.",
        "hem konveks hem konkav (doğrusal)": "Hessian sıfır: fonksiyon doğrusal (hem konveks hem konkav).",
        "ne konveks ne konkav": "Fonksiyon ne konveks ne konkav: yerel uç noktalar mutlak olmayabilir, çok başlangıçlı arama gerekir.",
    }[sinif]
    return Sonuc("Hessian asal minör testi", None, yorum, istatistik_adi="sınıf",
                 varsayimlar=v, ek={"sinif": sinif, "basta_gelen": bas, "asal_minorler": {k: [val for _, val in vs] for k, vs in tum.items()}})


def konvekslik(ifade: str, degiskenler: Sequence[str]) -> Sonuc:
    """Sembolik fonksiyonun Hessian'ını (sympy) kurar; sabitse sınıflandırır, değilse minörleri ifade olarak verir.

    Örnek: konvekslik("x1**2 + 2*x1*x2 + 3*x2**2", ["x1", "x2"]).
    """
    try:
        import sympy as sp
    except ImportError as e:  # pragma: no cover
        raise ImportError("konvekslik() için sympy kurun: pip install sympy") from e
    semboller = sp.symbols(list(degiskenler))
    f = sp.sympify(ifade, locals=dict(zip(degiskenler, semboller)))
    H = sp.hessian(f, semboller)
    if all(e.is_number for e in H):
        s = hessian_siniflandir([[Fraction(str(sp.nsimplify(e))) for e in H.row(i)] for i in range(H.rows)])
        s.ek["hessian"] = [[str(e) for e in H.row(i)] for i in range(H.rows)]
        return s
    bas = [sp.simplify(H[:k, :k].det()) for k in range(1, H.rows + 1)]
    yorum = ("Hessian değişkene bağlı: konvekslik bölgeye göre değişir; başta gelen minörler " + ", ".join(f"H{k + 1} = {b}" for k, b in enumerate(bas)) + ".")
    return Sonuc("Hessian asal minör testi (sembolik)", None, yorum, istatistik_adi="sınıf",
                 varsayimlar=[Varsayim("sabit Hessian", False, "Hessian sabit değil", "minörlerin işaretini ilgilenilen bölge S üzerinde inceleyin")],
                 ek={"sinif": "bölgeye bağlı", "hessian": [[str(e) for e in H.row(i)] for i in range(H.rows)], "basta_gelen": [str(b) for b in bas]})


def uc_nokta_testi(ifade: str, degisken: str = "x", nokta: Any = None) -> Sonuc:
    """Tek değişkenli f için f'(x*) = 0 noktalarını bulur ve yüksek mertebe türev testiyle sınıflar.

    Teorem (literatürdeki tam hali): f'(x*) = ... = f^(n-1)(x*) = 0 ve f^(n)(x*) ≠ 0 ise
    n tek ⇒ dönüm noktası; n çift ⇒ f^(n)(x*) > 0 en küçük, < 0 en büyük.
    """
    import sympy as sp

    x = sp.Symbol(degisken)
    f = sp.sympify(ifade, locals={degisken: x})
    noktalar = [nokta] if nokta is not None else sp.solve(sp.diff(f, x), x)
    sinif = {}
    for x0 in noktalar:
        x0 = sp.nsimplify(x0)
        n, tur = 1, None
        while n <= 12:
            d = sp.simplify(sp.diff(f, x, n).subs(x, x0))
            if d != 0:
                if n == 1:
                    tur = "durağan değil"
                elif n % 2 == 1:
                    tur = "dönüm noktası"
                else:
                    tur = "en küçük" if d > 0 else "en büyük"
                break
            n += 1
        sinif[str(x0)] = {"sinif": tur or "belirlenemedi", "mertebe": n}
    yorum = "; ".join(f"x* = {k}: {v['sinif']} (ilk sıfırdan farklı türev {v['mertebe']}. mertebe)" for k, v in sinif.items()) or "f'(x) = 0 çözümü yok."
    return Sonuc("Uç nokta testi (yüksek mertebe türev)", None, yorum, ek={"noktalar": sinif})
