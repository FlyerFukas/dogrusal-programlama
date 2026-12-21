"""kitaplardaki olduğu gibi adım adım simpleks: Büyük M, iki aşamalı ve dual simpleks aynı modeli çözer."""

from dogrusalprog import DPModeli, simpleks

model = DPModeli.metinden("""
enk: 4x1 + 3x2 + x3
a: x1 + 2x2 + x3 >= 6
b: 2x1 + x2 + x3 >= 8
""")

for yontem in ("buyuk_m", "iki_asamali", "dual"):
    s = simpleks(model, yontem=yontem)
    print(f"{yontem:12s} Z = {s.z}  x = {s.x}  tablo sayısı = {len(s.tablolar)}")

s = simpleks(model, yontem="dual")
for tablo in s.tablolar:
    print()
    print(tablo.metin())
print("\ngölge fiyatlar:", s.golge_fiyat)
