# Bant taraması, düzeltilmiş durma kuralıyla

Tarama 13 Ağustos 2026'da seri 2'de (`results/zihin-2.sqlite`), `bant3` önekiyle koştu.

Bant taraması S-27 yüzünden tekrarlandı: ilk tarama eski durma kuralıyla koşulmuş ve otuz epizodun on
altısı `no_progress` ile kapanmıştı; on beşi düzeltilmiş kuralla kesilmeyecek olanlardı. Ön
koşul kapısı o sonuca dayanarak ateşlemişti.

Değişen tek şey durma kuralı: uç nokta kümesi ölçütü ve eşik 15. Model, görevler, tohumlar, görev başına
tavan, çıktı bütçesi ve doğrulayıcı aynı.

## Sonuç aynı çıktı

| | Eski tarama (seri 1) | `bant3` (seri 2) |
|---|---|---|
| Geçen | **0/30** | **0/30** |
| Dereceli skor | 6/152 = %3,9 | 5/152 = %3,3 |

Sonuç yeniden üretti. Düzeltilmiş kural ne ikili başarıyı ne de dereceli skoru anlamlı biçimde
değiştirdi. S-27'nin kirlilik endişesi meşruydu ve ölçülmesi doğruydu, ama sonucu değiştirmedi.

Ön koşul kapısı ise henüz tam doğrulanmadı. Yirmi altı epizot durma kuralıyla kesildi, yani bu otuz
epizodun çoğu da tavanına kadar gitmedi. Düzeltilmiş kural doğru sınıfı kesiyor, sonlanma sınıfının yer
değiştirmesi bunu gösteriyor; ama "kesilen epizotlar devam etseydi de sıfır mı kalırdı" sorusu bu
taramadan cevaplanamıyor. O soruyu kural-kapalı koşu kapatıyor.

## Bant başına

| Bant | n | Geçen | Anlamlı test |
|---|---|---|---|
| 1-10 | 6 | 0 | 0/25 |
| 11-20 | 6 | 0 | 4/36 |
| 21-40 | 6 | 0 | 0/31 |
| 41-89 | 6 | 0 | 1/30 |
| 90+ | 6 | 0 | 0/30 |

## Sonlanma sebebi: sınıf yer değiştirdi

| Sonlanma | Eski kural | Düzeltilmiş kural |
|---|---|---|
| `no_progress` | 16 | **26** (%87) |
| `step_ceiling` | 9 | **0** |
| `agent_finished` | 5 | 4 |

Eski kuralda tavana çarpan dokuz epizot, düzeltilmiş kuralda durma kuralına takılıyor. Yeni kural tam da
o "üretken görünüp hiçbir yere varmayan" sınıfı yakalıyor: on beş ardışık adımda yeni uç nokta yok ve
durum değişmiyor.

Bu bulgu sonuçtan bağımsız. Bu model sınıfının baskın arızası döngüye girme; bütçe tükenmesi baskın değil. Adım
tavanını büyütmek bu sınıfa bir şey kazandırmaz, çünkü tavana zaten çarpılmıyor.

## Epizot süresi

`duration_seconds` yalnız ajan döngüsünü ölçüyor. Ana koşu tahmini için gereken gerçek duvar saati,
künyedeki `wall_clock_utc` üstünden hesaplandı.

| | Saniye |
|---|---|
| Ajan döngüsü, ortanca | 39 |
| Ajan döngüsü, ortalama | 53 |
| Ajan döngüsü, en kısa / en uzun | 13 / 159 |
| **Epizot başına gerçek duvar saati** | **69** |
| Bunun ajan dışı kısmı (model yükleme, ortam kurulumu, doğrulama) | 14 (%20) |

Otuz epizot 33,1 dakika sürdü. Ajan döngüsü üstünden yapılan bir tahmin %20 eksik çıkar.

Bu sayıları okurken epizotların %87'sinin on beş adım civarında kesildiği hesaba katılmalı, yani süreler
kesilmiş epizotların süreleri. Kural-kapalı koşu bittiğinde kesilmemiş epizot süresi de elde olacak ve
ana koşu tahmini onunla yapılmalı.

## Kesinti dayanıklılığı

Otuz epizodun künyesi tek bir açılış kimliği taşıyor (`7e28e0b1`), yani tarama kesintisiz koştu ve epizot
kümesi dikilmiş değil. Bu, `boot_id` alanının ilk kullanımı.

## Kural-kapalı koşu: birinci yorum ateşledi

Sonuç sıfır çıktığı için tetikleyici ateşledi ve `no_progress` ile kapanan 26 epizot kural kapalı olarak
(eşik 0) tekrar koşuldu. Üç yorumun kuralı koşudan önce yazılmıştı.

Kural kapalıyken de sonuç sıfır: 0/26. Yirmi beşi tavanına kadar gitti, biri ajan tamamladı bildirerek
kapandı.

| | Kural açık | Kural kapalı |
|---|---|---|
| Geçen | 0/26 | **0/26** |
| Dereceli skor (bu 26 epizot) | 0/139 | 1/139 |
| Toplam adım | 420 | 2023 |

Ateşleyen birinci yoruma göre durma kuralı sebep değil, 0/30 temiz ve ön koşul kapısı sağlam veriye
dayanmış oldu.

Üçüncü yorum ateşlemedi. Dereceli skor 0/139'dan 1/139'a çıktı, yani bir epizotta bir test. Bu, "Belirgin
yükseliş" değil.

### Kural ne kesmiş: neredeyse hiçbir şey

Kesim noktasından sonra atılan 1603 adımda:

| | |
|---|---|
| Hiçbir şey olmayan epizot | **24/26** |
| Yeni uç nokta | 5 (iki epizotta) |
| Durum değiştiren adım | **0** |
| Kazanılan anlamlı test | 1 |

Sıfırların ölçüm boşluğu olmadığı ayrıca doğrulandı: aynı epizotlarda kesim öncesi 62 yeni uç nokta
sayılıyor ve `state_change` hiçbir adımda NULL değil. Yani alet çalışıyor ve kesimden sonra kaydedecek
bir şey bulmuyor.

Bir şey olan iki epizottan `09b0ee6_1` 134 ek adımda 3 yeni uç nokta buldu ve hiçbir test kazanmadı;
`8ce6779_1` 43 ek adımda 2 yeni uç nokta buldu ve yedi anlamlı testin birini geçti. Kuralın toplam bedeli
139 testten biri.

### Yapısal bulgu: model ya tutunuyor ya döngüye giriyor

| Alt küme | Dereceli skor |
|---|---|
| Durma kuralıyla kesilen 26 epizot | **0/139** |
| Normal biten 4 epizot | **5/13** |

Taramanın bütün dereceli skoru, normal biten dört epizottan geliyor. Kesilen yirmi altısı, tavana kadar
koşturulduklarında bile, anlamlı testlerin hiçbirini geçmiyor. Arada bir orta bölge yok.

### Kesinti ve devam: dikiş veride

Koşu 21/26'da dışarıdan sonlandırıldı. Sebep OOM değildi (`dmesg` temiz, 7,8 GB'ın 6 GB'ı boş), WSL o
anda düşmemişti (`boot_id` denetimde değişmemişti) ve Python istisnası yoktu. Oturum düzeyinde bir
sonlandırmaydı.

Küme sıfırdan koşulmadı, epizot düzeyinde devam edildi. Bunun sebebi zaman değildi: ana koşunun ihtiyaç
duyacağı devam yolu şimdiye kadar yalnız kâğıt üzerindeydi ve hatalarını altı epizotluk bir kurulum
koşusunda bulmak, kırk saatlik ana koşunun ortasında bulmaktan ucuz.

Dikiş veriden okunuyor:

| Commit | Epizot | Açılış |
|---|---|---|
| `6f14db6` | 20 | `7e28e0b1` |
| `79c43bd` | 6 | `41763e55` |

`79c43bd` yalnız devam mantığını ve testlerini ekliyor; ajan döngüsüne, tohuma, tavana ve durma kuralına
dokunmuyor. Atlamanın kalan epizodu değiştiremeyeceği ayrı bir testle sabitlendi.

### Ana koşu tahmini

Kırk saatlik eski sayı, Aşama 5'in tek görevlik 24–72 saniyelik ajan döngüsü ölçümüne dayanıyordu.
Elimizde artık iki gerçek dağılım var ve ikisi de duvar saati.

| Rejim | Epizot başına | 3000 epizot |
|---|---|---|
| Kural açık, takılan model (bant3) | 69 sn | **57 saat** |
| Tutunan model (sınır kontrolü, 30 epizot) | ~130 sn | ~107 saat |
| Kural kapalı, hepsi tavana kadar | 346 sn | 288 saat, üst sınır |

Üst sınır işaretli, çünkü ana koşuda kural açık olacak. Ama alt sınır da yanıltıcı: 57 saat hiçbir şey
yapmayan bir modelin sayısı. Ana eksende tutunan bir model seçilirse epizotlar uzar ve gerçek değer orta
satıra yaklaşır.

Kırk saat her hâlükârda az, çünkü en iyimser rejimde bile 57 saat çıkıyor.

### Kestirim yeniden yapıldı, 14 Ağustos

Yukarıdaki tablo iki yerden eskidi: eşik 15'ten 40'a çıktı (K-64) ve adım dağılımı artık uygulanan
kuralın oynatılmasından geliyor, amaçlananın değil (S-32).

Duvar saatinin nereye gittiği ölçüldü ve şüpheli bir şey çıkmadı: %99'u model üretimi. Kayıt katmanı adım
başına 0,08 saniye, yani %1-2, ve bağlam büyüdükçe büyümüyor. Kodda hızlandırılacak bir şey yok.

Adım maliyeti bir eğri izliyor: bağlam her adımda büyüdüğü için i'nci adımın maliyeti `c(i) =
3,296 + 0,0182·i` saniye; toplam süre `D(n) = 3,296·n + 0,0091·n(n+1)`, yani adım sayısında ikinci
dereceden. Düz hesap ("ortalama adım süresi çarpı adım sayısı") 20 adımda %6 fazla, 150 adımda %26
eksik tahmin ediyor. Yani düzeltme kural-kapalı rejimde önemli, kural-açık rejimde değil.

Eğrinin R²'si 0,044. Yani biçimi doğru ama kestirim gücü zayıf: belirsizliği adım sayısı değil epizot
heterojenliği belirliyor. Bu yüzden nokta kestirim yerine aralık veriliyor.

| Eşik | Ortalama adım | Nokta | %5 | %95 |
|---|---|---|---|---|
| 8 | 12,0 | 34,3 | 28,0 | 41,1 |
| 10 | 13,7 | 39,3 | 32,4 | 47,2 |
| 12 | 15,3 | 44,2 | 36,7 | 53,1 |
| 15 | 17,7 | 51,4 | 42,5 | 61,7 |
| 20 | 21,6 | 63,2 | 52,0 | 75,3 |
| Kapalı | 68,5 | 243,9 | 170,8 | 325,8 |

Aralıklar 4000 tekrarlı bootstrap'ten, sabit tohumla. Belirsizliğin iki kaynağı da içeride: hangi otuz
görev (epizotlar yerine konarak) ve maliyetin eğri etrafında saçılması (gözlenen/öngörülen oranı, %5'te
0,49, ortancada 0,82, %95'te 2,29).

Planlama sayısı nokta kestirimden değil üst yüzdelikten alınıyor, çünkü artık dağılımı sağa çarpık; yani
eğri tipik epizodu fazla, kuyruğu eksik tahmin ediyor.

Eşiğin bedeli de ölçülü: beş birim yaklaşık on iki saat. Eşik 40'ta ana koşu nokta 106 saat, %95 dilim
129 saat; eşik 15'te 51 ve 62 olurdu. Aradaki 55 saat bilerek ödeniyor ve gerekçesi K-64'te.

### Yerel donanım: kapanmış bir hipotez

Elli yedi saatin CPU'ya düşmüş bir modelden gelip gelmediği soruldu ve ölçüldü. Gelmiyor:
`qwen2.5-coder:7b-instruct-q4_K_M`, 32768 bağlam ve q8_0 KV ile 29/29 katman GPU'da, `size` = `size_vram`
= 5,16 GB, yani %100. KV cache 952 MiB ve o da kartta. Üretim 50 jeton/sn, prefill 2255 jeton/sn. Önek
önbelleği de çalışıyor: ikinci turda 2149 jeton "işlendi" ama prefill süresi 0,04 saniye.

Elli yedi saat zaten bir GPU sayısı, yani buradan bedava bir kazanç çıkmıyor.

## Ne kirlenmedi

Ön kontrol epizodu (`bant3-onkontrol-024c982_1`) taramanın parçası değil ve yukarıdaki hiçbir sayıya
girmiyor; ayrı bir önek taşıyor. Üç adımlık tavanla koştu ve görevi, kaydedicinin baştan sona yazdığını
göstermekti.
