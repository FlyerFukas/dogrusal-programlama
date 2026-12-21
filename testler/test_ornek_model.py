"""Örnekler: Bölüm 1 (model kurma) ve Bölüm 2 (optimizasyona giriş, konvekslik).

Bölüm 1'deki örnekler yalnız model kurar, çözmez; çözümler "ek yöntem" olarak HiGHS ve kesin simpleksle
verilir. Kaynağın model hataları `duzeltilen` adıyla.
"""

from fractions import Fraction

import numpy as np
import pytest

from dogrusalprog import DPModeli, coz, gereksiz_kisitlar, hessian_siniflandir, konvekslik, simpleks, uc_nokta_testi
from dogrusalprog.ornekler import ornek_model

from conftest import F

pytestmark = pytest.mark.ornek


class TestBolum1Modeller:
    def test_ulastirma_dengeli_ve_cozum(self):
        m = ornek_model("b1_ornek1_ulastirma")
        assert sum(k.sag for k in m.kisitlar[:3]) == sum(k.sag for k in m.kisitlar[3:]) == 1000  # arz = istem
        s = simpleks(m)
        assert s.z == 25250  # ek yöntem: kaynakta çözüm yok
        assert coz(m).z == pytest.approx(25250)

    def test_tavuk_yemi_excel_cevap_raporu(self):
        """Excel Answer Report: Z = 20.142857, x = (1.142857, 0, 2.428571), vitamin aylağı 0.714286."""
        s = simpleks(ornek_model("b1_ornek2_tavuk"))
        assert s.z == F(141, 7)
        assert s.x == {"x1": F(8, 7), "x2": 0, "x3": F(17, 7)}
        assert s.aylak["vitamin"] == F(5, 7)
        assert float(s.z) == pytest.approx(20.142857142857142)

    def test_tavuk_excel_sayfasi_rapordan_farkli_duzeltilen(self):
        """DIET sayfasının kaydedilmiş hali karbonhidrat ≥ 21 ile (C3 = 21) çözülmüş: Z = 20.7857.
        Model (K4 = 20) ve Answer Report 20 ile; sayfa ile rapor birbirini tutmuyor."""
        m21 = ornek_model("b1_ornek2_tavuk")
        m21.kisitlar[0].sag = Fraction(21)
        s = simpleks(m21)
        assert s.z == F(291, 14)
        assert float(s.x["x1"]) == pytest.approx(1.2857142857142856)  # sayfadaki B7
        assert float(s.x["x3"]) == pytest.approx(2.357142857142857)  # sayfadaki B9

    def test_alasim(self):
        s = simpleks(ornek_model("b1_ornek3_alasim"))
        assert s.z == 11000 and s.x == {"x1": 2, "x2": 4}

    def test_oyuncak_M3_kisiti_duzeltilen(self):
        """Metin: M3 her iki oyuncakta 1 saat → x1 + x2 ≤ 100/30. Kaynakta 2x1 + x2 yazılmış.
        Belirti: kaynağın modelinde M1 (aynı sol taraf, 180/30) gereksiz kalır."""
        kaynakta, dogru = ornek_model("b1_ornek4_oyuncak_ilk_hali"), ornek_model("b1_ornek4_oyuncak_metne_gore")
        assert gereksiz_kisitlar(kaynakta) == ["M1"]
        assert simpleks(kaynakta).z == F(1480, 9)
        assert simpleks(dogru).z == F(520, 3)
        assert simpleks(dogru).x == {"x1": F(4, 3), "x2": 2}

    def test_yatirim(self):
        s = simpleks(ornek_model("b1_ornek5_yatirim"))
        assert s.z == 43
        assert s.alternatif  # alternatif en iyiler var: kesin simpleks (12, 40, 0, 8, 40, ...) bulur
        assert ornek_model("b1_ornek5_yatirim").uygun_mu([float(v) for v in s.x.values()])
        assert sum(s.x.values()) == 100
        assert coz(ornek_model("b1_ornek5_yatirim")).z == pytest.approx(43)

    def test_vardiya_kusurlu_ve_dogru_model(self):
        """Kaynağın ilk (kusurlu) modeli her çalışanı beş kez sayar: Σ gereksinim = 122.
        Doğru model (ek yöntem, kaynakta yalnız şekil): DP 83/3, tamsayı 28 kişi."""
        ihtiyac = [27, 23, 18, 19, 11, 14, 10]
        kusurlu = DPModeli("enk", [1] * 7, [__import__("dogrusalprog").Kisit([int(i == j) for j in range(7)], ">=", r) for i, r in enumerate(ihtiyac)])
        assert simpleks(kusurlu).z == 122
        m = ornek_model("b1_ornek6_vardiya")
        assert simpleks(m).z == F(83, 3)
        ip = coz(m, tamsayi=True)
        assert ip.z == pytest.approx(28)
        # her gün gereksinim karşılanıyor
        x = [ip.x[f"x{i + 1}"] for i in range(7)]
        for j, r in enumerate(ihtiyac):
            assert sum(x[(j - k) % 7] for k in range(5)) >= r - 1e-9

    def test_problem1_boya(self):
        s = simpleks(ornek_model("b1_problem1_boya"))
        assert s.z == F(38, 3) and s.x == {"x1": F(10, 3), "x2": F(4, 3)}  # ek yöntem (alıştırma)

    def test_problem2_diyet_cozumsuz_duzeltilen(self):
        """Alıştırma verisi çelişkili: C vitamini ≥ 30 için x2 + x3 ≥ 3 gerekir; o zaman kolesterol ≥ 150 > 80."""
        m = ornek_model("b1_problem2_diyet")
        assert simpleks(m).durum == "uygun_degil"
        assert coz(m).durum == "uygun_degil"
        gevsek = ornek_model("b1_problem2_diyet")
        # diğer üç kısıtı sağlayan en düşük kolesterol 730/3 ≈ 243.3 (ek yöntem): sınır en az bu olmalı
        gevsek.kisitlar[3].sag = Fraction(730, 3)
        assert coz(gevsek).durum == "en_iyi"

    def test_problem3_mama(self):
        s = simpleks(ornek_model("b1_problem3_mama"))
        assert s.z == F(5000, 21)


class TestBolum2Konvekslik:
    def test_tek_degisken_ornekleri(self):
        # f = x² - 3: f'' = 2 ≥ 0 konveks; f = 3x - 3: f'' = 0 hem konveks hem konkav
        assert konvekslik("x**2 - 3", ["x"]).ek["sinif"] == "kesin konveks"
        assert konvekslik("3*x - 3", ["x"]).ek["sinif"].startswith("hem konveks")
        # f = x³: f'' = 6x işaret değiştirir
        s = konvekslik("x**3", ["x"])
        assert s.ek["sinif"] == "bölgeye bağlı" and s.ek["basta_gelen"] == ["6*x"]

    def test_asal_minor_6_3_8(self):
        """[[6, -3], [-3, 8]]: birinci asal minörler 6 ve 8, ikinci 39."""
        s = hessian_siniflandir([[6, -3], [-3, 8]])
        assert s.ek["asal_minorler"] == {1: [6, 8], 2: [39]}

    def test_hessian_4x13(self):
        """f = 4x1³ + x2² + 3x1x2: H = [[24x1, 3], [3, 2]], H1 = 24x1, H2 = 48x1 - 9."""
        s = konvekslik("4*x1**3 + x2**2 + 3*x1*x2", ["x1", "x2"])
        assert s.ek["hessian"] == [["24*x1", "3"], ["3", "2"]]
        assert s.ek["basta_gelen"] == ["24*x1", "48*x1 - 9"]

    def test_uc_degiskenli_konveks(self):
        """f = 3x1² + 4x1x2 + 2x2² - x1x3 + x3² - 4x3 + 8: minörler 6, 4, 2; 8, 11, 8; 12 (görüntüden okundu)."""
        s = konvekslik("3*x1**2 + 4*x1*x2 + 2*x2**2 - x1*x3 + x3**2 - 4*x3 + 8", ["x1", "x2", "x3"])
        assert s.ek["hessian"] == [["6", "4", "-1"], ["4", "4", "0"], ["-1", "0", "2"]]
        assert s.ek["asal_minorler"] == {1: [6, 4, 2], 2: [8, 11, 8], 3: [12]}
        assert s.ek["sinif"] == "kesin konveks"

    def test_iki_degiskenli_ornekler(self):
        assert konvekslik("x1**2 + 2*x1*x2 + 3*x2**2", ["x1", "x2"]).ek["basta_gelen"] == [2, 8]
        konkav = konvekslik("-4*x1**2 + 8*x1 - 12*x2**2 + 12*x2 - 4", ["x1", "x2"])
        assert konkav.ek["sinif"] == "kesin konkav" and konkav.ek["basta_gelen"] == [-8, 192]
        ikisi_de_degil = konvekslik("x1**2 + 3*x1*x2 + 2*x2**2 - x2 + x1", ["x1", "x2"])
        assert ikisi_de_degil.ek["sinif"] == "ne konveks ne konkav" and ikisi_de_degil.ek["basta_gelen"] == [2, -1]

    def test_basta_gelen_yetmez(self):
        """Literatür notu: başta gelen minörler ≥ 0 olsa da tüm asal minörlere bakmak gerekir."""
        s = hessian_siniflandir([[0, 0], [0, -1]])
        assert s.ek["basta_gelen"] == [0, 0] and s.ek["sinif"] == "konkav"

    def test_xy_uretim_modeli(self):
        """Örnek(2): Zenb = xy, 4x + y ≤ 8: en iyi x = 1, y = 4, xy = 4 (Şekil 2'deki xy = 4 eğrisi)."""
        x = np.linspace(0, 2, 200001)
        y = 8 - 4 * x
        k = np.argmax(x * y)
        assert x[k] == pytest.approx(1, abs=1e-4) and (x * y)[k] == pytest.approx(4)

    def test_konveks_tanimi_B_noktasi_duzeltilen(self):
        """Şekil 4 açıklamasında B = (cx' + (1-c)x'', f(cx' + (1-c)f(x''))) yazılmış; doğrusu f(cx' + (1-c)x'').
        Konveks f = x² için doğru tanım her c'de sağlanır, dizgi haliyle hesaplanan nokta tanımı bozar."""
        f = lambda t: t * t
        x1, x2 = -1.0, 3.0
        for c in np.linspace(0, 1, 11):
            assert f(c * x1 + (1 - c) * x2) <= c * f(x1) + (1 - c) * f(x2) + 1e-12
        c = 0.5
        assert f(c * x1 + (1 - c) * f(x2)) > c * f(x1) + (1 - c) * f(x2)  # dizgi hali: 16 > 5

    def test_kose_noktasi_lambda_araligi_duzeltilen(self):
        """Köşe noktası tanımı λ ∈ (0, 1) ister; kaynakta [0, 1]. Kapalı aralıkla birim karede hiçbir nokta köşe olmaz."""
        kare = [np.array(p, float) for p in [(0, 0), (1, 0), (0, 1), (1, 1), (0.5, 0.5), (0.5, 0)]]

        def kose_mi(x, lambdalar):
            for x1 in kare:
                for x2 in kare:
                    for lam in lambdalar:
                        if np.allclose((1 - lam) * x1 + lam * x2, x) and not (np.allclose(x, x1) and np.allclose(x, x2)):
                            return False
            return True

        acik = [0.25, 0.5, 0.75]
        assert kose_mi(np.array([0.0, 0.0]), acik) and not kose_mi(np.array([0.5, 0.5]), acik)
        assert not kose_mi(np.array([0.0, 0.0]), [0.0] + acik)  # λ = 0 ile köşe bile köşe sayılmaz

    def test_yuksek_mertebe_turev_teoremi_duzeltilen(self):
        """Kaynakta yalnız f^(n-1)(x*) = 0 şartı var. f = x + x⁴, x* = 0: f'''(0) = 0, f''''(0) = 24 > 0 ama
        f'(0) = 1 ≠ 0: en küçük değil. Doğru teorem tüm düşük mertebe türevlerin sıfır olmasını ister."""
        assert uc_nokta_testi("x + x**4", nokta=0).ek["noktalar"]["0"]["sinif"] == "durağan değil"
        assert uc_nokta_testi("x**4").ek["noktalar"]["0"] == {"sinif": "en küçük", "mertebe": 4}
        assert uc_nokta_testi("x**3").ek["noktalar"]["0"] == {"sinif": "dönüm noktası", "mertebe": 3}
