# Mimari

## İki güven bölgesi

Host güvenilir ve kalıcı. Politika modeli, kayıt defteri, getirici, derleyici ve kalkan burada koşuyor.

Sandbox güvenilmez ve her epizotta yeniden yaratılıyor. Salt okunur kökü olan, kök yetkisiz bir
konteyner; politikası ağ ad alanı düzeyinde (yalnız loopback üzerinde sabit uygulama portları). Bellek,
süreç, süre ve disk bakımından sınırlı, imaj sürüm damgasıyla sabit.

Ayrımın sebebi tehdit modelinde: `04-threat-model.tr.md`.

## Yedi bileşen

### Politika

Politika sıradaki araç çağrısını üretir. Mimarideki tek değiştirilebilir slot budur. Koşullar arasında
değişen tek şey buraya giren bağlam; bileşenin kendisi değişmiyor.

### Getirici

Getirici göreve bakıp beceri ve hata kartı çıkarır. Sembolik eşleşme kullanıyor, anlamsal gömme
kullanmıyor.

Gömmenin reddedilme sebebi tasarımın parçası: gömme çalışma zamanına yeni bir kiralık bileşen ve yeni
bir karıştırıcı ekliyor. Kazancın ne kadarının mekanizmadan, ne kadarının gömme modelinden geldiği
ayrılamaz hâle gelirdi. Bu bir sınırlama olarak `09-limitations.tr.md` içinde yazılı.

### Kalkan

Kalkan, eylemi yürütülmeden önce süzen bir yüklem. Beş koşulun hepsinde açık.

Statik argümanlı çağrılar beceri başlamadan denetleniyor, dinamik argümanlılar kendi yürütülmelerinden
hemen önce. Atomiklik yalnız model çağrısı düzeyinde bir özellik; denetim düzeyinde atomiklik yok.

### Sandbox

Sandbox çağrıyı yalıtılmış ortamda yürütür.

### Doğrulayıcı

Doğrulayıcı sonucu geçti veya kaldı bilgisine indirir. Kıyaslamadan geliyor, proje içinde yazılmıyor.
Kendi doğrulayıcımızı yazsaydık ölçtüğümüz şey kendi tanımımız olurdu.

### Kayıt defteri

Kayıt defteri her gözlem ve eylemi sırayla yazar. Yalnızca ekleme yapılır ve tek gerçek kaynağıdır.

### Derleyici

Derleyici beceri kütüphanesini ve hata indeksini üretir. Çevrimdışı ve belirlenimci, model kullanmıyor.
Derleyicinin içine bir model konsaydı ölçtüğümüz kazancın bir kısmı o modele ait olurdu.

## Kayıt ve projeksiyon ayrımı

Beceri kütüphanesi ve hata indeksi türetilmiş projeksiyon. Silinip kayıttan yeniden hesaplanabilirler.

Ayrımın testi şu soru: bu tabloyu silsem kayıttan geri getirebilir miyim.

Ham parametreler bu yüzden tam hâliyle saklanıyor, özet değeriyle saklanmıyor. Normalizasyon kuralı
değişecek ve projeksiyonun kayıttan yeniden hesaplanabilmesi gerekiyor.

## Bağlam yönetimi

Montajcı saf bir fonksiyon ve beş bölüm taşıyor.

Sabit blok hiç düşmüyor. İçinde sistem yönergesi, görev metni, kimlik bilgisi ve getirilen kartlar var.

Baş ve kuyruk turları korunuyor. Yalnız ortadaki turlar boşaltılıyor ve yerine işaret konuyor. Boşaltma
toptan: bütçenin dörtte biri kadar yer bir kerede açılıyor.

Uzun araç çıktıları bağlama girerken kesiliyor, taşma anı beklenmiyor.

### Kasten basit tutulan politika

Bağlam politikasında alaka puanı, özet ve model yok.

Sebebi ölçüm: akıllı bir bağlam politikası kendi başına bir mekanizma olur ve becerilere atfedilen
kazancın bir kısmını o yapar.

### Ölçülmüş sayılar

Adım başına yaklaşık 5958 girdi tokenı var (Aşama 2). Bu sayı birikmiş geçmişi de içeriyor, yani sabit
bloğun kendisi değil.

Sabit blok ayrı ölçüldü (`results/context-cost.json`, ölçüm üretim yolunda doğrulandı):

| | Jeton, medyan | 32K pencerenin payı |
|---|---|---|
| Sabit blok, kartsız | 3172–3185 | %9,7 |
| Kart bloğu, k=5+5 | 125–264 | %0,4–0,8 |
| İkisi birlikte | 3296–3447 | %10,1–10,5 |

Yani sabit blok pencerenin onda biri, kartlarla birlikte yine onda biri. Buradaki cümle önceden "beşte
biri, kartlarla dörtte biri" diyordu ve ölçülmemişti; düzeltmesi S-46, kararı K-88.

Bağlayıcı sınır bu pencere değil. Referans iskele bağlamı karakterle kesiyor ve 50000 karakter ölçülen
içerikte 12799 jeton, pencerenin %39'u (S-47). Yani 32K'nın içinde etkin bağlam 13K civarı ve
pencere hiç dolmuyor.

Montajcının bütçesi bu yüzden bağlayıcı birim olan karakterle yazılıyor (K-90). Jetonla yazılan bir
bütçe pencerenin %61'ini hâlâ var sayardı. Tavanın değeri `config/recording.yaml` içinde ve künyeye
yazılıyor, çünkü değişmesi etkin bağlamı değiştiriyor. Ölçüme göre kayıtlı 105 epizodun 31'i tavanı
geçti.

### Bilinen çakışma

Referans iskelenin kendi bağlam kesme mantığı var ve eski gözlemleri bir yer tutucuyla değiştiriyor.
Bizim montajcımız devreye girdiğinde ikisi çakışacak. Şimdi dokunulmuyor; risk `09-limitations.tr.md`
S-07 altında ve karar `08-decisions.tr.md` K-26'da.
