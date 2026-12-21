"""Dual modeli kur, dualite teoremlerini denetle; iki değişkenli modeli grafikle çöz (uydurma veri)."""

import os

from dogrusalprog import DPModeli, ciz, dual_kur, dualite_denetle, grafik_coz

model = DPModeli.metinden("""
enb: 5x1 + 4x2
kesim: 6x1 + 4x2 <= 24
montaj: x1 + 2x2 <= 6
pazar: x2 - x1 <= 1
talep: x2 <= 2
""")
print("Dual model:\n", dual_kur(model), "\n", sep="")
print(dualite_denetle(model), "\n")

g = grafik_coz(model)
for nokta, deger in zip(g.kosegenler, g.degerler):
    print("köşe", tuple(str(v) for v in nokta), "Z =", deger)
print("en iyi:", g.en_iyi_noktalar, "Z =", g.z, "gereksiz kısıtlar:", g.gereksiz)
os.makedirs("cikti", exist_ok=True)
try:
    print("şekil:", ciz(g, "cikti/grafik.png"))
except ImportError:
    print("şekil için: pip install matplotlib")
