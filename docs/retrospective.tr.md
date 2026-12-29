# Geriye bakış

*[Sonuç](result.tr.md) · [English](retrospective.en.md)*

Bu sayfa projenin öz eleştirisi. Sonuç sayfası ne ölçüldüğünü anlatıyor. Bu sayfa işin nasıl
yürüdüğünü, nerede hata yaptığımı ve bir daha nasıl yapacağımı anlatıyor.

## Sonuç, tek paragraf

Faz 1 koştu: 104 görev, 930 epizot, tek model, tek ortam. Beceri ve hata kartları model çağrısını
düşürmedi (+1,59 çağrı, %95 aralık −1,21 ile 4,26) ve aynı sayıda alakasız kart taşıyan kontrolden
iyi çıkmadı. Faz 2 koşulmadı. Deney çalıştı, cevap hayır.

## İyi giden

- Hacmi eşlenmiş kontrol kolu. Kartın içeriği ile bağlama eklenen metnin hacmini ayıran tek şey buydu.
- Kayda yalnız ekleme yapıldı ve onaylayıcı analiz bir kez koştu.
- Her değişiklik depoda bağımsız olarak doğrulandı. Ölçüm dosyalarını silen yayım hatası böyle bulundu.

## Kötü giden

1. Mekanizmaya üç buçuk ay boyunca hiç bakmadım. Kalkan, derleyici, indeks, getirici, kayıt ve ön
   kayıt kuruldu. Bu sürede deneyin modeliyle kartlı tek bir epizot koşmadı. Kartların bir şey yapıp
   yapmadığını ilk kez analiz gününde gördüm. Ayrı görevlerde on görevlik bir deneme aynı işareti
   aylar önce verirdi.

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
   duruyor. Ama ön kaydın veriden önce yazıldığını dışarıdan gösteren kayıt artık yok. Bu yüzden
   çalışmayı ön kayıtlı diye sunmuyorum. Doğru ifade şu: birincil ölçü ve analiz önceden belirlendi,
   sapmaların hepsi sonuç sayfasında listelendi.

7. Koşuları gereğinden yavaş yürüttüm. Hat oturduktan sonra da her on görevde durup kaydı içe aldım.

## Bir dahaki sefere

1. İlk hafta, düzenekten önce en küçük uçtan uca deneme.
2. Ölçü, tabanda iyileşecek yer olan bir noktada seçilir. Yer yoksa model ya da görev değişir, deney
   koşmaz.
3. Analiz kodu sahte veriyle, veri toplanmadan önce koşar.
4. Kurallar tek sayfa: birincil ölçü, örneklem, analiz, durma kuralı, boş sonuçta ne yapılacağı.
5. Bilinen bir zayıflık sınırlama diye yazılıp geçilmez. Ya giderilir ya da iş durur.
6. Hat sabitlendikten sonra koşular toplu yapılır.
