"""Örnekler: Bölüm 5 (dualite, duyarlılık), 6 (matrislerle simpleks), 7 (dual simpleks, iki aşamalı),
8 (oyun teorisi), ek örnek ve Excel Çözücü dosyaları."""

from fractions import Fraction

import pytest

from dogrusalprog import (MSayi, coz, dual_kur, dualite_denetle, duyarlilik, grafik_oyun, indirgenmis_maliyetler, oran_testi,
                          oyun_coz, oyun_modeli, sag_taraf_degistir, simpleks, tablodan_oku, temel_cozum)
from dogrusalprog.ornekler import OYUNLAR, ornek_model

from conftest import F

pytestmark = pytest.mark.ornek
M = MSayi(0, 1)


def satir(tablo, ad):
    return tablo.govde[tablo.temel.index(ad)] + [tablo.cv[tablo.temel.index(ad)]]


# ============================================================ Bölüm 5
class TestDualKurma:
    def test_ornek1_kanonik(self):
        d = dual_kur(ornek_model("b5_ornek1"))
        assert d.amac == "enk" and d.c == [10, 20, 40]
        assert [(k.katsayilar, k.isaret, k.sag) for k in d.kisitlar] == [([2, 1, 1], ">=", 2), ([4, 3, 2], ">=", 5), ([3, 1, 1], ">=", 7)]
        assert d.isaretler == [">=0"] * 3

    def test_ornek3_standart_serbest_dual(self):
        d = dual_kur(ornek_model("b5_ornek3_standart"))
        assert d.c == [30, 40, 50] and d.isaretler == ["serbest"] * 3
        assert [(k.katsayilar, k.isaret, k.sag) for k in d.kisitlar] == [
            ([2, 3, 5], ">=", 2), ([3, 5, 3], ">=", 5), ([2, 4, 2], ">=", 4), ([5, 6, 3], ">=", 3)]

    def test_ornek4_serbest_primal_esitlikli_dual(self):
        d = dual_kur(ornek_model("b5_ornek4_serbest"))
        assert d.c == [8, 6] and d.isaretler == [">=0", ">=0"]
        assert [(k.katsayilar, k.isaret, k.sag) for k in d.kisitlar] == [([1, 1], "=", 2), ([1, 3], "=", 6), ([0, 2], "=", 6), ([1, 1], "=", 3)]

    def test_ornek3_ornek4_cozum_durumlari(self):
        """Kaynakta yalnız dual yazılıyor. Çözünce (ek yöntem): Örnek 3 primali uygun değil ↔ dual sınırsız;
        Örnek 4 primali sınırsız ↔ dual uygun değil (y1 + y2 hem 2 hem 3 olamaz). Dualite kuramı madde 4-5."""
        s3 = dualite_denetle(ornek_model("b5_ornek3_standart"))
        assert (s3.ek["primal_durum"], s3.ek["dual_durum"]) == ("uygun_degil", "sinirsiz")
        s4 = dualite_denetle(ornek_model("b5_ornek4_serbest"))
        assert (s4.ek["primal_durum"], s4.ek["dual_durum"]) == ("sinirsiz", "uygun_degil")


class TestOrnek5Anne:
    def test_primal_en_iyi_tablo(self):
        s = simpleks(ornek_model("b5_ornek5_anne"))
        assert s.z == F(1064, 3) and {k: v for k, v in s.x.items() if v} == {"x2": F(23, 3), "x6": F(17, 3)}
        t = s.son_tablo
        assert [t.zc_degeri(f"x{j}") for j in range(1, 10)] == [F(-67, 3), 0, F(-62, 3), F(-22, 3), F(-1, 3), 0, 0, F(-14, 3), F(-38, 3)]
        assert [t.zc_degeri(a) for a in ("A1", "A2", "A3")] == [-M, F(14, 3) - M, F(38, 3) - M]
        assert t.cv_degeri("x7") == F(7, 3)

    def test_dual_en_iyi_tablo(self):
        d = dual_kur(ornek_model("b5_ornek5_anne"))
        s = simpleks(d)
        assert s.z == F(1064, 3) and s.x == {"y1": 0, "y2": F(14, 3), "y3": F(38, 3)}
        # dual aylakları (kaynakta y4..y9): 67/3, 0, 62/3, 22/3, 1/3, 0
        assert [s.aylak[f"x{j}"] for j in range(1, 7)] == [F(67, 3), 0, F(62, 3), F(22, 3), F(1, 3), 0]
        # dualin aylak değişkenlerinin Zj - Cj'si primal çözümü verir: x2 = 23/3, x6 = 17/3
        assert s.golge_fiyat["x2"] == F(23, 3) and s.golge_fiyat["x6"] == F(17, 3)

    def test_kural1_kural2_golge_fiyat(self):
        """Primalin gölge fiyatları (M = 0 alınmış yapay Zj - Cj) = dual çözüm: (0, 14/3, 38/3)."""
        s = simpleks(ornek_model("b5_ornek5_anne"))
        assert list(s.golge_fiyat.values()) == [0, F(14, 3), F(38, 3)]
        assert dualite_denetle(ornek_model("b5_ornek5_anne")).varsayimlar_saglandi

    def test_dual_modelde_eksik_kisit_duzeltilen(self):
        """b. şıkkında dual model yazılırken et kısıtı y1 + y3 ≤ 35 atlanmış (standart biçimde var).
        Bu örnekte bağlayıcı olmadığı için en iyi değer etkilenmiyor (y1 + y3 = 38/3)."""
        d = dual_kur(ornek_model("b5_ornek5_anne"))
        assert (d.kisitlar[0].katsayilar, d.kisitlar[0].isaret, d.kisitlar[0].sag) == ([1, 0, 1], "<=", 35)
        eksik = d.kopya(kisitlar=d.kisitlar[1:])
        assert simpleks(eksik).z == F(1064, 3)


class TestDuyarlilikBolum5:
    def test_B_ters_b(self):
        """Tablo 5: B⁻¹ = [[1, 1, 0], [0, 4, -1], [0, 0, 1]], b = (10, 15, 20) → (25, 40, 20); b' = (12, 15, 25) → (27, 35, 25)."""
        Binv = [[1, 1, 0], [0, 4, -1], [0, 0, 1]]
        carp = lambda b: [sum(F(a) * bi for a, bi in zip(r, b)) for r in Binv]
        assert carp([10, 15, 20]) == [25, 40, 20] and carp([12, 15, 25]) == [27, 35, 25]

    def test_geri_catilan_model_tabloyu_uretir(self):
        """Kaynakta özgün model yok; B = (B⁻¹)⁻¹ ile geri çatılan model (ek yöntem) Tablo 5'i aynen verir."""
        s = simpleks(ornek_model("b5_duyarlilik_geri_catilan"), "iki_asamali")
        t = s.son_tablo
        assert t.temel == ["x4", "x2", "x1"] and t.cv == [25, 40, 20]
        assert [satir(t, a)[:6] for a in t.temel] == [[0, 0, 0, 1, 1, 0], [0, 1, 3, 0, 4, -1], [1, 0, 0, 0, 0, 1]]
        assert t.zj == [7, 4, 12, 0, 16, 3] and t.zc == [0, 0, 6, 0, 16, 3] and s.z == 300

    def test_sag_taraf_degisimi_300_den_315(self):
        s = sag_taraf_degistir(ornek_model("b5_duyarlilik_geri_catilan"), [12, 15, 25])
        assert s.z == 315 and s.x["x1"] == 25 and s.x["x2"] == 35
        assert s.notlar[0].startswith("B⁻¹b ≥ 0")

    def test_uygunluk_denetimi_gerekli_duzeltilen(self):
        """Not yeni değerleri denetlemeden yazıyor; B⁻¹b ≥ 0 şartı gerekir. b3 = 70 olsaydı x2 = 60 - 70 < 0:
        temel değişir, sonuç gölge fiyatla (16·15 + 3·70 = 450) hesaplanamaz; dual simpleks 400 bulur."""
        r = duyarlilik(ornek_model("b5_duyarlilik_geri_catilan"))
        assert r.kisit("K3").aralik == (0, 60)
        s = sag_taraf_degistir(ornek_model("b5_duyarlilik_geri_catilan"), [10, 15, 70])
        assert s.z == 420 and s.z != 16 * 15 + 3 * 70
        assert float(s.z) == pytest.approx(coz(ornek_model("b5_duyarlilik_geri_catilan").kopya(
            kisitlar=[*ornek_model("b5_duyarlilik_geri_catilan").kisitlar[:2], ornek_model("b5_duyarlilik_geri_catilan").kisitlar[2].__class__([1, 0, 0], "<=", 70, "K3")])).z)


# ============================================================ Bölüm 6
class TestMatrisSimpleks:
    A = [[1, 4, 3, 1, 0, 0, 0], [2, 2, 4, 0, 1, 0, 0], [3, 5, 6, 0, 0, 1, 0], [4, 8, 3, 0, 0, 0, 1]]
    b = [24, 46, 60, 120]
    c = [10, 22, 18, 0, 0, 0, 0]
    temel = [1, 4, 5, 6]  # x2, x5, x6, x7

    def test_ornek1_indirgenmis_maliyetler(self):
        z = indirgenmis_maliyetler(self.A, self.c, self.temel)
        assert (z[0], z[2], z[3]) == (F(-9, 2), F(-3, 2), F(11, 2))
        Binv = temel_cozum(self.A, self.b, self.temel)["B_ters"]
        assert Binv == [[F(1, 4), 0, 0, 0], [F(-1, 2), 1, 0, 0], [F(-5, 4), 0, 1, 0], [-2, 0, 0, 1]]

    def test_ornek2_oran_testi(self):
        o = oran_testi(self.A, self.b, self.temel, 0)
        assert temel_cozum(self.A, self.b, self.temel)["xB"] == [6, 34, 30, 72]
        assert o["alfa"] == [F(1, 4), F(3, 2), F(7, 4), 2]
        assert o["oranlar"] == [24, F(68, 3), F(120, 7), 36] and o["theta"] == F(120, 7) and o["cikan"] == 5  # x6

    def test_temel_listeleri_yer_degismis_duzeltilen(self):
        """Not "temel olmayan x2, x5, x6, x7; temelde x1, x3, x4" yazıyor; hemen ardından xB = [x2 x5 x6 x7]
        kullanıyor. Doğrusu: temelde x2, x5, x6, x7. Kaynağın cümlesindeki temel {x1, x3, x4} 4 kısıt için 3
        sütundur, temel olamaz."""
        assert len([0, 2, 3]) != len(self.b)
        assert temel_cozum(self.A, self.b, self.temel)["uygun"]

    def test_excel_enb_dorduncu_kisit_200(self):
        """Excel 'enb' sayfasında 4. kısıt 200, kaynakta 120: bağlayıcı olmadığı için en iyi çözüm aynı (209.14)."""
        s120, s200 = simpleks(ornek_model("b6_ornek1")), simpleks(ornek_model("excel_enb"))
        assert s120.z == s200.z == F(1464, 7) and s120.x == s200.x == {"x1": F(120, 7), "x2": F(12, 7), "x3": 0}
        assert float(s120.z) == pytest.approx(209.14285714285714)


# ============================================================ Bölüm 7
class TestDualSimpleks:
    def test_ornek61_tablolar(self):
        s = simpleks(ornek_model("b7_ornek1"), "dual")
        t1, t3, t4 = s.tablolar
        assert t1.cv == [-21, -12] and t1.zc == [-3, -2, -1, 0, 0] and (t1.cikan, t1.giren) == ("x4", "x2")
        assert satir(t3, "x2") == [F(2, 3), 1, F(1, 3), F(-1, 3), 0, 7]
        assert satir(t3, "x5") == [F(-1, 3), 0, F(-2, 3), F(-1, 3), 1, -5]
        assert t3.zc == [F(-5, 3), 0, F(-1, 3), F(-2, 3), 0] and t3.z == 14 and (t3.cikan, t3.giren) == ("x5", "x3")
        assert satir(t4, "x2") == [F(1, 2), 1, 0, F(-1, 2), F(1, 2), F(9, 2)]
        assert satir(t4, "x3") == [F(1, 2), 0, 1, F(1, 2), F(-3, 2), F(15, 2)]
        assert t4.zc == [F(-3, 2), 0, 0, F(-1, 2), F(-1, 2)] and s.z == F(33, 2)

    def test_ornek61_dual_cozum(self):
        """Dual: y1 = 1/2, y2 = 1/2, dual aylağı y3 = 3/2."""
        s = simpleks(ornek_model("b7_ornek1"), "dual")
        assert s.golge_fiyat == {"K1": F(1, 2), "K2": F(1, 2)}
        d = simpleks(dual_kur(ornek_model("b7_ornek1")))
        assert d.x == {"y1": F(1, 2), "y2": F(1, 2)} and d.aylak["x1"] == F(3, 2)

    def test_ornek61_buyuk_M_ile_ayni(self):
        """Büyük M (Örnek 4.6) ve dual simpleks aynı sonuç; M = 10000 ile Zj - Cj = 29997, 39998, 19999."""
        bm = simpleks(ornek_model("b7_ornek1"), "buyuk_m")
        assert bm.z == F(33, 2)
        zc = bm.tablolar[0].zc[:3]
        assert [z.a + 10000 * z.b for z in zc] == [29997, 39998, 19999]

    def test_ornek62_cozumsuz(self):
        s = simpleks(ornek_model("b7_ornek2"), "dual")
        assert s.durum == "uygun_degil"
        son = s.son_tablo
        assert satir(son, "x5") == [1, 0, 0, 2, 1, -4] and son.cikan == "x5"
        assert satir(son, "x2") == [F(1, 2), 1, 0, F(-1, 2), 0, F(5, 2)]

    def test_ornek63_iki_asamali_tablolar(self):
        s = simpleks(ornek_model("b7_ornek3"), "iki_asamali")
        t7, t8, t9, t10, t11 = s.tablolar
        assert t7.zj == [5, 7, 3, -1, -1, -1, 1, 1, 1] and t7.z == 17
        assert satir(t8, "A3") == [F(3, 4), 0, F(-1, 2), F(1, 4), 0, -1, F(-1, 4), 0, 1, 1]
        assert t8.zc[6] == F(-7, 4) and t8.z == 3
        assert satir(t9, "x2") == [0, 1, F(1, 2), F(-3, 10), F(1, 10), 0, F(3, 10), F(-1, 10), 0, F(9, 5)]
        assert t9.zc[6:8] == [F(-11, 10), F(-13, 10)] and t9.z == F(2, 5)
        assert satir(t10, "x5") == [0, 0, F(-5, 3), F(1, 3), 1, F(-10, 3), F(-1, 3), -1, F(10, 3), F(4, 3)]
        assert t10.z == 0
        assert t11.zj == [2, 3, F(2, 3), F(-1, 3), 0, F(-5, 3)] and t11.zc == [0, 0, F(-1, 3), F(-1, 3), 0, F(-5, 3)]
        assert s.z == F(23, 3) and s.x == {"x1": F(4, 3), "x2": F(5, 3), "x3": 0}

    def test_ornek64_yarim_kalan(self):
        """Kaynakta yalnız birinci aşama düzenlemesi var; çözüm (ek yöntem): x1 = 5, x2 = 3/2, Z = 53/2."""
        s = simpleks(ornek_model("b7_ornek4"), "iki_asamali")
        assert s.z == F(53, 2) and s.x == {"x1": 5, "x2": F(3, 2)}


# ============================================================ Bölüm 8 ve ek örnek
class TestOyun:
    def test_b8_ornek1_maksmin_minmaks(self):
        s = oyun_coz(OYUNLAR["b8_ornek1"])
        assert (s.ek["maksmin"], s.ek["minmaks"]) == (-2, 6)  # kaynağın "-2 ≠ 6" satırı
        assert s.deger == F(4, 3)
        assert s.ek["p"] == [F(7, 15), F(8, 15), 0] and s.ek["q"] == [F(2, 3), F(1, 3), 0]

    def test_b8_ornek1_ornek_model_highs(self):
        """Klasik DP modeli (g serbest) HiGHS ile aynı değeri verir (çözüm kaynakta okuyucuya bırakılmış)."""
        assert coz(oyun_modeli(OYUNLAR["b8_ornek1"], "satir")).z == pytest.approx(4 / 3)
        assert coz(oyun_modeli(OYUNLAR["b8_ornek1"], "sutun")).z == pytest.approx(4 / 3)
        assert oyun_coz(OYUNLAR["b8_ornek1"], kesin=False).deger == pytest.approx(4 / 3)

    def test_b8_model_indisleri_duzeltilen(self):
        """Kaynağın DP modelinde E1 = a11p1 + a12p2 + ... + a1npn (satır boyunca) yazılmış; tanım E_j = Σ_i a_ij p_i.
        Yazıldığı gibi kurulursa devrik matrisin oyunu çözülür ve değer değişir (sütun oyuncusunun bakışı)."""
        A = OYUNLAR["b8_ornek1"]
        devrik = [list(r) for r in zip(*A)]
        assert oyun_coz(devrik).deger != oyun_coz(A).deger

    def test_ek_soru2(self):
        A = OYUNLAR["ek_soru2"]
        g = grafik_oyun(A)
        assert g.deger == F(1, 2) and g.ek["p"] == [F(7, 10), F(3, 10)] and g.ek["etkin_sutunlar"] == ["C2", "C3"]
        s = oyun_coz(A)
        assert s.deger == F(1, 2) and s.ek["q"] == [0, F(1, 2), F(1, 2)]
        assert coz(oyun_modeli(A)).z == pytest.approx(0.5)


class TestSinavSoru1:
    TABLO = dict(
        amac="enb", temel=["x2", "x1", "x3"], cb=[4, 2, 1], sutunlar=["x1", "x2", "x3", "x4", "x5", "x6", "x7"],
        govde=[[0, 1, 0, F(2, 5), F(2, 5), F(-1, 5), 0], [1, 0, 0, F(-1, 5), F(-1, 5), F(3, 5), 0], [0, 0, 1, F(3, 20), F(-1, 10), F(1, 20), F(1, 4)]],
        cv=[1, 1, F(1, 2)], c=[2, 4, 1, 1, 0, 0, 0], aylak_sutunlari=["x5", "x6", "x7"],
    )

    def test_a_ve_b(self):
        s = tablodan_oku(**self.TABLO)
        assert s.deger == F(13, 2) and s.ek["x"] == {"x2": 1, "x1": 1, "x3": F(1, 2)}
        assert s.ek["zc"] == {"x1": 0, "x2": 0, "x3": 0, "x4": F(7, 20), "x5": F(11, 10), "x6": F(9, 20), "x7": F(1, 4)}
        assert s.varsayimlar[2].saglandi  # alternatif yok

    def test_c_kaynagi_10(self):
        """C: 3 → 10 (Δ = 7): x3 = 1/2 + 7/4 = 9/4 ≥ 0, temel değişmez, Z artar: 13/2 + 7·(1/4) = 33/4."""
        s = tablodan_oku(**self.TABLO, kaynak_degisimi={"x7": 7})
        assert s.ek["yeni_z"] == F(33, 4) and s.ek["yeni_cv"]["x3"] == F(9, 4)
        m = ornek_model("ek_soru1")
        m.kisitlar[2].sag = Fraction(10)
        assert simpleks(m).z == F(33, 4)

    def test_tablo_modelle_tutarli(self):
        s = simpleks(ornek_model("ek_soru1"))
        assert s.z == F(13, 2) and s.golge_fiyat == {"A": F(11, 10), "B": F(9, 20), "C": F(1, 4)}
        assert not s.alternatif


class TestExcel:
    def test_excel_enk_sayfasi_en_iyi_degil_duzeltilen(self):
        """'enk' sayfasında x1 = 12.5, Z = 125 kayıtlı (Answer Report yok, Çözücü bu sayfada çalıştırılmamış
        görünüyor). Aynı model en iyi: x4 = 25/3, Z = 50."""
        m = ornek_model("excel_enk")
        assert m.uygun_mu([12.5, 0, 0, 0]) and m.amac_degeri([F(25, 2), 0, 0, 0]) == 125
        s = simpleks(m)
        assert s.z == 50 and s.x == {"x1": 0, "x2": 0, "x3": 0, "x4": F(25, 3)}

    def test_oyun_sablonu_matrisi(self):
        """'Oyun problemi örnek.xlsx' Bölüm 8 matrisini taşıyor; formüller #DEĞER! veriyor (şablon yarım).
        g = g1 - g2 serbest değişken hilesi: modelimiz g'yi doğrudan serbest tanımlar, aynı sonuç."""
        assert OYUNLAR["b8_ornek1"] == [[-4, 12, 6], [6, -8, 14], [-2, 4, 8]]
        from dogrusalprog import DPModeli, Kisit

        A = OYUNLAR["b8_ornek1"]
        kis = [Kisit([A[0][j], A[1][j], A[2][j], -1, 1], ">=", 0) for j in range(3)] + [Kisit([1, 1, 1, 0, 0], "=", 1)]
        m = DPModeli("enb", [0, 0, 0, 1, -1], kis, degiskenler=["p1", "p2", "p3", "g1", "g2"])
        assert simpleks(m).z == F(4, 3)
