"""İki firmanın fiyat savaşı (uydurma kazanç matrisi, satır firması açısından pazar payı puanı)."""

from dogrusalprog import eyer_noktasi, grafik_oyun, oyun_coz

A = [[3, -1, 2],
     [-2, 4, 1]]
print("eyer noktası:", eyer_noktasi(A))
print(grafik_oyun(A))          # 2 × n: grafik yöntem
print(oyun_coz(A).ek["q"])     # sütun firmasının karma stratejisi
