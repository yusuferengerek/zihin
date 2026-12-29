# Sonuç

*[Geriye bakış](retrospective.tr.md) · [English](result.en.md)*

Deney şu soruyu soruyor: geçmiş epizotlardan derlenmiş beceri kartları ve hata kartları, bir ajanın
yeni bir görevi çözmek için yaptığı model çağrısı sayısını düşürüyor mu?

Bu deneyde düşürdüğü gösterilemedi. Hipotez desteklenmedi.

## Tasarım

1. Tek model, `qwen2.5-coder:32b-instruct-q4_K_M`, AppWorld'ün `test_normal` bölmesinden, dünyayı
   değiştirmeyi isteyen ve kurulumda kullanılmamış 104 görevde koştu.
2. Üç koşul var: kartsız taban, beceri ve hata kartlı kol, aynı sayıda ama alakasız kart taşıyan kontrol.
3. Her görev her koşulda üç tohumla koştu, 930 epizot. Kart bulunamayan tek görevde yalnız taban koştu.
4. Ölçü, görev başına model çağrısı. Çözülmeyen epizot adım tavanıyla sayılıyor, üç tohum
   ortalanıyor, koşullar görev içinde karşılaştırılıyor.
5. Sorular ve görevler koşudan önce yazıldı, analiz bir kez koştu. Sonradan yazılan ya da değişen
   her şey en alttaki listede.

## Sayılar

| Karşılaştırma | Görev | Fark, model çağrısı | %95 aralık | Hüküm |
|---|---|---|---|---|
| `Y-1`: kartlı kol – taban | 103 | +1,59 | −1,21 ile 4,26 | hipotez desteklenmedi |
| `Y-6.2`: kartlı kol – alakasız kart | 101 | +2,28 | −0,76 ile 5,26 | içerik hacimden ayırt edilemedi |

Artı fark, kartlı kolun daha çok çağrı kullandığı anlamına geliyor. Tabanın ortalaması 46,82.

Geçen epizotların oranı, betimsel: taban %33,0, kartlı kol %28,8, alakasız kart %34,0 (koşul başına 309 epizot).

Kaynak: [results/phase-one-analysis.json](../results/phase-one-analysis.json).

## Ne gösteriyor

- Kartların model çağrısını düşürdüğüne dair kanıt yok. Aralık, 1,21 çağrıdan büyük bir düşüşle bağdaşmıyor.
- İlgili kartların alakasız kartlardan iyi olduğuna dair kanıt yok.
- Epizotları iki ayrı ekran kartında koşan iki görev çıkarılınca ya da tavan 1,5 ve 2 katına
  çıkarılınca iki okuma da değişmiyor.

## Ne göstermiyor

- Kartların etkisiz olduğunu göstermiyor. Aralık 1,21 çağrılık bir düşüşü de 4,26 çağrılık bir artışı da içeriyor.
- Yalnız çözülen görevlerde bir kazanç olup olmadığını göstermiyor. İki kolun da çözdüğü görevlerde
  fark tabana karşı −0,27 (45 görev), alakasız karta karşı −1,18 çağrı (39 görev). Bu görevler
  sonuca göre seçiliyor ve bu ölçü hüküm vermiyor.
- Beceri ve hata kartlarının tek başlarına ne yaptığını göstermiyor. O koşullar koşulmadı.
- Başka bir modelde ya da başka görevlerde ne olacağını göstermiyor.

## Ön kayıttan sapmalar

Metinleri [ön kaydın](../experiments/preregistration.md) eklerinde. İlk sekizi analizden önce, son
üçü sonuç okunduktan sonra yazıldı.

1. Dilim 2'nin son 34 epizodu, ilan edilen A100 yerine G4'te koştu: A.2, 1 Aralık 2026 eki.
2. Faz 1'in geri kalanı için kart önce G4, sonra A100 ya da G4 olarak yeniden ilan edildi: A.2, 4 ve
   12 Aralık 2026 ekleri.
3. Kayıt kodu faz 1'in ortasında değişti, bytes taşıyan parametre artık yazılıyor: A.9, 30 Kasım 2026'nın birinci eki.
4. Aynı kod ikinci kez değişti, JSON'un yazamadığı öbür değerler türüyle yazılıyor: A.9, 30 Kasım 2026'nın ikinci eki.
5. Dilim 1'in geçen epizot ve sonlanma toplamları yasağa rağmen görüldü, koşula göre değil: A.7, 24 Kasım 2026 eki.
6. Dilim 2 alınırken izin verilenden fazla toplam görüldü, koşula göre değil: A.7, 4 Aralık 2026'nın sapma eki.
7. Ön koşul kapısının eşiği, 0,25, kapının verisi görüldükten sonra ilan edildi: A.6, 28 Aralık 2026 eki.
8. Tohumların ortalanması, Wilcoxon alt kümesi ve aralığın düzeyi koşulardan sonra yazıldı: A.3, 28 Aralık 2026 eki.
9. Örneklemi büyütme tetiği ateşledi ve izlenmedi: A.7, 28 Aralık 2026 eki.
10. Faz 2 koşulmadı: A.7, 28 Aralık 2026 eki.
11. Ön kaydın yazımı 28 Aralık 2026'da, sonuç okunduktan sonra üslup için düzeltildi. İçerik değişmedi. Özgün metin arşivin `86a65a279f37` commit'inde: `K-244`, `S-103`.
