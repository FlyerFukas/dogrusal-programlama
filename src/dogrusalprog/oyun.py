"""İki kişili sıfır toplamlı oyunların doğrusal programlamayla çözümü (Bölüm 8 ve ek örnek sorusu).

Kazanç matrisi satır oyuncusuna göredir: a_ij, satır oyuncusu R_i, sütun oyuncusu C_j oynadığında satır
oyuncusunun kazancı (sütun oyuncusunun kaybı).

- Eyer noktası: maks-min = min-maks ise saf strateji yeterli, DP gerekmez.
- Karma strateji (klasik modeli): enb g; Σ_i a_ij p_i ≥ g (her j); Σ p_i = 1; p ≥ 0, g serbest.
  Sütun oyuncusu: enk g; Σ_j a_ij q_j ≤ g (her i); Σ q_j = 1.
- `kesin=True`: matrise k = 1 - min(a) eklenip (değer > 0) klasik dönüşümle kesin kesirli simpleks
  çalıştırılır; p ve q kesir olarak çıkar. Bir oyuncunun stratejisi dualden okunur.
- 2 x n ya da m x 2 oyunlarda `grafik_oyun` alt / üst zarfı kesin hesaplar (ek örnek sorusu 2b).
"""

from __future__ import annotations

from fractions import Fraction
from typing import Sequence

import numpy as np
from scipy.optimize import linprog

from .model import DPModeli, Kisit
from .ortak import Sonuc, Varsayim, kesir, kesir_metni
from .tablo import simpleks

__all__ = ["eyer_noktasi", "oyun_coz", "oyun_modeli", "grafik_oyun"]


def _matris(A: Sequence[Sequence]) -> list[list[Fraction]]:
    M = [[kesir(v) for v in r] for r in A]
    if not M or not M[0] or any(len(r) != len(M[0]) for r in M):
        raise ValueError("kazanç matrisi dikdörtgen ve boş olmayan olmalı")
    return M


def eyer_noktasi(A: Sequence[Sequence]) -> dict:
    """Satır en küçüklerinin en büyüğü (maks-min) ve sütun en büyüklerinin en küçüğü (min-maks)."""
    M = _matris(A)
    satir_min = [min(r) for r in M]
    sutun_max = [max(M[i][j] for i in range(len(M))) for j in range(len(M[0]))]
    maksmin, minmaks = max(satir_min), min(sutun_max)
    eyer = [(i, j) for i in range(len(M)) for j in range(len(M[0])) if M[i][j] == satir_min[i] == maksmin and M[i][j] == sutun_max[j] == minmaks]
    return {"satir_min": satir_min, "sutun_max": sutun_max, "maksmin": maksmin, "minmaks": minmaks, "eyer": eyer, "saf": maksmin == minmaks}


def oyun_modeli(A: Sequence[Sequence], oyuncu: str = "satir") -> DPModeli:
    """Klasik DP modeli (g serbest). oyuncu "satir" ya da "sutun"."""
    M = _matris(A)
    m, n = len(M), len(M[0])
    if oyuncu == "satir":
        kis = [Kisit([M[i][j] for i in range(m)] + [-1], ">=", 0, f"E{j + 1}") for j in range(n)]
        kis.append(Kisit([1] * m + [0], "=", 1, "olasılık"))
        return DPModeli("enb", [0] * m + [1], kis, degiskenler=[f"p{i + 1}" for i in range(m)] + ["g"], isaretler=[">=0"] * m + ["serbest"], ad="satır oyuncusu")
    if oyuncu == "sutun":
        kis = [Kisit([M[i][j] for j in range(n)] + [-1], "<=", 0, f"E{i + 1}") for i in range(m)]
        kis.append(Kisit([1] * n + [0], "=", 1, "olasılık"))
        return DPModeli("enk", [0] * n + [1], kis, degiskenler=[f"q{j + 1}" for j in range(n)] + ["g"], isaretler=[">=0"] * n + ["serbest"], ad="sütun oyuncusu")
    raise ValueError("oyuncu 'satir' ya da 'sutun' olmalı")


def oyun_coz(A: Sequence[Sequence], kesin: bool = True) -> Sonuc:
    """Oyunun değeri ve iki oyuncunun en iyi (karma) stratejileri."""
    M = _matris(A)
    m, n = len(M), len(M[0])
    e = eyer_noktasi(M)
    v: list[Varsayim] = [Varsayim("sıfır toplam", None, "matris satır oyuncusunun kazancı, sütun oyuncusunun kaybı kabul edildi"),
                         Varsayim("eyer noktası", e["saf"], f"maks-min = {kesir_metni(e['maksmin'])}, min-maks = {kesir_metni(e['minmaks'])}",
                                  "eyer noktası yok: karma strateji gerekir (DP ile çözüldü)")]
    if kesin:
        k = 1 - min(min(r) for r in M)
        Mk = [[a + k for a in r] for r in M]
        # sütun oyuncusu: enb Σ v_j, Σ_j a'_ij v_j ≤ 1; değer' = 1 / Σ v
        model = DPModeli("enb", [1] * n, [Kisit(Mk[i], "<=", 1, f"R{i + 1}") for i in range(m)], degiskenler=[f"v{j + 1}" for j in range(n)])
        ss = simpleks(model, "buyuk_m")
        toplam = ss.z
        deger_k = 1 / toplam
        q = [ss.x[f"v{j + 1}"] * deger_k for j in range(n)]
        p = [ss.golge_fiyat[f"R{i + 1}"] * deger_k for i in range(m)]
        deger = deger_k - k
    else:
        Mf = np.array(M, dtype=float)
        rs = linprog(np.r_[np.zeros(m), -1], A_ub=np.c_[-Mf.T, np.ones(n)], b_ub=np.zeros(n), A_eq=[np.r_[np.ones(m), 0]], b_eq=[1],
                     bounds=[(0, None)] * m + [(None, None)], method="highs")
        rq = linprog(np.r_[np.zeros(n), 1], A_ub=np.c_[Mf, -np.ones(m)], b_ub=np.zeros(m), A_eq=[np.r_[np.ones(n), 0]], b_eq=[1],
                     bounds=[(0, None)] * n + [(None, None)], method="highs")
        p, q, deger = list(rs.x[:m]), list(rq.x[:n]), -rs.fun
    v.append(Varsayim("min-maks teoremi", None, f"satır oyuncusu en az {kesir_metni(deger)} garanti eder, sütun oyuncusu en fazla {kesir_metni(deger)} kaybeder"))
    kullanilan = [f"R{i + 1}" for i, pi in enumerate(p) if pi > 0]
    yorum = (f"Oyunun değeri {kesir_metni(deger)}: satır oyuncusu " + ", ".join(f"R{i + 1} %{float(pi) * 100:.4g}" for i, pi in enumerate(p) if pi > 0)
             + " oynayarak rakip ne yaparsa yapsın ortalama bu kazancı garanti eder"
             + (f"; kullanılmayan satır stratejileri: {', '.join(f'R{i + 1}' for i, pi in enumerate(p) if pi == 0)}." if len(kullanilan) < m else "."))
    return Sonuc("Sıfır toplamlı oyun (DP)", deger, yorum, istatistik_adi="g (oyunun değeri)",
                 etki={"ad": "satır oyuncusunun garanti kazancı", "deger": deger, "yorum": "karma strateji ile beklenen en kötü durum kazancı"},
                 varsayimlar=v, ek={"p": p, "q": q, "maksmin": e["maksmin"], "minmaks": e["minmaks"], "eyer": e["eyer"]})


def grafik_oyun(A: Sequence[Sequence]) -> Sonuc:
    """2 x n (satır oyuncusunun iki stratejisi) ya da m x 2 oyunu grafik yöntemle kesin çözer.

    2 x n: E_j(p) = a_1j p + a_2j (1 - p) doğrularının alt zarfının en büyüğü aranır (p ∈ [0, 1]).
    m x 2: üst zarfın en küçüğü (q ∈ [0, 1]). Aday noktalar uçlar ve doğru kesişimleridir.
    """
    M = _matris(A)
    m, n = len(M), len(M[0])
    if m == 2:
        dogrular = [(M[0][j] - M[1][j], M[1][j]) for j in range(n)]  # E = eğim·p + sabit
        zarf, en_iyi_mi = min, max
    elif n == 2:
        dogrular = [(M[i][0] - M[i][1], M[i][1]) for i in range(m)]
        zarf, en_iyi_mi = max, min
    else:
        raise ValueError("grafik yöntem 2 x n ya da m x 2 oyunlar içindir")
    adaylar = {Fraction(0), Fraction(1)}
    for (a1, b1), (a2, b2) in ((d1, d2) for i, d1 in enumerate(dogrular) for d2 in dogrular[i + 1:]):
        if a1 != a2:
            t = (b2 - b1) / (a1 - a2)
            if 0 <= t <= 1:
                adaylar.add(t)
    deger_t = {t: zarf(a * t + b for a, b in dogrular) for t in adaylar}
    en = en_iyi_mi(deger_t.values())
    t_en = sorted(t for t, d in deger_t.items() if d == en)
    t = t_en[0]
    aktif = [k for k, (a, b) in enumerate(dogrular) if a * t + b == en]
    if m == 2:
        strateji = {"p": [t, 1 - t], "etkin_sutunlar": [f"C{k + 1}" for k in aktif]}
        yorum = f"Oyunun değeri {kesir_metni(en)}; satır oyuncusu R1'i {kesir_metni(t)}, R2'yi {kesir_metni(1 - t)} oranında oynar (etkin sütunlar: {', '.join(strateji['etkin_sutunlar'])})."
    else:
        strateji = {"q": [t, 1 - t], "etkin_satirlar": [f"R{k + 1}" for k in aktif]}
        yorum = f"Oyunun değeri {kesir_metni(en)}; sütun oyuncusu C1'i {kesir_metni(t)}, C2'yi {kesir_metni(1 - t)} oranında oynar."
    v = [Varsayim("tek en iyi oran", len(t_en) == 1, "zarfın tepesi tek noktada" if len(t_en) == 1 else f"zarf düz: {', '.join(kesir_metni(x) for x in t_en)} arası tüm oranlar en iyi")]
    return Sonuc("Oyun: grafik yöntem", en, yorum, istatistik_adi="g", varsayimlar=v, ek={"aday_noktalar": deger_t, **strateji})
