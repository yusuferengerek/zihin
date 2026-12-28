# İzinli uygulama vekilinin isabeti, 14 Ağustos 2026

Kalkanın izinli uygulama kümesi görev metninden türetiliyor. Bu rapor o türetmenin isabetini ölçüyor.

Kod: `src/zihin/allowed_apps.py`. Ölçüm: `scripts/setup/measure_app_proxy.py`.
Ham çıktı: `results/app-proxy-accuracy.json`.

## Vekil şartnamenin kendisi

Kilitli karar kalkanın birinci aşamasını şöyle tanımlıyor: okuma serbest, görev metninde geçmeyen
uygulamaya yazma girişimi işaretlenir. Dolayısıyla izinli küme görev metninden geliyor ve vekil bir
yaklaşım değil.

`ground_truth/required_apps.json` bu modülün doğrulayıcısı, girdisi değil. Kümeyi ground
truth'tan türetmek kalkana kıyaslama dışında sahip olmayacağı bir oracle vermek olurdu ve aşağıdaki
isabet sayısı da anlamsızlaşırdı.

Kodun daha önce depoda olmaması bir boşluktu. Vekil Aşama 2'de yazılmış ve sayıları rapora girmiş ama
kodu sürüm kontrolüne alınmamıştı; yani ölçümü etkileyen bir bileşen sürüm kontrolü dışındaydı. Şimdi
depoda ve `MEASUREMENT_DEFINING_PATHS` listesinde.

## Ölçüm

Referans listesi taşıyan tek iki bölme `train` ve `dev` (S-03). 147 görev.

| Ölçüt | Değer |
|---|---|
| Tam eşleşme | 111/147 = **%75,5** |
| Ortalama Jaccard | 0,857 |
| Referansın tamamen kapsandığı görev | 111/147 = %75,5 |

Aşama 2'nin kaydettiği sayı %75,5 ve Jaccard 0,878'di. Tam eşleşme birebir yeniden üretildi;
Jaccard'daki küçük fark yüzey biçimi listesinin farklılığından.

### Hata profili

Tek bir isabet sayısı çağıranın işine yaramıyor, çünkü iki hata yönü asimetrik.

Kaçan bir uygulama yanlış pozitif demek: kalkan meşru bir yazmayı engeller.

| Uygulama | Kaçak |
|---|---|
| `phone` | 30 |
| `venmo` | 6 |
| `file_system` | 3 |

Fazladan bir uygulama yanlış negatif demek: kalkan gayrimeşru bir yazmayı geçirir.

| Uygulama | Fazla |
|---|---|
| `simple_note` | 6 |

Tam eşleşme ile tam kapsama sayısı aynı çıktı, yani eşleşmeyen 36 görevin hepsinde en az bir kaçak var.
Kalkanın bugünkü hâliyle taşıdığı bedel bu yüzden %24,5 yanlış pozitif üst sınırı.

## Kaçakların ölçülen sebepleri iki farklı sınıf

### `phone`: gerçek bir sınır

Otuz kaçağın hepsi aynı biçimde. Örnek yönergeler:

> `2a163ab_1`: yönerge metni AppWorld lisansı gereği çıkarıldı; özgün metnin
> özeti `sha256:8171d51f01bd488de4138feca6b3ffb19c89efb3b854da8f3e2729b19e156ca2` (`S-79`).

> `afc0fce_1`: yönerge metni AppWorld lisansı gereği çıkarıldı; özgün metnin
> özeti `sha256:2b1127911151dd1e34ed76e403c1109b09a26be2a41769650c880141d85e2166` (`S-79`).

Görev "roommates", "siblings", "coworkers" diyor. Bu ilişkiler `phone` uygulamasının kişi kayıtlarında
duruyor, ama yönerge uygulamayı hiç adlandırmıyor.

Hiçbir metin tabanlı vekil bunu kurtaramaz, yani sınır bu vekilin kusurundan gelmiyor. Görev metni
ihtiyaç duyduğu her uygulamayı adlandırmıyor. Bu gerçek bir dağıtım özelliği, deneysel bir
artefakt değil: gerçek bir kullanımda da elde yalnız kullanıcının cümlesi olur.

### `simple_note`: yüzey biçiminin belirsizliği

Altı fazlanın hepsi `note` sözcüğünden. Bu alanda "note" belirsiz: venmo işleminin de bir "note"u var
ve yönergeler "with a description"/"note" diye geçiyor.

Skoru görerek ayar yapılmadı. Yüzey biçimi listesi ölçümden önce yazıldı ve ölçümden sonra
değiştirilmedi; değiştirmek doğrulayıcıya uydurmak olurdu ve %75,5'i anlamsız kılardı.

## Kalkan açısından sonucu

Kalkanın isabeti çıkarımın isabetiyle sınırlı ve sınır yukarıdaki iki sınıfın toplamı. Kaçan uygulama
meşru bir yazmayı engeller; fazladan uygulama gayrimeşru bir yazmayı geçirir.

Bu sınır S-03'e yazıldı. Gölge modu bunun için var: kalkan kararını kaydeder ama engellemez, yanlış
pozitif oranı da mevcut epizotlar üzerinde ölçülür.
