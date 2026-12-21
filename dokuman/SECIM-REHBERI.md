# Seçim rehberi: hangi durumda hangi işlev

Kısa yol: gerçek bir karar problemi için `coz(model)`; kitaplardaki olduğu gibi tabloları görmek için
`simpleks(model)`. İkisi de aynı modeli alır.

## 1. Karar ağacı

```
Problem doğrusal mı? (amaç ve kısıtlar değişkenlerin sabit katlarının toplamı)
├─ hayır
│   ├─ ikinci türevle konveks / konkav mı? .......... konvekslik(ifade, degiskenler)
│   │   (konveks enk / konkav enb ise yerel en iyi = genel en iyi; çözücü bu depoda yok)
│   └─ tek değişkenli uç nokta ...................... uc_nokta_testi(ifade)
└─ evet
    ├─ iki oyunculu sıfır toplamlı oyun mu?
    │   ├─ eyer noktası var mı? ..................... eyer_noktasi(A)
    │   ├─ 2 × n ya da m × 2 ve şekil gerekiyor ...... grafik_oyun(A)
    │   └─ genel ................................... oyun_coz(A)
    ├─ değişkenler tamsayı olmak zorunda mı? (kişi, araç, adet)
    │   └─ evet .................................... coz(model, tamsayi=True)   (DP gevşemesini yuvarlamayın)
    ├─ yalnız 2 değişken ve şekil / köşe listesi ...... grafik_coz(model), ciz(...)
    ├─ klasik tablosu, adım adım ....................... simpleks(model, yontem=...)
    │   ├─ yalnız ≤ kısıtlı enb .................... yontem="buyuk_m" (yapay gerekmez, aynı sonuç)
    │   ├─ ≥ / = kısıt var ......................... "buyuk_m" ya da "iki_asamali"
    │   └─ amaç katsayıları uygun (Zj - Cj ≥ 0), sağ taraf negatif ... "dual"
    └─ gerçek sistem, büyük model ..................... coz(model)  (HiGHS)
        ├─ "kaynak 1 birim artarsa?" ............... cozum.golge_fiyat / duyarlilik(model)
        ├─ "fiyat ne kadar değişebilir?" ........... duyarlilik(model).degisken(ad)
        ├─ yeni sağ taraf / yeni fiyat ............. sag_taraf_degistir / amac_degistir
        ├─ başka eşdeğer çözüm var mı? ............. cozum.alternatif, alternatif_araliklari
        └─ dual model / yorum ...................... dual_kur, dualite_denetle
```

## 2. Çözüm durumları ve ne yapılır

| `durum` | Anlamı | Yapılacak |
|---|---|---|
| `en_iyi` | sonlu en iyi var | varsayımları oku: alternatif, bozulma |
| `uygun_degil` | kısıtlar birlikte sağlanamaz | kısıtları tek tek gevşet; `gereksiz_kisitlar` değil, çelişen çifti ara |
| `sinirsiz` | amaç sonsuza gider | bir kapasite / bütçe kısıtı unutulmuş |

## 3. Sık yapılan yanlışlar
1. **Gölge fiyatı aralık dışında kullanmak.** Gölge fiyat yalnız `duyarlilik` aralığı içinde geçerli; dışında
   temel değişir.
2. **DP sonucunu yuvarlayıp tamsayı çözüm sanmak.** Yuvarlanan nokta uygun olmayabilir ya da en iyi olmayabilir.
   Vardiya örneği: DP 83/3, tamsayı en iyi 28; `tamsayi=True` kullanın.
3. **Tek çözüm sanmak.** `alternatif` True ise başka eşdeğer planlar var; iş kuralına göre seçin
   (`alternatif_araliklari` her değişkenin alabileceği aralığı verir).
4. **Kısıt yönünü karıştırmak.** "En az" ≥, "en fazla" ≤. Bölüm 1 Problem 2 gibi çelişen veri `uygun_degil` döner.
5. **Modeli tek kaynaktan kurmak.** Kaynağın 3. Bölüm Örnek 10'unda metin ile şekil farklı modeller. Modeli
   `print(model)` ile okunur biçimde gösterip iş sahibine onaylatın.
6. **Birim karışıklığı.** Katsayılar arasında 1e6'dan büyük oran sayısal ölçek uyarısı verir; TL yerine bin TL.
7. **Dual simpleksi uygun olmayan amaçla başlatmak.** Dual simpleks Zj - Cj'nin zaten en iyi olmasını ister;
   değilse `simpleks` hata verir, Büyük M ya da iki aşama kullanın.
8. **Bozulmayı (sıfır temel değişken) hata sanmak.** Bozulma geçerli bir çözümdür ama gölge fiyatlar tek değildir.
