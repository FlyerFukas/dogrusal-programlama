"""Bağımsız kıyas: kesin kesirli simpleks (büyük M, iki aşamalı, dual) ↔ SciPy HiGHS ↔ PuLP + CBC.

Üç uygulama birbirinden bağımsızdır: tablo.py bu depoda yazıldı, HiGHS (SciPy içinde) ve CBC (COIN-OR)
ayrı kod tabanlarıdır. Rastgele modellerde durum (en iyi / uygun değil / sınırsız), en iyi Z ve gölge
fiyatlar karşılaştırılır.
"""

from fractions import Fraction

import numpy as np
import pytest

from dogrusalprog import DPModeli, coz, dualite_denetle, dual_kur, simpleks

from conftest import rastgele_model

pulp = pytest.importorskip("pulp")


def pulp_coz(model: DPModeli):
    prob = pulp.LpProblem("m", pulp.LpMaximize if model.amac == "enb" else pulp.LpMinimize)
    sin = {">=0": (0, None), "<=0": (None, 0), "serbest": (None, None)}
    x = [prob.add_variable(f"v{j}", lowBound=sin[s][0], upBound=sin[s][1]) for j, s in enumerate(model.isaretler)]
    prob += pulp.lpSum(float(c) * xi for c, xi in zip(model.c, x))
    for k in model.kisitlar:
        ifade = pulp.lpSum(float(a) * xi for a, xi in zip(k.katsayilar, x))
        prob += (ifade <= float(k.sag)) if k.isaret == "<=" else (ifade >= float(k.sag)) if k.isaret == ">=" else (ifade == float(k.sag))
    istat = prob.solve(pulp.COIN_CMD(msg=False))
    durum = int(istat.status)
    ad = {1: "en_iyi", -1: "uygun_degil", -2: "sinirsiz"}.get(durum, "hata")
    return ad, (istat.objective if ad == "en_iyi" else None)


VAKALAR = [(seed, n, m, amac, karisik) for seed in range(12) for (n, m, amac, karisik) in
           [(2, 3, "enb", False), (4, 3, "enb", True), (3, 4, "enk", True), (5, 4, "enb", True)]]


@pytest.mark.kiyas
@pytest.mark.parametrize("seed,n,m,amac,karisik", VAKALAR)
def test_uc_cozucu_ayni(seed, n, m, amac, karisik):
    rng = np.random.default_rng(seed)
    model = rastgele_model(rng, n, m, amac, karisik)
    hz = coz(model, alternatif_denetle=False)
    bm = simpleks(model, "buyuk_m")
    ia = simpleks(model, "iki_asamali")
    pd, pz = pulp_coz(model)
    if pd == "uygun_degil" and hz.durum == "sinirsiz":  # CBC bazen sınırsızı "uygun değil" bildirir
        pd = "sinirsiz"
    assert hz.durum == bm.durum == ia.durum, (hz.durum, bm.durum, ia.durum)
    assert pd == hz.durum or (hz.durum == "sinirsiz" and pd in ("uygun_degil", "hata"))
    if hz.durum == "en_iyi":
        assert float(bm.z) == pytest.approx(hz.z, rel=1e-9, abs=1e-9)
        assert bm.z == ia.z  # iki kesin yol birebir aynı kesir
        assert pz == pytest.approx(hz.z, rel=1e-6, abs=1e-6)
        assert model.uygun_mu([bm.x[a] for a in model.degiskenler], tol=0)
        # gölge fiyat: amaç değeri tek ise kesin = HiGHS (bozulmada farklı temel çıkabilir, Z yine aynı)
        if not bm.bozulma:
            for k in model.kisitlar:
                assert float(bm.golge_fiyat[k.ad]) == pytest.approx(hz.golge_fiyat[k.ad], abs=1e-7)


@pytest.mark.kiyas
@pytest.mark.parametrize("seed", range(10))
def test_dual_simpleks_enkucukleme(seed):
    """c ≥ 0 en küçüklemede başlangıç tablosu dual uygundur; dual simpleks HiGHS ile aynı Z'yi bulmalı."""
    rng = np.random.default_rng(100 + seed)
    model = rastgele_model(rng, 3, 3, "enk")
    for k in model.kisitlar:
        k.isaret = ">="
    ds = simpleks(model, "dual")
    hz = coz(model, alternatif_denetle=False)
    assert ds.durum == hz.durum
    if hz.durum == "en_iyi":
        assert float(ds.z) == pytest.approx(hz.z)


@pytest.mark.kiyas
@pytest.mark.parametrize("seed", range(10))
def test_guclu_dualite_rastgele(seed):
    rng = np.random.default_rng(200 + seed)
    model = rastgele_model(rng, 3, 3, "enb", karisik=True)
    s = dualite_denetle(model)
    if s.deger is not None:
        assert all(v.saglandi is not False for v in s.varsayimlar if v.ad in ("güçlü dualite", "tamamlayıcı aylaklık"))
    else:
        assert s.varsayimlar[-1].saglandi


@pytest.mark.kiyas
def test_dualin_duali_kendisi(metal):
    dd = dual_kur(dual_kur(metal))
    assert dd.amac == "enb" and dd.c == metal.c
    assert [k.katsayilar for k in dd.kisitlar] == [k.katsayilar for k in metal.kisitlar]


def test_zayif_dualite():
    """Primal (enb) herhangi uygun çözümün değeri ≤ dual (enk) herhangi uygun çözümün değeri."""
    m = DPModeli.metinden("enb: 2x1 + 5x2 + 7x3; 2x1 + 4x2 + 3x3 <= 10; x1 + 3x2 + x3 <= 20; x1 + 2x2 + x3 <= 40")
    d = dual_kur(m)
    rng = np.random.default_rng(1)
    for _ in range(200):
        x = rng.uniform(0, 3, 3)
        y = rng.uniform(0, 5, 3)
        if m.uygun_mu(x) and d.uygun_mu(y):
            assert m.amac_degeri(x) <= d.amac_degeri(y) + 1e-12


def test_tamsayi(metal):
    m = DPModeli.metinden("enb: 5x1 + 4x2; 6x1 + 4x2 <= 24; x1 + 2x2 <= 6.5")
    lp, ip = coz(m), coz(m, tamsayi=True)
    assert lp.z >= ip.z
    assert all(float(v).is_integer() for v in ip.x.values())
    assert ip.golge_fiyat == {}


def test_alternatif_araliklari_genis():
    m = DPModeli.metinden("enb: 7x1 + 7x2; 2x1 + 3x2 >= 6; 3x1 + 2x2 >= 6; x1 + x2 <= 3")
    cz = coz(m)
    assert cz.alternatif["x1"] == pytest.approx((0, 3)) and cz.alternatif["x2"] == pytest.approx((0, 3))
    assert any(v.ad == "tek en iyi çözüm" and v.saglandi is False for v in cz.sonuc.varsayimlar)


def test_sinirsiz_ve_uygun_degil_mesaji():
    s = coz(DPModeli.metinden("enb: 3x1 + 2x2; -x1 + x2 <= 4; x1 - x2 <= -2"))
    assert s.durum == "sinirsiz" and s.sonuc.deger is None and "sınırsız" in s.sonuc.yorum
    u = coz(DPModeli.metinden("enk: x1; x1 + x2 <= 2; x1 + x2 >= 4"))
    assert u.durum == "uygun_degil" and not u.sonuc.varsayimlar_saglandi


def test_serbest_degisken_kesin_ve_highs():
    m = DPModeli.metinden("enk: x1 + 2x2; K1: x1 + x2 >= -3; K2: x1 - x2 <= 1; K3: x1 >= -5; x1 serbest")
    bm, hz = simpleks(m), coz(m)
    assert bm.durum == hz.durum == "en_iyi"
    assert float(bm.z) == pytest.approx(hz.z)
    assert float(bm.x["x1"]) == pytest.approx(hz.x["x1"])


def test_sonuc_json(metal):
    import json

    s = coz(metal).sonuc
    d = json.loads(s.json())
    assert d["deger"] == pytest.approx(15) and d["ek"]["golge_fiyat"]["bakır"] == pytest.approx(0.75)
    k = json.loads(simpleks(metal).sonuc.json())
    assert k["ek"]["x"]["x2"] == 5.0


def test_alternatif_denetimi_gurultuye_kanmaz():
    """Z'ye tanınan eps payı büyük Z'de değişken aralıklarını ~1e-6 açar; bu alternatif sayılmamalı."""
    from dogrusalprog import DPModeli, coz

    m = DPModeli.metinden("enb: 40a + 30b + 55c; 3a + 2b + 5c <= 300; a + b + 2c <= 110; 2a + b + 4c <= 220")
    s = coz(m).sonuc
    assert [v.saglandi for v in s.varsayimlar if v.ad == "tek en iyi çözüm"] == [True]
