"""Excel Çözücü şablonu üret; konvekslik denetimi (doğrusal olmayan amaçlar için ön kontrol)."""

import os

from dogrusalprog import DPModeli, konvekslik

model = DPModeli.metinden("""
enk: 2x1 + 3x2
protein: 4x1 + 2x2 >= 16
lif: x1 + 3x2 >= 9
""")
os.makedirs("cikti", exist_ok=True)
try:
    from dogrusalprog import excel_sablonu
    print("Excel:", excel_sablonu(model, "cikti/diyet.xlsx"), "(Veri > Çözücü ile çalıştırın)")
except ImportError:
    print("Excel için: pip install openpyxl")

s = konvekslik("x1**2 + x1*x2 + 2*x2**2 - 4*x1", ["x1", "x2"])
print(s.ek["sinif"], s.ek["basta_gelen"], "->", s.yorum)
