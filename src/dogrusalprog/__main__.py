"""Komut satırı: model metnini çözer, raporu ya da JSON'u basar.

    python -m dogrusalprog model.txt            # okunur rapor
    python -m dogrusalprog model.txt --json     # JSON (başka projeler için)
    python -m dogrusalprog model.txt --tablolar # kesin simpleks tabloları
    echo "enb: 2x1+3x2; 6x1+4x2<=20" | python -m dogrusalprog -
"""

from __future__ import annotations

import argparse
import json
import sys

from .coz import coz
from .duyarlilik import duyarlilik
from .model import DPModeli
from .ortak import _jsonla
from .tablo import simpleks


def ana(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="dogrusalprog", description="Doğrusal programlama modelini çözer.")
    ap.add_argument("dosya", help="model metni dosyası ya da '-' (stdin)")
    ap.add_argument("--json", action="store_true", help="sonucu JSON olarak bas")
    ap.add_argument("--tablolar", action="store_true", help="kesin simpleks tablolarını bas")
    ap.add_argument("--tamsayi", action="store_true", help="tüm değişkenleri tamsayı çöz")
    ap.add_argument("--duyarlilik", action="store_true", help="duyarlılık aralıklarını ekle")
    a = ap.parse_args(argv)
    metin = sys.stdin.read() if a.dosya == "-" else open(a.dosya, encoding="utf-8").read()
    model = DPModeli.metinden(metin)
    cz = coz(model, tamsayi=a.tamsayi)
    if a.json:
        cikti = cz.sonuc.sozluk()
        if a.duyarlilik and cz.durum == "en_iyi" and not a.tamsayi:
            cikti["duyarlilik"] = _jsonla(duyarlilik(model).sonuc.ek)
        sys.stdout.write(json.dumps(cikti, ensure_ascii=False, indent=2) + "\n")
        return 0
    print(model)
    print()
    print(cz.sonuc)
    if a.duyarlilik and cz.durum == "en_iyi" and not a.tamsayi:
        print()
        print(duyarlilik(model).metin())
    if a.tablolar:
        for t in simpleks(model).tablolar:
            print()
            print(t.metin())
    return 0


if __name__ == "__main__":
    sys.exit(ana())
