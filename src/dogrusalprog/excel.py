"""Excel Çözücü (Solver) şablonu: modeli formüllü bir çalışma kitabına yazar.

Klasik örnekleri Excel Çözücü ile yapılmıştı (MMULT formülleri, Answer Report). Bu modül aynı modeli
SUMPRODUCT formülleriyle, Çözücü'ye hazır biçimde yazar ve değişken hücrelerine HiGHS çözümünü koyar;
dosya açılınca formüller aynı Z'yi verir. Excel'de Veri > Çözücü ile yeniden çözülerek kıyaslanabilir.

Sayfalar:
- "Model": değişkenler, amaç katsayıları, kısıt matrisi, sol taraf formülleri, işaret, sağ taraf, aylak.
- "Rapor": durum, gölge fiyatlar ve (x ≥ 0 modellerde) duyarlılık aralıkları (Excel Duyarlılık Raporu düzeni).
- "Cozucu": Çözücü penceresine girilecek ayarlar.
"""

from __future__ import annotations

from .coz import coz
from .model import DPModeli

__all__ = ["excel_sablonu"]


def excel_sablonu(model: DPModeli, dosya: str, duyarlilik_ekle: bool = True) -> str:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
        from openpyxl.utils import get_column_letter as harf
    except ImportError as e:  # pragma: no cover
        raise ImportError("excel_sablonu() için openpyxl kurun: pip install openpyxl") from e

    cz = coz(model, alternatif_denetle=False)
    wb = Workbook()
    ws = wb.active
    ws.title = "Model"
    kalin = Font(bold=True)
    sari = PatternFill("solid", fgColor="FFF2CC")
    n, m = model.n, model.m
    ilk, son = harf(2), harf(n + 1)

    ws["A1"] = model.ad or "Doğrusal programlama modeli"
    ws["A1"].font = kalin
    ws["A3"] = "Değişken"
    ws["A4"] = "Değer (Çözücü değiştirir)"
    ws["A5"] = "Amaç katsayısı"
    for j, ad in enumerate(model.degiskenler):
        col = harf(j + 2)
        ws[f"{col}3"] = ad
        ws[f"{col}3"].font = kalin
        ws[f"{col}4"] = cz.x.get(ad, 0.0) if cz.durum == "en_iyi" else 0
        ws[f"{col}4"].fill = sari
        ws[f"{col}5"] = float(model.c[j])
    zcol = harf(n + 3)
    ws[f"{zcol}3"] = f"Z ({'en büyükle' if model.amac == 'enb' else 'en küçükle'})"
    ws[f"{zcol}3"].font = kalin
    ws[f"{zcol}4"] = f"=SUMPRODUCT(${ilk}$4:${son}$4,{ilk}5:{son}5)"

    ws["A7"] = "Kısıt"
    ws["A7"].font = kalin
    sol_c, isaret_c, sag_c, aylak_c = harf(n + 2), harf(n + 3), harf(n + 4), harf(n + 5)
    for baslik, col in (("Sol taraf", sol_c), ("İşaret", isaret_c), ("Sağ taraf", sag_c), ("Aylak / artık", aylak_c)):
        ws[f"{col}7"] = baslik
        ws[f"{col}7"].font = kalin
    for i, k in enumerate(model.kisitlar):
        r = 8 + i
        ws[f"A{r}"] = k.ad
        for j, a in enumerate(k.katsayilar):
            ws[f"{harf(j + 2)}{r}"] = float(a)
        ws[f"{sol_c}{r}"] = f"=SUMPRODUCT(${ilk}$4:${son}$4,{ilk}{r}:{son}{r})"
        ws[f"{isaret_c}{r}"] = {"<=": "<=", ">=": ">=", "=": "="}[k.isaret]
        ws[f"{sag_c}{r}"] = float(k.sag)
        ws[f"{aylak_c}{r}"] = f"={sag_c}{r}-{sol_c}{r}" if k.isaret == "<=" else f"={sol_c}{r}-{sag_c}{r}"

    # ---- Rapor
    rp = wb.create_sheet("Rapor")
    rp["A1"] = "Çözüm raporu (HiGHS)"
    rp["A1"].font = kalin
    rp["A2"] = f"Durum: {cz.durum}"
    rp["A3"] = cz.sonuc.yorum if cz.sonuc else ""
    satir = 5
    if cz.durum == "en_iyi":
        rp.cell(satir, 1, "Kısıt").font = kalin
        rp.cell(satir, 2, "Gölge fiyat (dZ/db)").font = kalin
        rp.cell(satir, 3, "Aylak").font = kalin
        for k in model.kisitlar:
            satir += 1
            rp.cell(satir, 1, k.ad)
            rp.cell(satir, 2, cz.golge_fiyat[k.ad])
            rp.cell(satir, 3, cz.aylak[k.ad])
        if duyarlilik_ekle and all(s == ">=0" for s in model.isaretler):
            from .duyarlilik import duyarlilik

            d = duyarlilik(model)
            satir += 2
            for j, b in enumerate(["Değişken", "Değer", "Zj - Cj", "Amaç katsayısı", "İzin verilen artış", "İzin verilen azalış"]):
                rp.cell(satir, j + 1, b).font = kalin
            for da in d.degiskenler:
                satir += 1
                for j, v in enumerate([da.ad, float(da.deger), float(da.indirgenmis), float(da.c),
                                       "sınırsız" if da.artis is None else float(da.artis), "sınırsız" if da.azalis is None else float(da.azalis)]):
                    rp.cell(satir, j + 1, v)
            satir += 2
            for j, b in enumerate(["Kısıt", "Sol taraf", "Gölge fiyat", "Sağ taraf", "İzin verilen artış", "İzin verilen azalış"]):
                rp.cell(satir, j + 1, b).font = kalin
            for ka in d.kisitlar:
                satir += 1
                for j, v in enumerate([ka.ad, float(ka.sol), float(ka.golge_fiyat), float(ka.sag),
                                       "sınırsız" if ka.artis is None else float(ka.artis), "sınırsız" if ka.azalis is None else float(ka.azalis)]):
                    rp.cell(satir, j + 1, v)

    # ---- Çözücü ayarları
    cs = wb.create_sheet("Cozucu")
    ayarlar = [
        ("Amaç hücresi", f"Model!${zcol}$4"),
        ("Hedef", "En Büyük" if model.amac == "enb" else "En Küçük"),
        ("Değişken hücreleri", f"Model!${ilk}$4:${son}$4"),
    ]
    for i, k in enumerate(model.kisitlar):
        r = 8 + i
        ayarlar.append((f"Kısıt {k.ad}", f"Model!${sol_c}${r} {k.isaret} Model!${sag_c}${r}"))
    ayarlar.append(("Çözüm yöntemi", "Simplex LP"))
    isaretsiz = [a for a, s in zip(model.degiskenler, model.isaretler) if s != ">=0"]
    ayarlar.append(("Kısıtlanmamış değişkenleri negatif olmayan yap", "İşaretli" if not isaretsiz else f"İşaretsiz bırakın ({', '.join(isaretsiz)} serbest / ≤ 0); ≥ 0 olanlara ayrı kısıt ekleyin"))
    for i, (a, b) in enumerate(ayarlar, start=1):
        cs.cell(i, 1, a).font = kalin
        cs.cell(i, 2, b)
    for sayfa in (ws, rp, cs):
        sayfa.column_dimensions["A"].width = 28
    wb.save(dosya)
    return dosya
