"""Örnekler: Bölüm 3 grafik yöntem ve Bölüm 4.1 köşe noktası teoremi."""

from fractions import Fraction

import pytest

from dogrusalprog import DPModeli, coz, grafik_coz, simpleks
from dogrusalprog.ornekler import ornek_model

from conftest import F

pytestmark = pytest.mark.ornek


def test_ornek1_dogru_kesisimleri_duzeltilen():
    """x + 2y - 4 = 0: (0, 2) ve (4, 0). Kaynakta "2x + y - 4 = 0 ... (0, 2) ve (0, 4)" dizgisi."""
    a, b, c = 1, 2, 4
    assert (0, Fraction(c, b)) == (0, 2) and (Fraction(c, a), 0) == (4, 0)


def test_ornek2_ve_3_yari_uzay():
    assert (6 * 0 + 10 * 3, 6 * 5 + 10 * 0) == (30, 30)
    # Örnek 3: orijin x + 2y ≤ 4'ü sağlar, x - 2y ≤ -2'yi sağlamaz (kaynağın "O testi")
    assert 0 + 0 <= 4 and not (0 - 0 <= -2)


def test_ornek4_ve_7_bos_kume():
    g = grafik_coz(ornek_model("b3_ornek7_bos"))
    assert g.bolge == "bos" and g.durum == "uygun_degil"


def test_ornek5_koseler_ve_gereksiz():
    g = grafik_coz(ornek_model("b3_ornek5"))
    beklenen = {(0, 0): 0, (0, 4): 32, (F(9, 7), 4): F(278, 7), (3, 0): 18}
    assert dict(zip(g.kosegenler, g.degerler)) == beklenen
    assert g.en_iyi_noktalar == [(F(9, 7), 4)] and float(g.z) == pytest.approx(39.7, abs=0.02)
    assert g.gereksiz == ["K2", "K3"]  # kaynağın "6x1 + 7x2 ≤ 42 ve x1 ≤ 3 fazladan" tespiti


def test_ornek6_enkucukleme():
    g = grafik_coz(ornek_model("b3_ornek6"))
    d = dict(zip(g.kosegenler, g.degerler))
    assert d[(0, 8)] == 80 and d[(F(6, 5), F(16, 5))] == F(196, 5) and d[(F(24, 5), F(4, 5))] == F(184, 5) and d[(8, 0)] == 48
    assert g.en_iyi_noktalar == [(F(24, 5), F(4, 5))] and g.z == F(184, 5)  # 36.8


def test_ornek8_sinirsiz():
    g = grafik_coz(ornek_model("b3_ornek8_sinirsiz"))
    assert g.bolge == "sinirsiz" and g.durum == "sinirsiz"
    assert simpleks(ornek_model("b3_ornek8_sinirsiz")).durum == "sinirsiz"


def test_ornek9_tek_nokta_degil_duzeltilen():
    """Kaynakta uygun bölge "tek nokta" (A). Doğrusu: 3x1 + 5x2 = 24 üzerinde x2 ∈ [3, 24/5] doğru parçası
    ((3, 3) ile (0, 24/5) arası). Z = 7x1 + 9x2 en küçüğü (0, 24/5)'te 43.2; A = (3, 3)'te 48."""
    g = grafik_coz(ornek_model("b3_ornek9_nokta"))
    assert g.bolge == "dogru_parcasi"
    assert set(g.kosegenler) == {(3, 3), (0, F(24, 5))}
    assert g.z == F(216, 5) and g.en_iyi_noktalar == [(0, F(24, 5))]
    assert ornek_model("b3_ornek9_nokta").amac_degeri((3, 3)) == 48


def test_ornek10_veri_sekille_uyusmuyor_duzeltilen():
    """Metindeki model (≥ 12, ≥ 12, ≤ 6) ile çözüm (A(0, 3), B(6/5, 6/5), C(3, 0), Z = 21) uyuşmuyor; çözüm ve
    şekil (≥ 6, ≥ 6, ≤ 3) modeline ait. Metin modeli: en iyi 42, (6, 0) ile (0, 6) arası."""
    sekil = grafik_coz(ornek_model("b3_ornek10_sekil"))
    d = dict(zip(sekil.kosegenler, sekil.degerler))
    assert d == {(0, 3): 21, (F(6, 5), F(6, 5)): F(84, 5), (3, 0): 21}
    assert sorted(sekil.en_iyi_noktalar) == [(0, 3), (3, 0)]  # alternatif en iyiler
    metin = grafik_coz(ornek_model("b3_ornek10_metin"))
    assert metin.z == 42 and sorted(metin.en_iyi_noktalar) == [(0, 6), (6, 0)]


@pytest.mark.parametrize("ad,durum,z", [
    ("b3_problem1a", "en_iyi", 20),
    ("b3_problem1b", "en_iyi", 12),
    ("b3_problem1c", "en_iyi", 0),
    ("b3_problem1d", "uygun_degil", None),
])
def test_problemler(ad, durum, z):
    """Alıştırmalar (kaynakta çözüm yok; ek yöntem): a (7, 2); b (0, 2); c orijin; d çözümsüz."""
    g = grafik_coz(ornek_model(ad))
    assert g.durum == durum and g.z == z


def test_kose_teoremi_konveks_bilesen():
    """Bölüm 4.1 (b): alternatif en iyi köşelerin her konveks bileşeni de en iyidir."""
    m = ornek_model("b3_ornek10_sekil")
    A, C = (0, 3), (3, 0)
    for a in [Fraction(k, 10) for k in range(11)]:
        T = (a * A[0] + (1 - a) * C[0], a * A[1] + (1 - a) * C[1])
        assert m.uygun_mu(T) and m.amac_degeri(T) == 21
    # (a): HiGHS'in bulduğu en iyi değer bir köşenin değerine eşit
    g = grafik_coz(ornek_model("b3_ornek6"))
    assert coz(ornek_model("b3_ornek6")).z == pytest.approx(float(min(g.degerler)))


def test_ciz(tmp_path):
    pytest.importorskip("matplotlib")
    from dogrusalprog import ciz

    yol = ciz(grafik_coz(ornek_model("b3_ornek5")), str(tmp_path / "ornek5.png"))
    assert (tmp_path / "ornek5.png").stat().st_size > 1000 and yol.endswith(".png")
