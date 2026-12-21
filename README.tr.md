# dogrusalprog: Doğrusal Programlama kütüphanesi

<p align="center">
  <img src=".github/kapak.gif" alt="Masa ve sandalye üretimi için uygun bölge; kâr doğrusu 80 masa ve 30 sandalyede duruyor, kâr 4.100" width="100%">
</p>

[English](README.md)

Kısıtlı kaynakla en iyi kararı (en büyük kâr, en küçük maliyet) bulmak için Türkçe adlı, yorumlu bir Python
kütüphanesi. Her yöntem ve çözümlü örnek kesin kesirli kendi
simpleksimizle yeniden üretildi, SciPy HiGHS ve PuLP/CBC ile bağımsız olarak doğrulandı.

## Ne işe yarar

- **Model kurma:** okunur metinden model (`DPModeli.metinden("enb: 3x1 + 2x2; bakır: 6x1 + 4x2 <= 20")`),
  kanonik / standart biçim, serbest ve ≤ 0 değişkenler, mutlak değer kısıtı.
- **Çözüm:** HiGHS ile sürekli ve tamsayılı DP (`coz`); darboğaz kısıtlar, gölge fiyat, indirgenmiş maliyet,
  alternatif en iyi aralıkları, gereksiz kısıtlar.
- **Adım adım yöntemler:** simpleks tabloları (Zj, Zj - Cj, oranlar) Büyük M (sembolik M), iki aşamalı
  ve dual simpleks; Charnes ve Bland kuralları; bozulma / sınırsız / uygun değil / alternatif tespiti.
- **Duyarlılık:** amaç katsayısı ve sağ taraf için izin verilen artış / azalış; sağ taraf değişince dual
  simpleksle, fiyat değişince primal simpleksle devam.
- **Dualite:** dual model kurma (tüm işaret kuralları), güçlü / zayıf dualite ve tamamlayıcı aylaklık denetimi.
- **Grafik yöntem:** iki değişkende köşeler, bölge türü, en iyi noktalar, matplotlib çizimi.
- **Oyun teorisi:** eyer noktası, DP modeli, kesin karma strateji, 2 × n / m × 2 grafik yöntem.
- **Matris simpleks ve konvekslik:** B⁻¹b, CB B⁻¹N - CN, θ oranı; Hessian asal minörleri, yüksek mertebe türev testi.
- **Excel:** modeli SUMPRODUCT formüllü bir Çözücü şablonuna yazar.

Her çözüm bir `Sonuc` döndürür (çıkarımsal deposuyla aynı sözleşme): değer, **varsayımların tek tek denetimi**
(uygun çözüm, sınırlı amaç, sayısal ölçek, tek en iyi, bölünebilirlik) ve tek cümlelik Türkçe yorum.

## Kurulum

```bash
pip install "dogrusal-programlama @ git+https://github.com/FlyerFukas/dogrusal-programlama"
```

Ek özellikler: `pip install -e ".[excel,grafik,sembolik]"`; testler için `pip install -e ".[test]"`.

## Beş satırlık örnek

```python
from dogrusalprog import DPModeli, coz, duyarlilik
m = DPModeli.metinden("enb: 40 masa + 30 sandalye; marangoz: 3 masa + 2 sandalye <= 300; boya: masa + sandalye <= 110")
s = coz(m)
print(s.sonuc.yorum)            # En iyi Z, çözüm, darboğaz, en değerli kaynak
print(duyarlilik(m).metin())    # izin verilen artış / azalış tabloları
```

Çıktının ilk satırı:

```
En iyi Z = 4100; çözüm: masa = 80, sandalye = 30; darboğaz (bağlayıcı) kısıtlar: marangoz, boya; en değerli kaynak 'marangoz': bir birimi Z'yi +10 değiştirir.
```

Komut satırı: `dogrusalprog model.txt --duyarlilik` (ya da `--tablolar`, `--tamsayi`, `--json`).

## Belgeler

- [dokuman/SECIM-REHBERI.md](dokuman/SECIM-REHBERI.md): hangi durumda hangi işlev, sık yapılan yanlışlar.
- `ornekler/`: her ana yöntem için uydurma veriyle çalışan betik.

## Testler

```bash
PYTHONIOENCODING=utf-8 python -m pytest -q        # tümü
python -m pytest -m ornek -v                         # yalnız örnek hesaplar
```

## Lisans

PolyForm Noncommercial 1.0.0 + ticari lisans: kişisel, eğitim ve araştırma kullanımı ücretsiz; ticari kullanım
için [COMMERCIAL.md](COMMERCIAL.md).
