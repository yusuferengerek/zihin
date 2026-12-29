# Geriye bakış

*[Sonuç](result.tr.md) · [English](retrospective.en.md)*

Bu sayfa projenin öz eleştirisi. Sonuç sayfası ne ölçüldüğünü anlatıyor. Bu sayfa işin nasıl
yürüdüğünü, nerede hata yaptığımı ve bir daha nasıl yapacağımı anlatıyor.

## Sonuç, tek paragraf

Faz 1 koştu: 104 görev, 930 epizot, tek model, tek ortam. Beceri ve hata kartlarının model
çağrısını düşürdüğüne dair kanıt yok (+1,59 çağrı, %95 aralık −1,21 ile 4,26) ve kartlar aynı sayıda
alakasız kart taşıyan kontrolden iyi çıkmadı. Faz 2 koşulmadı. Deney çalıştı. Kartların model
çağrısını düşürdüğü gösterilemedi, etkisiz oldukları da gösterilmedi.

## İyi giden

- Hacmi eşlenmiş kontrol kolu. Kartın içeriği ile bağlama eklenen metnin hacmini ayıran tek şey buydu.
- Kayda yalnız ekleme yapıldı ve onaylayıcı analiz bir kez koştu.
- Her pull request birleştirilmeden önce depoya karşı denetlendi. Bu denetim deponun dışında yapıldı ve
  depoda inceleme kaydı bırakmadı. Ölçüm dosyalarını düşüren yayım hatası da böyle bir denetimde, kayıt
  pull request'e girmeden önce bulundu.

## Kötü giden

1. Üç buçuk ay içinde mekanizmaya yalnız 17 ve 18 Ağustos'ta, 7B modelle baktım. İlki on epizotluk bir
   demoydu. İkincisi üç kollu, 45 epizotluk bir koşuydu ve [raporu](reports/uc-kollu-kart-kosusu.md),
   gürültü kolların arasındaki farktan büyük olduğu için kolların birbirinden ayrılmadığını gösteriyor.
   Kalkan, derleyici, indeks, getirici, kayıt ve ön kayıt kuruldu. Deney 23 Kasım'da başlayana kadar
   deneyin modeliyle kartlı tek bir epizot koşmadı. Ondan sonra da deneyin koşullara göre sonucu
   analize kadar okunmadı.

2. Ölçüyü, tabanda iyileşecek yer olmayan bir noktada seçtim. Taban görevlerin üçte ikisini
   çözemiyordu. Çözülmeyen epizot tavan değeriyle sayıldığı için ölçü fiilen verimliliği ölçmedi,
   geçip geçmediğini ölçtü. Bunu biliyordum: ön kaydın 28 Ağustos eki gereken geçiş oranını 0,75 ile
   0,85 arasında, ölçüleni 0,280 olarak yazıyordu. Bunu sınırlama diye kaydedip deneyi yine de koştum.
   Projenin en pahalı kararı buydu.

3. Analiz kodunu veri toplandıktan sonra yazdım. Ön koşul kapısının sayısı, tohumların birleşmesi ve
   Wilcoxon alt kümesi ön kayıtta yoktu. Eksikler analiz yazılırken çıktı ve koşulardan sonra kondu.
   Analizi sahte veriyle baştan koşsaydım bunları ilk hafta görürdüm.

4. Süreç işin boyutunu aştı. 29,7 saatlik koşu için 102 pull request, 247 karar, 101 sınırlama ve 312
   bin kelime belge üretildi. Her bulgu kendi devam işini doğurdu.

5. Boş sonuçta ne yapacağımı baştan yazmadım. Örneklemi büyütme tetiği, uygulanması faz 1'in birkaç
   katı koşu isteyen bir kuraldı. Ateşlediğinde uygulamadım.

6. Sürecin koruduğu şeyi son gün bıraktım. Ön kaydın yazımını sonuçtan sonra düzelttim ve ön kaydın
   ilk yayımlandığı açık depoyu silip yenisini kurdum. İçerik değişmedi ve özgün metin özel arşivde
   duruyor. Ama ön kaydın veriden önce yazıldığını dışarıdan gösteren kayıt artık açık değil. Silinen
   depo 28 Mart 2027'ye kadar geri yüklenebilir, bu tarihten sonra geri gelmez. Bu yüzden çalışmayı ön
   kayıtlı diye sunmuyorum. Doğru ifade şu: birincil ölçü ve analiz önceden belirlendi, sapmaların
   hepsi sonuç sayfasında listelendi.

7. Koşuları gereğinden yavaş yürüttüm. Hat oturduktan sonra da on görevlik dilimlerin çoğunu tek tek
   içe aldım. Dilim 5 ile 6 ve dilim 10 ile 11 birlikte alındı.

## Bir dahaki sefere

1. İlk hafta, düzenekten önce en küçük uçtan uca deneme.
2. Ölçü, tabanda iyileşecek yer olan bir noktada seçilir. Yer yoksa model ya da görev değişir, deney
   koşmaz.
3. Analiz kodu sahte veriyle, veri toplanmadan önce koşar.
4. Kurallar tek sayfa: birincil ölçü, örneklem, analiz, durma kuralı, boş sonuçta ne yapılacağı.
5. Bilinen bir zayıflık sınırlama diye yazılıp geçilmez. Ya giderilir ya da iş durur.
6. Hat sabitlendikten sonra koşular toplu yapılır.
