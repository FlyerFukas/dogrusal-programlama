"""kaynaktaki örnek ve alıştırma modelleri (sayısal veriler; not metni kopyalanmadı).

Her model kaynakta yazıldığı haliyle kurulur. Kaynakta çelişki varsa iki hali de vardır (ör. "b3_ornek10_metin"
ve "b3_ornek10_sekil"); hangisinin doğru olduğu `dokuman/kaynak'de. Anahtar biçimi:
b<bölüm>_<örnek>; "sinav_" ek örnek, "excel_" Çözücü dosyaları.
"""

from __future__ import annotations

from .model import DPModeli

__all__ = ["ORNEK_MODELLER", "ornek_model", "OYUNLAR"]

ORNEK_MODELLER: dict[str, str] = {
    # ---- Bölüm 1: model kurma
    "b1_ornek1_ulastirma": """
        enk: 20x1A + 45x1B + 35x1C + 30x2A + 25x2B + 45x2C + 15x3A + 55x3B + 25x3C
        F1: x1A + x1B + x1C = 200
        F2: x2A + x2B + x2C = 300
        F3: x3A + x3B + x3C = 500
        A: x1A + x2A + x3A = 300
        B: x1B + x2B + x3B = 450
        C: x1C + x2C + x3C = 250""",
    "b1_ornek2_tavuk": """
        enk: 7x1 + 6x2 + 5x3
        karbonhidrat: 9x1 + 2x2 + 4x3 >= 20
        protein: 3x1 + 8x2 + 6x3 >= 18
        vitamin: x1 + 2x2 + 6x3 >= 15""",
    "b1_ornek3_alasim": """
        enb: 2500x1 + 1500x2
        X: 3x1 + 2x2 <= 15
        Y: 2x1 + 2x2 <= 12
        Z: 2x1 <= 5
        istem: x1 <= 2""",
    "b1_ornek4_oyuncak_ilk_hali": """
        enb: 40x1 + 60x2
        M1: 2x1 + x2 <= 6
        M2: x1 + 2x2 <= 16/3
        M3: 2x1 + x2 <= 10/3""",
    "b1_ornek4_oyuncak_metne_gore": """
        enb: 40x1 + 60x2
        M1: 2x1 + x2 <= 6
        M2: x1 + 2x2 <= 16/3
        M3: x1 + x2 <= 10/3""",
    "b1_ornek5_yatirim": """
        enb: 0.15x1 + 0.40x2 + 0.30x3 + 0.15x4 + 0.60x5 + 0.25x6 + 0.28x7 - 0.10x8
        a: x1 + x4 >= 20
        b: x1 + x3 + x4 <= 50
        c: x5 + x6 + x7 >= 30
        d: x4 >= 0.1x2 + 0.1x5 + 0.1x6 + 0.1x7
        e: x2 >= 40
        sermaye: x1 + x2 + x3 + x4 + x5 + x6 + x7 + x8 = 100""",
    # ek yöntem: kaynakta yalnız şekil var; x_i = i. günün başında işe başlayanlar (5 gün çalışır)
    "b1_ornek6_vardiya": """
        enk: x1 + x2 + x3 + x4 + x5 + x6 + x7
        Pzt: x1 + x4 + x5 + x6 + x7 >= 27
        Sal: x1 + x2 + x5 + x6 + x7 >= 23
        Çrş: x1 + x2 + x3 + x6 + x7 >= 18
        Prş: x1 + x2 + x3 + x4 + x7 >= 19
        Cum: x1 + x2 + x3 + x4 + x5 >= 11
        Cmt: x2 + x3 + x4 + x5 + x6 >= 14
        Paz: x3 + x4 + x5 + x6 + x7 >= 10""",
    "b1_problem1_boya": """
        enb: 3x1 + 2x2
        A: x1 + 2x2 <= 6
        B: 2x1 + x2 <= 8
        talep_farki: -x1 + x2 <= 1
        ic_talep: x2 <= 2""",
    "b1_problem2_diyet": """
        enk: 2.25x1 + 26x2 + 0.21x3
        A: x1 + x2 + 10x3 >= 15
        C: 10x2 + 10x3 >= 30
        D: 100x1 + 100x2 + 10x3 >= 10
        kolesterol: 70x1 + 50x2 + 120x3 <= 80""",
    "b1_problem3_mama": """
        enk: 40x1 + 60x2 + 75x3
        karbonhidrat: 6x1 + 3x2 + 2x3 >= 20
        protein: 2x1 + 8x2 + 9x3 >= 25
        yag: 5x1 + 9x2 + x3 >= 10""",
    # ---- Bölüm 3: grafik yöntem
    "b3_ornek5": """
        enb: 6x1 + 8x2
        K1: 7x1 + 3x2 <= 21
        K2: 6x1 + 7x2 <= 42
        K3: x1 <= 3
        K4: x2 <= 4""",
    "b3_ornek6": """
        enk: 6x1 + 10x2
        K1: 4x1 + x2 >= 8
        K2: 2x1 + 3x2 >= 12
        K3: x1 + 4x2 >= 8""",
    "b3_ornek7_bos": """
        enk: 3x1 + 5x2
        K1: x1 + 2x2 <= 2
        K2: x1 + 2x2 >= 4""",
    "b3_ornek8_sinirsiz": """
        enb: 3x1 + 2x2
        K1: -x1 + x2 <= 4
        K2: x1 - x2 <= -2""",
    "b3_ornek9_nokta": """
        enk: 7x1 + 9x2
        K1: x1 + x2 <= 6
        K2: 3x1 + 5x2 = 24
        K3: x2 >= 3""",
    "b3_ornek10_metin": """
        enb: 7x1 + 7x2
        K1: 2x1 + 3x2 >= 12
        K2: 3x1 + 2x2 >= 12
        K3: x1 + x2 <= 6""",
    "b3_ornek10_sekil": """
        enb: 7x1 + 7x2
        K1: 2x1 + 3x2 >= 6
        K2: 3x1 + 2x2 >= 6
        K3: x1 + x2 <= 3""",
    "b3_problem1a": "enb: 2x1 + 3x2; x1 + x2 >= 6; x1 + x2 <= 9; x1 >= 7",
    "b3_problem1b": "enb: 5x1 + 6x2; 2x1 + x2 <= 4; x1 + x2 <= 2; x1 - x2 <= -1",
    "b3_problem1c": "enk: 2x1 + 4x2; 2x1 + 5x2 <= 10; x2 <= 3; x1 + x2 <= 2",
    "b3_problem1d": "enk: x1 + 5x2; 3x1 + 2x2 <= 6; 4x1 + 5x2 >= 20",
    # ---- Bölüm 4: simpleks
    "b42_ornek1": """
        enk: -6x1 + 7x2 + 7x3 - x4
        K1: x1 + 2x2 - 4x3 >= 30
        K2: 2x1 + 9x2 + 6x3 + x4 <= 60
        K3: 6x1 + x3 + x4 = 15
        x3 serbest""",
    "b42_ornek2_metal": """
        enb: 2x1 + 3x2
        bakır: 6x1 + 4x2 <= 20
        alüminyum: 3x1 + x2 <= 30
        çinko: x1 + x2 <= 40""",
    "b42_enkucukleme": """
        enk: 5x1 + 3x2 + x3
        K1: 2x1 + 3x2 + x3 >= 20
        K2: x1 + x2 + x3 >= 15""",
    "b43_ornek1_esit_giren": """
        enb: 5x1 + 5x2 + 2x3
        K1: 2x1 + 3x2 + 4x3 <= 24
        K2: x1 + 2x2 + x3 <= 8
        K3: 3x1 + 5x2 <= 20""",
    "b43_ornek2_bozulma": """
        enb: 16x1 + 12x2 + 10x3
        K1: 3x1 + 4x2 + 5x3 <= 24
        K2: 2x1 + 5x3 <= 16
        K3: x1 + 4x2 + 2x3 <= 8""",
    "b43_ornek2_bozulma_amac8": """
        enb: 16x1 + 8x2 + 10x3
        K1: 3x1 + 4x2 + 5x3 <= 24
        K2: 2x1 + 5x3 <= 16
        K3: x1 + 4x2 + 2x3 <= 8""",
    # ---- Bölüm 5: dualite ve duyarlılık
    "b5_ornek1": """
        enb: 2x1 + 5x2 + 7x3
        K1: 2x1 + 4x2 + 3x3 <= 10
        K2: x1 + 3x2 + x3 <= 20
        K3: x1 + 2x2 + x3 <= 40""",
    "b5_ornek3_standart": """
        enb: 2x1 + 5x2 + 4x3 + 3x4
        K1: 2x1 + 3x2 + 2x3 + 5x4 = 30
        K2: 3x1 + 5x2 + 4x3 + 6x4 = 40
        K3: 5x1 + 3x2 + 2x3 + 3x4 = 50""",
    "b5_ornek4_serbest": """
        enb: 2x1 + 6x2 + 6x3 + 3x4
        K1: x1 + x2 + x4 <= 8
        K2: x1 + 3x2 + 2x3 + x4 <= 6
        x1, x2, x3, x4 serbest""",
    "b5_ornek5_anne": """
        enk: 35x1 + 30x2 + 60x3 + 50x4 + 27x5 + 22x6
        karbonhidrat: x1 + 2x3 + 2x4 + x5 + 2x6 >= 9
        A_vitamini: x2 + 3x3 + x4 + 3x5 + 2x6 >= 19
        protein: x1 + 2x2 + 2x3 + 3x4 + x5 + x6 >= 21""",
    # ek yöntem: kaynakta yalnız en iyi tablo var; özgün model B = (B⁻¹)⁻¹ ile tablodan geri çatıldı
    "b5_duyarlilik_geri_catilan": """
        enb: 7x1 + 4x2 + 6x3
        K1: -1/4x1 - 1/4x2 - 3/4x3 <= 10
        K2: 1/4x1 + 1/4x2 + 3/4x3 <= 15
        K3: x1 <= 20""",
    # ---- Bölüm 6: matrislerle simpleks
    "b6_ornek1": """
        enb: 10x1 + 22x2 + 18x3
        K1: x1 + 4x2 + 3x3 <= 24
        K2: 2x1 + 2x2 + 4x3 <= 46
        K3: 3x1 + 5x2 + 6x3 <= 60
        K4: 4x1 + 8x2 + 3x3 <= 120""",
    # ---- Bölüm 7: dual simpleks, iki aşamalı
    "b7_ornek1": """
        enk: 3x1 + 2x2 + x3
        K1: 2x1 + 3x2 + x3 >= 21
        K2: x1 + x2 + x3 >= 12""",
    "b7_ornek2": """
        enk: 2x1 + 2x2
        K1: -x1 + x2 <= 4
        K2: x1 + 2x2 >= 5
        K3: 3x1 + 4x2 <= 6""",
    "b7_ornek3": """
        enk: 2x1 + 3x2 + x3
        K1: x1 + 4x2 + 2x3 >= 8
        K2: 3x1 + 2x2 + x3 >= 6
        K3: x1 + x2 >= 3""",
    "b7_ornek4": """
        enb: 5x1 + x2
        K1: x1 - x2 >= 3
        K2: -x1 + 4x2 >= 1
        K3: x1 + 2x2 <= 8""",
    # ---- ek örnek 2022-23 (fotoğraf)
    "ek_soru1": """
        enb: 2x1 + 4x2 + x3 + x4
        A: x1 + 3x2 + x4 <= 4
        B: 2x1 + x2 <= 3
        C: x2 + 4x3 + x4 <= 3""",
    # ---- Excel Çözücü dosyaları
    "excel_enk": """
        enk: 10x1 + 3x2 + 8x3 + 6x4
        C1: 3x1 - 3x2 + 4x3 + 2x4 >= 2
        C2: x1 + x2 + x3 + 3x4 >= 5
        C3: 2x1 + x2 + 3x3 + 3x4 >= 25""",
    "excel_enb": """
        enb: 10x1 + 22x2 + 18x3
        K1: x1 + 4x2 + 3x3 <= 24
        K2: 2x1 + 2x2 + 4x3 <= 46
        K3: 3x1 + 5x2 + 6x3 <= 60
        K4: 4x1 + 8x2 + 3x3 <= 200""",
}

OYUNLAR: dict[str, list[list[int]]] = {
    "b8_ornek1": [[-4, 12, 6], [6, -8, 14], [-2, 4, 8]],
    "ek_soru2": [[3, 2, -1], [5, -3, 4]],
}


def ornek_model(ad: str) -> DPModeli:
    """Klasik modelini adıyla kurar; adlar `ORNEK_MODELLER` anahtarlarıdır."""
    if ad not in ORNEK_MODELLER:
        raise KeyError(f"klasik modeli yok: {ad!r}; seçenekler: {', '.join(sorted(ORNEK_MODELLER))}")
    return DPModeli.metinden(ORNEK_MODELLER[ad], ad=ad)
