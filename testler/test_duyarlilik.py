"""Duyarlılık aralıkları: kesin hesap ↔ HiGHS ile yeniden çözüm (sonlu fark)."""

from fractions import Fraction

import numpy as np
import pytest

from dogrusalprog import amac_degistir, coz, duyarlilik, sag_taraf_degistir

from conftest import rastgele_model


def _x(cz, model):
    return np.array([cz.x[a] for a in model.degiskenler])


@pytest.mark.kiyas
@pytest.mark.parametrize("seed", range(15))
def test_sag_taraf_araligi_gecerli(seed):
    """Aralığın içinde gölge fiyat Z değişimini birebir verir; sınırın biraz dışında temel değişir."""
    rng = np.random.default_rng(300 + seed)
    model = rastgele_model(rng, 3, 3, "enb")
    r = duyarlilik(model)
    z0 = float(r.cozum.z)
    for k in r.kisitlar:
        for yon, pay in ((1, k.artis), (-1, k.azalis)):
            adim = 0.5 if pay is None else float(pay) * 0.5
            if adim == 0:
                continue
            yeni = model.kopya()
            i = [kk.ad for kk in yeni.kisitlar].index(k.ad)
            yeni.kisitlar[i].sag = k.sag + Fraction(yon * adim).limit_denominator(10**6)
            cz = coz(yeni, alternatif_denetle=False)
            assert cz.durum == "en_iyi"
            assert cz.z == pytest.approx(z0 + float(yeni.kisitlar[i].sag - k.sag) * float(k.golge_fiyat), rel=1e-7, abs=1e-7)


@pytest.mark.kiyas
@pytest.mark.parametrize("seed", range(15))
def test_amac_araligi_gecerli(seed):
    """Aralığın içinde en iyi x değişmez (tek çözümlü modellerde)."""
    rng = np.random.default_rng(400 + seed)
    model = rastgele_model(rng, 3, 3, "enb")
    r = duyarlilik(model)
    if r.cozum.alternatif or r.cozum.bozulma:
        pytest.skip("alternatif / bozulmuş en iyi: aralık tek temel için")
    x0 = np.array([float(r.cozum.x[a]) for a in model.degiskenler])
    for d in r.degiskenler:
        for yon, pay in ((1, d.artis), (-1, d.azalis)):
            adim = 1.0 if pay is None else float(pay) * 0.5
            if adim == 0:
                continue
            j = model.degiskenler.index(d.ad)
            c = list(model.c)
            c[j] = c[j] + Fraction(yon * adim).limit_denominator(10**6)
            cz = coz(model.kopya(c=c), alternatif_denetle=False)
            assert _x(cz, model) == pytest.approx(x0, abs=1e-7)
            if pay is not None:  # sınırın biraz ötesinde çözüm değişmeli
                c[j] = model.c[j] + yon * pay * Fraction(3, 2)
                cz2 = coz(model.kopya(c=c), alternatif_denetle=False)
                assert not np.allclose(_x(cz2, model), x0, atol=1e-7)


def test_enkucukleme_araliklari():
    from dogrusalprog.ornekler import ornek_model

    m = ornek_model("b1_ornek2_tavuk")
    r = duyarlilik(m)
    # gereksinimler ≥: gölge fiyat pozitif (fazla gereksinim maliyeti artırır)
    assert r.kisit("karbonhidrat").golge_fiyat == Fraction(9, 14)
    assert r.kisit("protein").golge_fiyat == Fraction(17, 42)
    assert r.kisit("vitamin").golge_fiyat == 0
    # vitamin kısıtı 5/7 fazla karşılanıyor: 5/7 artışa kadar bağlayıcı olmaz
    assert r.kisit("vitamin").artis == Fraction(5, 7) and r.kisit("vitamin").azalis is None
    # buğday temel dışı: maliyeti indirgenmiş maliyet kadar düşmeden girmez
    bugday = r.degisken("x2")
    assert bugday.artis is None and bugday.azalis == -bugday.indirgenmis


def test_sag_taraf_dual_simpleksle_devam(metal):
    """Bakır 20 → 200: alüminyum darboğaz olur, dual simpleks yeni temeli bulur (Bölüm 7 son paragrafı)."""
    s = sag_taraf_degistir(metal, {"bakır": 200})
    hz = coz(metal.kopya(kisitlar=[metal.kisitlar[0].__class__([6, 4], "<=", 200, "bakır")] + metal.kisitlar[1:]))
    assert s.durum == "en_iyi" and float(s.z) == pytest.approx(hz.z)
    assert any("dual simpleks" in n for n in s.notlar)


def test_amac_degistir_primal_devam(metal):
    s = amac_degistir(metal, {"x1": 10})
    hz = coz(metal.kopya(c=[10, 3]))
    assert float(s.z) == pytest.approx(hz.z)
    s2 = amac_degistir(metal, {"x2": 4})  # aralık içinde: aynı temel
    assert s2.x == {"x1": 0, "x2": 5} and s2.z == 20


def test_rapor_metni_ve_hata(metal):
    r = duyarlilik(metal)
    assert "İzin verilen artış" in r.metin()
    from dogrusalprog import DPModeli

    with pytest.raises(NotImplementedError):
        duyarlilik(DPModeli.metinden("enb: x1; x1 <= 3; x1 serbest"))
    with pytest.raises(ValueError):
        duyarlilik(DPModeli.metinden("enb: x1; x1 >= 3"))
