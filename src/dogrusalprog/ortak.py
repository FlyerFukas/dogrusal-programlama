"""Modüller arasında paylaşılan yapı taşları: sonuç nesnesi, varsayım kaydı, kesir yardımcıları.

Sonuç nesnesinin alan adları `cikarimsal-istatistik` deposundaki `Sonuc` sözleşmesiyle aynıdır
(depolar arası bağımlılık kurulmadı). Doğrusal programlamada `deger` en iyi amaç
değeridir; standart hata, güven aralığı ve p-değeri yoktur (`None`). Etki büyüklüğünün yerini en
yüksek gölge fiyat alır: "bir birim daha hangi kaynak, ne kazandırır" sorusunun cevabı.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

__all__ = ["Varsayim", "Sonuc", "kesir", "kesir_metni", "sayiya"]


@dataclass(frozen=True)
class Varsayim:
    """Denetlenen tek bir varsayım ya da model koşulu.

    saglandi: True / False; veriyle sınanamadıysa None.
    oneri: koşul bozulduğunda ne yapılmalı.
    """

    ad: str
    saglandi: bool | None
    aciklama: str
    oneri: str = ""

    def __str__(self) -> str:
        isaret = {True: "SAĞLANDI", False: "BOZULDU", None: "DENETLENEMEDİ"}[self.saglandi]
        metin = f"[{isaret}] {self.ad}: {self.aciklama}"
        if self.oneri and self.saglandi is not True:
            metin += f" Öneri: {self.oneri}"
        return metin


@dataclass
class Sonuc:
    """Bir hesabın tam kaydı (cikarimsal sözleşmesi).

    deger: ana çıktı (en iyi Z, oyunun değeri, minör ...). yorum: tek cümlelik Türkçe sonuç.
    etki: {"ad", "deger", "yorum"}. varsayimlar: denetlenen koşullar. ek: yönteme özgü ayrıntı.
    """

    yontem: str
    deger: float | None
    yorum: str
    se: float | None = None
    guven_araligi: tuple[float, float] | None = None
    guven_duzeyi: float | None = None
    p: float | None = None
    istatistik_adi: str = ""
    etki: dict[str, Any] | None = None
    varsayimlar: list[Varsayim] = field(default_factory=list)
    ek: dict[str, Any] = field(default_factory=dict)

    @property
    def varsayimlar_saglandi(self) -> bool:
        """Bozulan koşul yoksa True (denetlenemeyenler bozuk sayılmaz)."""
        return all(v.saglandi is not False for v in self.varsayimlar)

    @property
    def uyarilar(self) -> list[str]:
        return [str(v) for v in self.varsayimlar if v.saglandi is False]

    def sozluk(self) -> dict[str, Any]:
        """JSON'a yazılabilir düz sözlük (kesirler ondalığa çevrilir)."""
        return {
            "yontem": self.yontem,
            "istatistik_adi": self.istatistik_adi,
            "deger": _jsonla(self.deger),
            "se": self.se,
            "guven_araligi": self.guven_araligi,
            "guven_duzeyi": self.guven_duzeyi,
            "p": self.p,
            "etki": _jsonla(self.etki),
            "varsayimlar": [
                {"ad": v.ad, "saglandi": _jsonla(v.saglandi), "aciklama": v.aciklama, "oneri": v.oneri}
                for v in self.varsayimlar
            ],
            "uyarilar": self.uyarilar,
            "yorum": self.yorum,
            "ek": _jsonla(self.ek),
        }

    def json(self, **kw: Any) -> str:
        return json.dumps(self.sozluk(), ensure_ascii=False, **kw)

    def __str__(self) -> str:
        satirlar = [f"{self.yontem}", f"  {self.istatistik_adi or 'değer'} = {kesir_metni(self.deger)}"]
        if self.etki:
            satirlar.append(f"  {self.etki.get('ad')}: {kesir_metni(self.etki.get('deger'))}")
        for v in self.varsayimlar:
            satirlar.append(f"  {v}")
        satirlar.append(f"  Yorum: {self.yorum}")
        return "\n".join(satirlar)


def _jsonla(nesne: Any) -> Any:
    """Kesir, numpy sayısı, tuple ve iç içe sözlükleri JSON uyumlu hale getirir."""
    if isinstance(nesne, Fraction):
        return float(nesne)
    if isinstance(nesne, dict):
        return {str(k): _jsonla(v) for k, v in nesne.items()}
    if isinstance(nesne, (list, tuple)):
        return [_jsonla(v) for v in nesne]
    if hasattr(nesne, "tolist"):
        return _jsonla(nesne.tolist())
    if hasattr(nesne, "item") and not isinstance(nesne, (str, bytes)):
        return nesne.item()
    if hasattr(nesne, "sozluk"):
        return nesne.sozluk()
    if isinstance(nesne, (int, float, str, bool)) or nesne is None:
        return nesne
    return str(nesne)


def kesir(deger: Any) -> Fraction:
    """Sayıyı kesin kesre çevirir. Ondalık yazım (0.15) ikili yuvarlama taşımadan 15/100 olur."""
    if isinstance(deger, Fraction):
        return deger
    if isinstance(deger, bool):
        raise TypeError("mantıksal değer sayı yerine kullanılamaz")
    if isinstance(deger, int):
        return Fraction(deger)
    if isinstance(deger, str):
        return Fraction(deger.replace(",", ".").strip())
    if hasattr(deger, "item"):
        deger = deger.item()
    if isinstance(deger, float):
        # repr en kısa ondalık gösterimi verir: 0.1 -> "0.1" -> 1/10
        return Fraction(repr(deger))
    return Fraction(deger)


def kesir_metni(deger: Any) -> str:
    """Kesri klasik tablosundaki gibi yazar: 5/2, -1/3, 15."""
    if deger is None:
        return "-"
    if isinstance(deger, Fraction):
        return str(deger.numerator) if deger.denominator == 1 else f"{deger.numerator}/{deger.denominator}"
    if isinstance(deger, float):
        return f"{deger:.6g}"
    return str(deger)


def sayiya(deger: Any) -> float:
    """Kesir ya da sayıyı float'a çevirir (raporlama için)."""
    return float(deger)
