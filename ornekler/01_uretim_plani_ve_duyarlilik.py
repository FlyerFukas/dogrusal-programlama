"""Üretim planı (uydurma veri): üç ürün, üç kaynak. HiGHS ile çöz, gölge fiyat ve aralıkları oku."""

from dogrusalprog import DPModeli, coz, duyarlilik, sag_taraf_degistir

model = DPModeli.metinden("""
enb: 40 masa + 30 sandalye + 55 dolap
marangoz: 3 masa + 2 sandalye + 5 dolap <= 300
boya: 1 masa + 1 sandalye + 2 dolap <= 110
depo: 2 masa + 1 sandalye + 4 dolap <= 220
""")
print(model, "\n")

cozum = coz(model)
print(cozum.sonuc, "\n")

rapor = duyarlilik(model)
print(rapor.metin(), "\n")

# Marangozhane 30 saat fazla mesai yaparsa? Aralık içindeyse gölge fiyat yeter, değilse dual simpleks devam eder.
yeni = sag_taraf_degistir(model, {"marangoz": 330})
print("marangoz 330 saat ->", yeni.z, yeni.notlar[0])
