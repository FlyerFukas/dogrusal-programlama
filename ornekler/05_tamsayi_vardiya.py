"""Vardiya planı (uydurma ihtiyaç): her çalışan art arda 5 gün çalışır. DP gevşemesi ile tamsayı çözümü kıyasla."""

from dogrusalprog import DPModeli, Kisit, coz

ihtiyac = [12, 9, 10, 11, 14, 16, 7]  # Pzt..Paz
gunler = ["pzt", "sal", "car", "per", "cum", "cmt", "paz"]
kisitlar = [Kisit([1 if (j - i) % 7 < 5 else 0 for i in range(7)], ">=", r, gunler[j]) for j, r in enumerate(ihtiyac)]
model = DPModeli("enk", [1] * 7, kisitlar, degiskenler=[f"bas_{g}" for g in gunler])

dp = coz(model)
ip = coz(model, tamsayi=True)
print("DP gevşemesi:", round(dp.z, 3), "kişi (kesirli)")
print("tamsayı en iyi:", round(ip.z), "kişi:", {k: round(v) for k, v in ip.x.items() if v > 0.5})
print(ip.sonuc.varsayimlar[-1])
