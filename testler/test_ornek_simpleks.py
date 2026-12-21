"""Örnekler: Bölüm 4.2 simpleks yöntem ve 4.3 özel durumlar (tablo tablo)."""

from fractions import Fraction
from itertools import combinations
from math import comb

import pytest

from dogrusalprog import DPModeli, MSayi, SimpleksTablosu, kanonik_bicim, simpleks, standart_bicim, standart_bicim_kur, tablodan_oku, temel_cozum
from dogrusalprog.ornekler import ornek_model

from conftest import F

pytestmark = pytest.mark.ornek
M = MSayi(0, 1)


def satir(tablo, ad):
    return tablo.govde[tablo.temel.index(ad)] + [tablo.cv[tablo.temel.index(ad)]]


class TestBicimler:
    def test_kanonik_bicim_ornek1(self):
        k = kanonik_bicim(ornek_model("b42_ornek1"))
        assert k.amac == "enb" and k.degiskenler == ["x1", "x2", "x3+", "x3-", "x4"]
        assert k.c == [6, -7, -7, 7, 1]
        assert [(kk.katsayilar, kk.sag) for kk in k.kisitlar] == [
            ([-1, -2, 4, -4, 0], -30),
            ([2, 9, 6, -6, 1], 60),
            ([6, 0, 1, -1, 1], 15),
            ([-6, 0, -1, 1, -1], -15),
        ]

    def test_kanonik_mutlak_kisit(self):
        """|3x1 + 4x2| ≤ 80 → 3x1 + 4x2 ≤ 80 ve -3x1 - 4x2 ≤ 80."""
        from dogrusalprog import mutlak_kisit

        a, b = mutlak_kisit([3, 4], 80)
        assert (a.katsayilar, a.sag, b.katsayilar, b.sag) == ([3, 4], 80, [-3, -4], 80)

    def test_standart_bicim_ornek1(self):
        s = standart_bicim(ornek_model("b42_ornek1"))
        assert s.degiskenler == ["x1", "x2", "x3+", "x3-", "x4", "x5", "x6"]
        assert [kk.katsayilar for kk in s.kisitlar] == [
            [1, 2, -4, 4, 0, -1, 0],
            [2, 9, 6, -6, 1, 0, 1],
            [6, 0, 1, -1, 1, 0, 0],
        ]

    def test_temel_cozum_sayisi(self):
        """m kısıt, n değişkenli standart biçimde en fazla C(n, m) temel çözüm (metal örneği: C(5, 3) = 10).
        Uygun olanlar 3 tane: grafikteki köşeler (0, 0), (10/3, 0), (0, 5); bakır kısıtı diğer ikisini gereksiz kılar."""
        sb = standart_bicim_kur(ornek_model("b42_ornek2_metal"))
        n, m = len(sb.sutunlar), len(sb.b)
        temel, uygun = 0, 0
        for t in combinations(range(n), m):
            try:
                tc = temel_cozum(sb.A, sb.b, t)
            except ZeroDivisionError:
                continue
            temel += 1
            uygun += tc["uygun"]
        assert comb(n, m) == 10 and temel <= 10 and uygun >= 1
        assert (temel, uygun) == (10, 3)


class TestOrnek2Metal:
    def test_tablo3_tablo4(self):
        s = simpleks(ornek_model("b42_ornek2_metal"))
        t3, t4 = s.tablolar
        assert t3.zc == [-2, -3, 0, 0, 0] and (t3.giren, t3.cikan) == ("x2", "x3")
        assert satir(t4, "x2") == [F(3, 2), 1, F(1, 4), 0, 0, 5]
        assert satir(t4, "x4") == [F(3, 2), 0, F(-1, 4), 1, 0, 25]
        assert satir(t4, "x5") == [F(-1, 2), 0, F(-1, 4), 0, 1, 35]
        assert t4.zj == [F(9, 2), 3, F(3, 4), 0, 0] and t4.z == 15
        assert t4.zc == [F(5, 2), 0, F(3, 4), 0, 0]

    def test_bakir_golge_fiyat(self):
        """Bir ton bakırdan vazgeçmek kârı 3/4 TL azaltır; alüminyum ve çinkonun değeri 0."""
        s = simpleks(ornek_model("b42_ornek2_metal"))
        assert s.golge_fiyat == {"bakır": F(3, 4), "alüminyum": 0, "çinko": 0}
        assert s.aylak == {"bakır": 0, "alüminyum": 25, "çinko": 35}


class TestEnkucuklemeBuyukM:
    def test_tablo5_dogru(self):
        t5 = simpleks(ornek_model("b42_enkucukleme")).tablolar[0]
        assert t5.zj == [3 * M, 4 * M, 2 * M, -M, -M, M, M] and t5.z == 35 * M
        assert t5.zc == [3 * M - 5, 4 * M - 3, 2 * M - 1, -M, -M, 0, 0]
        assert (t5.giren, t5.cikan) == ("x2", "A1")

    def test_tablo6_govde_ve_zc_dogru(self):
        t6 = simpleks(ornek_model("b42_enkucukleme")).tablolar[1]
        assert satir(t6, "x2") == [F(2, 3), 1, F(1, 3), F(-1, 3), 0, F(1, 3), 0, F(20, 3)]
        assert satir(t6, "A2") == [F(1, 3), 0, F(2, 3), F(1, 3), -1, F(-1, 3), 1, F(25, 3)]
        assert t6.zc[:5] == [(M - 9) / 3, 0, 2 * M / 3, (M - 3) / 3, -M]  # notla aynı
        assert t6.z == (25 * M + 60) / 3

    def test_tablo6_A1_sutunu_ve_oranlar_duzeltilen(self):
        """A1 sütunu: Zj = (3 - M)/3 (kaynakta (-M + 1)/3), Zj - Cj = (3 - 4M)/3 (kaynakta (-4M + 1)/3).
        Oranlar: 20 ve 25/2 (kaynakta 20/6 ve 25/3M)."""
        t = simpleks(ornek_model("b42_enkucukleme"))
        t6 = t.tablolar[1]
        j = t6.sutunlar.index("A1")
        assert t6.zj[j] == (3 - M) / 3 and t6.zc[j] == (3 - 4 * M) / 3
        assert t6.zj[j] != (1 - M) / 3
        oran = [cv / r[t6.sutunlar.index("x3")] for r, cv in zip(t6.govde, t6.cv)]
        assert oran == [20, F(25, 2)]

    def test_tablo7_cozum_duzeltilen(self):
        """Tablo 7: x2 satırının ÇV'si 20/3 - (1/3)(25/2) = 5/2 (kaynakta 35/3); Z = 20 (kaynakta 95/2)."""
        s = simpleks(ornek_model("b42_enkucukleme"))
        t7 = s.son_tablo
        assert satir(t7, "x2") == [F(1, 2), 1, 0, F(-1, 2), F(1, 2), F(1, 2), F(-1, 2), F(5, 2)]
        assert satir(t7, "x3") == [F(1, 2), 0, 1, F(1, 2), F(-3, 2), F(-1, 2), F(3, 2), F(25, 2)]
        assert t7.zc == [-3, 0, 0, -1, 0, 1 - M, -M]  # kaynakta da aynı (gövde ve Zj - Cj doğru)
        assert s.z == 20 and s.x == {"x1": 0, "x2": F(5, 2), "x3": F(25, 2)}
        # kaynağın çözümü uygun ama en iyi değil
        m = ornek_model("b42_enkucukleme")
        assert m.uygun_mu([0, F(35, 3), F(25, 2)]) and m.amac_degeri([0, F(35, 3), F(25, 2)]) == F(95, 2)

    def test_temel_uygun_cozum_tanimi_duzeltilen(self):
        """Not "tümü pozitif (> 0)" der; temel uygun çözüm ≥ 0 ister, sıfır temel değişken bozulmadır.
        Örnek 2 (bozulma) başlangıçtan sonra sıfır değerli temel değişken taşır ama uygundur."""
        s = simpleks(ornek_model("b43_ornek2_bozulma"))
        assert s.bozulma and s.durum == "en_iyi" and 0 in s.son_tablo.cv


class TestOzelDurumlar:
    def test_ornek1_esit_giren_ve_tablo2(self):
        s = simpleks(ornek_model("b43_ornek1_esit_giren"), giren_esitligi="kucuk_eleman")
        t1, t2, _ = s.tablolar
        assert t1.zc[:3] == [-5, -5, -2] and (t1.giren, t1.cikan) == ("x1", "x6")
        assert satir(t2, "x4") == [0, F(-1, 3), 4, 1, 0, F(-2, 3), F(32, 3)]
        assert satir(t2, "x5") == [0, F(1, 3), 1, 0, 1, F(-1, 3), F(4, 3)]
        assert satir(t2, "x1") == [1, F(5, 3), 0, 0, 0, F(1, 3), F(20, 3)]
        assert t2.zc == [0, F(10, 3), -2, 0, 0, F(5, 3)] and t2.z == F(100, 3)
        assert (t2.giren, t2.cikan) == ("x3", "x5")

    def test_ornek1_tablo3_duzeltilen(self):
        """Tablo 3'te TDV katsayıları 6 (x3) ve 8 (x1) yazılmış; doğrusu C3 = 2, C1 = 5. Gövde doğru, ama
        Zj satırı ve sonuç yanlış: kaynakta Zenb = 184/3, doğrusu 36."""
        s = simpleks(ornek_model("b43_ornek1_esit_giren"))
        t3 = s.son_tablo
        assert t3.temel == ["x4", "x3", "x1"] and t3.cb == [0, 2, 5]
        assert satir(t3, "x4") == [0, F(-5, 3), 0, 1, -4, F(2, 3), F(16, 3)]
        assert t3.zj == [5, 9, 2, 0, 2, 1] and t3.zc == [0, 4, 0, 0, 2, 1]
        assert s.z == 36 and s.x == {"x1": F(20, 3), "x2": 0, "x3": F(4, 3)}
        # kaynağın CB = (0, 6, 8) ile hesapladığı değer
        assert 6 * F(4, 3) + 8 * F(20, 3) == F(184, 3)

    def test_ornek2_amac_tutarsizligi_duzeltilen(self):
        """Modelde 8x2, standart biçimde 12x2 yazılmış; ikisinde de en iyi Z = 128 (x1 = 8)."""
        assert simpleks(ornek_model("b43_ornek2_bozulma")).z == simpleks(ornek_model("b43_ornek2_bozulma_amac8")).z == 128

    def test_ornek2_charnes_secimi_duzeltilen(self):
        """Üç oran eşit (8). Charnes kuralı birim matrisin ilk sütununda (x4) 1/3, 0, 0 → x5 / x6 eşit kalır; ikinci
        sütunda (x5) x5 satırı 1/2, x6 satırı 0 → x6 çıkar. Not "birim matrisin tüm sütunlarında eşitlik" deyip x5'i
        seçmiş. Doğru seçimle tek adımda en iyiye (128) ulaşılır."""
        s = simpleks(ornek_model("b43_ornek2_bozulma"))
        assert (s.tablolar[0].giren, s.tablolar[0].cikan) == ("x1", "x6")
        assert len(s.tablolar) == 2 and s.z == 128
        # başlangıç Zj satırı ve Z sıfır (kaynakta Z = 48)
        assert s.tablolar[0].z == 0

    def test_ornek2_notun_yolu_tablo_hatalari_duzeltilen(self):
        """Kaynağın yolunu elle izleyince (x1 → x5 çıkar, sonra x2 → x6 çıkar) gövde notla aynı çıkar; ama
        Tablo 6'da Z2 - C2 = -12 (kaynakta -6), Tablo 8'de Z5 = 13/2 (kaynakta 13/4), Z6 = 3 (kaynakta 3/2),
        Z3 - C3 = 57/2 (kaynakta 57/10)."""
        m = ornek_model("b43_ornek2_bozulma")
        sb = standart_bicim_kur(m)
        t = SimpleksTablosu(sb, [MSayi(c) for c in sb.c], "enb")
        t.pivot("x5", "x1")
        a6 = t.anlik("Tablo 6")
        assert satir(a6, "x4") == [0, 4, F(-5, 2), 1, F(-3, 2), 0, 0]
        assert satir(a6, "x6") == [0, 4, F(-1, 2), 0, F(-1, 2), 1, 0]
        assert a6.zc_degeri("x2") == -12 and a6.zc_degeri("x3") == 30 and a6.zc_degeri("x5") == 8
        # Charnes ikinci seçimde (oranlar 0/4, 0/4): x4 sütununda 1/4 ve 0 → x6 (notla aynı)
        assert t.cikan_sec(sb.sutunlar.index("x2")) == 2
        t.pivot("x6", "x2")
        a8 = t.anlik("Tablo 8")
        assert satir(a8, "x4") == [0, 0, -2, 1, -1, -1, 0]
        assert satir(a8, "x2") == [0, 1, F(-1, 8), 0, F(-1, 8), F(1, 4), 0]
        assert a8.zj == [16, 12, F(77, 2), 0, F(13, 2), 3] and a8.z == 128
        assert a8.zc_degeri("x3") == F(57, 2)

    def test_ornek3_sinirsiz_tablo_duzeltilen(self):
        """Tablo 9: Z3 - C3 = 7·4 - 2 = 26 (kaynakta 22). Anahtar sütunda (x4) pozitif eleman yok → sınırsız.
        Ölçüt "tüm elemanlar negatif" değil "pozitif eleman yok"tur (0 da olabilir)."""
        zj_x3 = 0 * 3 + 7 * 4
        assert zj_x3 - 2 == 26
        anahtar = [-1, -1]
        assert not any(a > 0 for a in anahtar)
        s = simpleks(DPModeli.metinden("enb: x1 + x2; x1 - x2 <= 1; x1 <= 3"))  # x2 sütununda 0 ve -1
        assert s.durum == "sinirsiz"

    def test_ornek4_alternatif_tablo10_11_duzeltilen(self):
        """Tablo 10'da Z4 - C4 = 12/12 = 1 (kaynakta 1/2); Tablo 11'de de 1 (kaynakta 0). Alternatif çözümler var."""
        sut = ["x1", "x2", "x3", "x4", "x5", "x6"]
        c = [4, 8, 12, 0, 0, 0]
        t10 = tablodan_oku("enb", ["x3", "x5", "x6"], [12, 0, 0], sut,
                           [[F(1, 3), F(2, 3), 1, F(1, 12), 0, 0], [0, -1, 0, F(-1, 4), 1, 0], [F(5, 3), F(4, 3), 0, F(-1, 12), 0, 1]],
                           [3, 3, 17], c, ["x4", "x5", "x6"])
        assert t10.ek["zc"]["x4"] == 1 and t10.ek["zc"]["x1"] == t10.ek["zc"]["x2"] == 0 and t10.deger == 36
        assert t10.varsayimlar[2].saglandi is False  # alternatif var
        t11 = tablodan_oku("enb", ["x1", "x5", "x6"], [4, 0, 0], sut,
                           [[1, 2, 3, F(1, 4), 0, 0], [0, -1, 0, F(-1, 4), 1, 0], [0, -2, -5, F(-1, 2), 0, 1]],
                           [9, 3, 2], c, ["x4", "x5", "x6"])
        assert t11.ek["zc"]["x4"] == 1 and t11.deger == 36

    def test_ornek4_alternatif_cozum_uretimi(self):
        """Gövdeden geri çatılan model (x4 aylağı: 4x1 + 8x2 + 12x3 ≤ 36 ...) yerine genel kontrol: alternatif
        en iyi tablodan diğer köşeye pivot aynı Z'yi verir (Bölüm 3 Örnek 10 şekil verisi)."""
        s = simpleks(ornek_model("b3_ornek10_sekil"))
        assert s.alternatif
        a = s.alternatif_cozum()
        assert a.z == s.z == 21 and a.x != s.x

    def test_ornek5_uygun_degil_yapay_temelde(self):
        """Yapay değişken en iyi tabloda pozitifse (Z = 2M + 3 gibi M'li değer) uygun çözüm yoktur."""
        s = simpleks(ornek_model("b3_ornek7_bos"))
        son = s.son_tablo
        assert s.durum == "uygun_degil"
        assert any(ad.startswith("A") and v > 0 for ad, v in zip(son.temel, son.cv))
        assert son.z.b != 0  # amaçta M kalıyor
