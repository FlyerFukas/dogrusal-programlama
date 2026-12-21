from fractions import Fraction

import numpy as np
import pytest

from dogrusalprog import DPModeli, Kisit


def F(x, y=1):
    return Fraction(x, y)


@pytest.fixture
def metal():
    """Bölüm 4.2 Örnek 2."""
    return DPModeli.metinden("enb: 2x1 + 3x2; bakır: 6x1 + 4x2 <= 20; alüminyum: 3x1 + x2 <= 30; çinko: x1 + x2 <= 40")


def rastgele_model(rng: np.random.Generator, n: int, m: int, amac: str = "enb", karisik: bool = False) -> DPModeli:
    """Tamsayı katsayılı rastgele model (kıyas testleri için). karisik: ≥ ve = kısıtları da içerir."""
    c = rng.integers(-3 if amac == "enk" else 1, 10, n).tolist()
    if amac == "enk":
        c = rng.integers(1, 10, n).tolist()
    kisitlar = []
    for i in range(m):
        a = rng.integers(0, 8, n).tolist()
        if sum(a) == 0:
            a[0] = 1
        isaret = "<="
        if karisik:
            isaret = rng.choice(["<=", ">=", "="], p=[0.5, 0.35, 0.15]).item()
        kisitlar.append(Kisit(a, isaret, int(rng.integers(5, 40)), f"K{i + 1}"))
    if amac == "enk" and not any(k.isaret in (">=", "=") for k in kisitlar):
        kisitlar[0].isaret = ">="
    return DPModeli(amac, c, kisitlar)
