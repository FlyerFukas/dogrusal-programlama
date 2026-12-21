"""Model kurma ve metin ayrıştırıcı."""

from fractions import Fraction

import pytest

from dogrusalprog import DPModeli, Kisit, kanonik_bicim, mutlak_kisit, standart_bicim
from dogrusalprog.donusum import en_iyilemenin_yonunu_cevir

from conftest import F


class TestMetinden:
    def test_temel(self, metal):
        assert metal.amac == "enb"
        assert metal.degiskenler == ["x1", "x2"]
        assert metal.c == [2, 3]
        assert [k.ad for k in metal.kisitlar] == ["bakır", "alüminyum", "çinko"]
        assert metal.kisitlar[0].katsayilar == [6, 4]

    def test_ondalik_kesin_kesir(self):
        m = DPModeli.metinden("max 0.15x1 - 0.10x2; x1 + x2 <= 100")
        assert m.c == [F(3, 20), F(-1, 10)]

    def test_iki_tarafli_ve_kesirli(self):
        m = DPModeli.metinden("enb: x1 + x2; d: x4 >= 0.1x2 + 1/2 x1 + 3; x1 + x4 <= 9")
        k = m.kisitlar[0]
        assert m.degiskenler == ["x1", "x2", "x4"]
        assert k.katsayilar == [F(-1, 2), F(-1, 10), 1] and k.isaret == ">=" and k.sag == 3

    def test_unicode_isaret_ve_yorum(self):
        m = DPModeli.metinden("Zmin = 2x1 + 3x2  # maliyet\n x1 + x2 ≥ 4\n x1 ≤ 3")
        assert m.amac == "enk"
        assert [k.isaret for k in m.kisitlar] == [">=", "<="]

    def test_serbest_ve_negatif_isaret(self):
        m = DPModeli.metinden("enb: x1 + x2 + x3; x1 + x2 + x3 <= 5; x3 serbest; x2 <= 0; x1, x2 >= 0")
        # son satır x2'yi yeniden >=0 yapar: sıra önemli, son atama geçerli
        assert m.isaretler == [">=0", ">=0", "serbest"]

    def test_hatalar(self):
        with pytest.raises(ValueError, match="amaç"):
            DPModeli.metinden("x1 + x2 <= 4")
        with pytest.raises(ValueError, match="parantez"):
            DPModeli.metinden("enb: x1; x1 >= 0.1(x2 + x3)")
        with pytest.raises(ValueError):
            DPModeli("enb", [1, 2], [Kisit([1], "<=", 3)])
        with pytest.raises(ValueError, match="işaret"):
            Kisit([1], "<>", 3)

    def test_uygunluk_ve_amac(self, metal):
        assert metal.uygun_mu([0, 5])
        assert not metal.uygun_mu([0, 5.1])
        assert metal.amac_degeri([0, 5]) == 15

    def test_yazim(self, metal):
        s = str(metal)
        assert "Zenb = 2x1 + 3x2" in s and "bakır: 6x1 + 4x2 ≤ 20" in s


class TestDonusum:
    def test_yon_cevirme(self, metal):
        m2 = en_iyilemenin_yonunu_cevir(metal)
        assert m2.amac == "enk" and m2.c == [-2, -3]

    def test_mutlak_kisit(self):
        a, b = mutlak_kisit([3, 4], 80, "m")
        assert a.katsayilar == [3, 4] and b.katsayilar == [-3, -4] and a.sag == b.sag == 80

    def test_standart_x_adlari(self, metal):
        s = standart_bicim(metal)
        assert s.degiskenler == ["x1", "x2", "x3", "x4", "x5"]
        assert all(k.isaret == "=" for k in s.kisitlar)

    def test_kanonik_esitlik_iki_kisit(self):
        m = DPModeli.metinden("enk: x1 + x2; K: x1 + x2 = 3")
        k = kanonik_bicim(m)
        assert k.amac == "enb" and k.c == [-1, -1]
        assert [(kk.katsayilar, kk.sag) for kk in k.kisitlar] == [([1, 1], 3), ([-1, -1], -3)]


def test_eksik_ve_gecersiz_katsayi():
    """K4: eksik katsayı, NaN ve sonsuz sessizce doldurulmaz."""
    from dogrusalprog import DPModeli, Kisit

    for c in ([1, float("nan")], [1, float("inf")]):
        with pytest.raises(ValueError):
            DPModeli("enb", c, [Kisit([1, 1], "<=", 3)])
    with pytest.raises(ValueError, match="katsayı var"):
        DPModeli("enb", [1, 1], [Kisit([1], "<=", 3)])
