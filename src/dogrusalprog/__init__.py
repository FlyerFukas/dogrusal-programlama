"""dogrusalprog: doğrusal programlama çekirdeği (Türkçe, elle hesapla doğrulanmış).

Hızlı başlangıç:

    from dogrusalprog import DPModeli, coz, duyarlilik
    m = DPModeli.metinden("enb: 2x1 + 3x2; bakır: 6x1 + 4x2 <= 20; 3x1 + x2 <= 30; x1 + x2 <= 40")
    print(coz(m).sonuc)          # HiGHS: Z, çözüm, darboğaz, gölge fiyat
    print(duyarlilik(m).metin()) # izin verilen artış / azalış

Öğretim / denetim: `simpleks(m)` her ara tabloyu kesin kesirle kaydeder.
"""

from .coz import DPCozumu, alternatif_araliklari, coz, gereksiz_kisitlar
from .donusum import en_iyilemenin_yonunu_cevir, kanonik_bicim, mutlak_kisit, standart_bicim
from .dual import dual_kur, dualite_denetle
from .duyarlilik import DuyarlilikRaporu, amac_degistir, duyarlilik, sag_taraf_degistir
from .excel import excel_sablonu
from .grafik import GrafikCozum, ciz, grafik_coz
from .konveks import asal_minorler, basta_gelen_minorler, hessian_siniflandir, konvekslik, uc_nokta_testi
from .matris import indirgenmis_maliyetler, oran_testi, tablodan_oku, temel_cozum
from .model import DPModeli, Kisit
from .ortak import Sonuc, Varsayim
from .oyun import eyer_noktasi, grafik_oyun, oyun_coz, oyun_modeli
from .tablo import MSayi, SimpleksSonucu, SimpleksTablosu, simpleks, standart_bicim_kur

__version__ = "0.1.0"

__all__ = [
    "DPModeli", "Kisit", "Sonuc", "Varsayim",
    "coz", "DPCozumu", "gereksiz_kisitlar", "alternatif_araliklari",
    "simpleks", "SimpleksSonucu", "SimpleksTablosu", "MSayi", "standart_bicim_kur",
    "duyarlilik", "DuyarlilikRaporu", "sag_taraf_degistir", "amac_degistir",
    "dual_kur", "dualite_denetle",
    "kanonik_bicim", "standart_bicim", "mutlak_kisit", "en_iyilemenin_yonunu_cevir",
    "grafik_coz", "GrafikCozum", "ciz", "excel_sablonu",
    "oyun_coz", "oyun_modeli", "eyer_noktasi", "grafik_oyun",
    "hessian_siniflandir", "asal_minorler", "basta_gelen_minorler", "konvekslik", "uc_nokta_testi",
    "temel_cozum", "indirgenmis_maliyetler", "oran_testi", "tablodan_oku",
]
