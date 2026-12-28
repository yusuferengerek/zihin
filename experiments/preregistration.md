# Ön kayıt

Bu belgenin yazımı 28 Aralık 2026'da, deneyin sonucu okunduktan sonra düzeltildi. İçeriği değişmedi.
Özgün metin arşivin `86a65a279f37a222275867720d92085a9a7ef795` commit'inde (`K-244`, `S-103`).

Bu belge, sonuç görülmeden yazılan beklentileri ve yorum kurallarını tutuyor. Amacı, sonucu görüp
yorumu ona uydurmayı imkânsız kılmak.

Her kayıt tarih ve commit taşıyor. Sonuç geldikten sonra kayda dokunulmuyor; sonuçla karşılaştırma
ayrı bir bölümde yapılıyor.

Belge iki katmanlı. Birinci bölüm deneyin kendi ön kaydı: hipotez, hücre, estimand, koşullar,
kapılar, terk kriterleri. İkinci bölüm kurulum fazının madde kayıtları; her mekanizma maddesi
koşmadan önce ne beklendiğini ve sonradan ne çıktığını yazıyor. Birinci bölüm bağlayıcı sözleşme,
ikinci bölüm tarihsel kayıt.

---

# Bölüm A: Deneyin ön kaydı

Bu bölüm, kurulum fazının sekiz maddesi bittiğinde ve henüz hiçbir mekanizma koşusu yapılmadan
yazıldı. O sırada ön koşul kapısı bir kez ateşlemişti ve model ailesi yeniden seçiliyordu; bu ön kayıt,
ailenin yeniden seçilmesinden sonraki koşuyu bağlıyor.

Donmamış tek alan §A.9'daki ayar bütçesinin sayısı. O sayı konmadan bu belge tam anlamıyla donmuş
sayılmıyor; sebebi §A.9'da yazılı.

## A.1 Hipotez ve iki araştırma sorusu

Hipotez şu: derlenmiş beceriler ve açık bir başarısızlık indeksi, ayrılmış görevlerde çözüm için
gereken model çağrısı sayısını düşürür.

Birinci soru onaylayıcı: derlenmiş beceriler ve açık bir başarısızlık indeksi, ayrılmış görevlerde
çözüm için gereken model çağrısı sayısını düşürüyor mu?

İkinci soru keşifsel: incelenen model boyutları içinde bu etki sistematik olarak ortadan kalkıyor
mu?

İkincisi keşifsel, çünkü ölçek ekseni üç noktadan oluşuyor ve üç nokta bir eğrinin şeklini
onaylayıcı olarak belirlemeye yetmiyor. Bu soru birinciye bağlı: ölçek ekseninin en az iki
noktası ön koşul kapısını geçmezse ikinci soru ölçülemez hâle geliyor.

İki şeyi sormuyoruz. Birincisi başarı oranının artıp artmadığı; birincil metrik çözüme giden yolun
uzunluğu, başarı değil. İkincisi mekanizmaların modeli daha "akıllı" yapıp yapmadığı; model sabit,
değişen şey bağlama giren bilgi.

## A.2 Birincil hücrenin tanımı

Tek bir hücre var ve tanımı ölçümden önce kapalı:

| Boyut | Değer |
|---|---|
| Karşılaştırma | mekanizmalar açık (`skills_failures`) ile taban |
| Metrik | görev başına **model çağrısı** |
| Model | ana eksenin **en büyük yerel noktası** |
| Görev kümesi | **görülmemiş** alt küme (ezberleme kapısının bölmesi) |
| Yön | iki taraflı |

En büyük nokta, hipotez için en zor durum olduğu için seçiliyor: model büyüdükçe biriken deneyimin
katkısının azalması bekleniyor.

Geri kalan her şey keşifsel: diğer modeller, diğer bölme, diğer koşul çiftleri, iki kontrol
noktası, bütün ikincil metrikler. Bu belge, keşifsel bir sonucun onaylayıcı gibi sunulmasını
engellemek için var.

### Ek, 25 Eylül 2026: birincil hücrenin modeli (KEŞİFSEL SEÇİM, onaylayıcı hüküm)

Yukarıdaki tablo değişmedi; "ana eksenin **en büyük yerel noktası**" satırı silinmiyor. Bu ek, o
satırın bugün adlandıramadığı modeli adlandırıyor ve "yerel" şartının neden artık karşılanmadığını
yazıyor.

İlan edilen birincil hücre modeli `qwen2.5-coder:32b-instruct-q4_K_M`. Sunum Ollama, kendi `q4_K_M`
dosyamız, 32K bağlam, `q8_0` KV, A100 (kurulum protokolü §16.2 ve §18.2).

"Yerel" şartı, ana eksenin 2. şartından geliyordu (`05-experiment-design.tr.md`): her nokta
`q4_K_M`, 32K bağlam ve `q8_0` KV altında 8 GB'a sığacaktı, yani projenin kendi makinesinde
koşacaktı. Bu kısıt karar kaydında ayrı bir madde olarak hiç yazılmamıştı (A-06, `K-133`). Ölçüme
dokunan kısmı sunumun bizde olması: kuantalama, bağlam ve KV bizim seçtiğimiz değerler ve künye
onları okuyor.

Şartın artık karşılanamamasının sebepleri:

1. Yerel üç nokta eksende sıfır verdi ve üçü de tavan sınırlı (A.6, A.11'in ekleri).
2. `S-14` pilottan önce aşağı daralmaya izin vermişti: en küçük nokta tabana yapışırsa eksen 3B ve
   7B'ye iner. Yukarı yol aynı kayıtta donanım yüzünden açıkça kapalıydı: "14B 8 GB'a sığmadığı
   için yukarı doğru telafi yok". Colab'ın GPU'su o engeli kaldırdı. Yani yukarı uzatma `S-14`
   tarafından önceden yetkilendirilmemişti; sonradan alınmış bir karar ve yerel kilit 20 Ağustos
   2026'da kullanıcının açık onayıyla açıldı (`K-133`'ün 25 Eylül ekleri).
3. 32B, eksenin tavanı bağlamayan tek noktası: `b32c`'de tavana çarpma %6,7; eylem tabakasında
   7/25 = 0,280 (`results/stratum-rates.json`).
4. Kütüphane ve indeks 32B'nin kendi `train` epizotlarından madenlendi (`v0-gap2-sup3-0c3f4ac`,
   `v0-sup1-0c3f4ac`; `K-159`, `K-164`). Korpus kuralı kütüphaneyi modele bağlıyor: başka bir
   noktada birincil hücre başka bir modelin deneyimini sınardı.

Aile ve kuantalama kilidi (beşi de `qwen2.5-coder`, beşi de `q4_K_M`) ile sunumun bizde olması
korunuyor. "En büyük" gerekçesi de korunuyor: 32B eksenin en büyük noktası, yani hipotez için en zor
durum hâlâ bu hücre. Bırakılanlar 8 GB şartı ve kendi donanımımız.

Bu seçim `01-problem-definition.tr.md` ile gerilim içinde ve bir bedeli kabul ediyor. O belge daha
pahalı donanımı ve dışa bağımlılığı kabul edilmeyen bedeller sayıyor, çünkü ölçülmek istenen kazanç
modelin büyümesinden bağımsız bir kazanç. Birincil hücreyi kiralık bir A100'e taşımak bu iki bedeli
bu hücrede kabul etmek demek: hesap kiralık ve koşu Colab'a bağımlı. Hipotezin sorusu değişmiyor;
model sabit, değişen şey bağlama giren bilgi. Ama o sorunun sorulduğu donanım projenin kendi koşulu
olmaktan çıktı ve bu burada yazılı.

Keşifsel etiket yalnız seçime bağlı; `Y-1` onaylayıcı kalıyor. Nokta sıfırlar görüldükten sonra
seçildi, yani seçim veri güdümlü ve öyle etiketleniyor. Ama seçimin gördüğü veri yalnız taban
koşuluydu ve bu ölçüldü: kayıtta 32B etiketli her epizot `baseline`
(`qwen2.5-coder:32b-instruct-q4_K_M` 238, OpenRouter'daki 32B 27) ve kartlı tek bir 32B epizodu yok.
Seçim ön koşul kapısının verisine baktı, mekanizmanın etkisine bakmadı; mekanizmanın bu modeldeki
sonucu henüz hiç görülmedi. Bu yüzden `Y-1`'in hükmü onaylayıcı kalıyor. Keşifsel olan, sorunun
hangi modelde sorulduğu.

A.11'in 25 Ağustos eki değişmiyor: 32B'nin ölçek eksenindeki yeri, ikinci soru için, keşifsel. Bu ek
birinci sorunun hücresini adlandırıyor, ikinci sorununkini adlandırmıyor.

Güç bakımından bu ek `S-68`'i çözmüyor: 0,280 türetilen eşiğin altında.

Ortam: A100 Ampere 8.0; eksenin diğer noktaları Ada 8.9 kartlarda ölçüldü (`S-61`).

### Ek, 1 Aralık 2026: dilim 2'nin son 34 epizodu ilan edilmeyen bir kartta koştu (KOŞUDAN SONRA, DİLİMİN SONUCU OKUNMADAN)

İlana göre birincil hücre A100'de koşacaktı. Yukarıdaki 25 Eylül ekinin ilanı ("A100 (kurulum
protokolü §16.2 ve §18.2)") ve "Ortam" paragrafı ("A100 Ampere 8.0") bunu söylüyor. Faz 1'in şartlar
tablosunun `runtime` alanı da A100 diyor (kurulum protokolü §19.6). Bu ek o üç yeri değiştirmiyor.

Dilim 2'nin ikinci oturumu ise Colab'ın G4 çalışma zamanında koştu. Ortam ölçümü
`20261201T070118Z-b7f52387` kartı ve sunucuyu şöyle ölçtü:
- NVIDIA RTX PRO 6000 Blackwell Server Edition, 97887 MiB, sürücü 580.82.07,
- 65 katmanın 65'i GPU'da, model tamamen VRAM'de,
- flash attention etkin, KV önbelleği etkin olarak `q8_0`, 4352,0 MiB,
- yükleme medyanı 2,55 s,
- karşılaştırılabilirlik COMPARABLE.

COMPARABLE yalnız ölçülen üç şeyin kilitli yapılandırmayla aynı olduğunu söylüyor: katman
yerleşimi, flash attention ve KV tipi. Kartın nesli bu üçünden biri değil (`S-61`).

Sebebi şu: 1 Aralık 2026'da İstanbul saatiyle 02:10 ile 09:50 arasında A100 istendi. On bir istek
bir L4 ya da T4 verdi, on ikincisi hiçbir GPU arka ucunun boş olmadığını söyledi. Sahip G4'ü
seçti. İstekler sahibin gözlemi, hiçbir dosya onları kaydetmiyor. G4 oturumunun önyüklemesi 09:49'da
bitti (`results/colab-bootstrap.json`).

Etkilenen epizotlar, sürücü oturumu `20261201T070244Z-b7f52387`'nin yazdığı 34 epizot, yani
`experiment_episodes`'ta `session_id`'si bu oturum olan satırlar. Bunlar dilim 2'nin kalan hücreleri:
`83a7951_3`'ün yedi hücresi ve dilimin son üç görevinin 27 hücresi (`K-220`). Künyelerindeki açılış
kimliği `b7f52387-fe5d-446d-bdc6-57f74864dc60`. Kart bir epizoda bu kimlikten, ortam ölçümüyle
bağlanıyor (`zihin.colab_environment.for_session`), çünkü künyede GPU alanı yok (`S-87`). Faz 1'in
öteki 146 epizodu ölçümü A100 olan açılışlarda koştu. Hücreleri iki karta bölünen tek görev
`83a7951_3`. Oturumun ön kontrol epizodu (`dnyk-onkontrol5`) da G4'te koştu ve deneyin sayılarının
dışında.

Bu ek koşudan sonra, 1 Aralık 2026'da, dilimin hiçbir sonucu koşula, tohuma ya da göreve göre
okunmadan yazıldı. O anda kısmi okuma ekinin izin verdiği üç öge görüldü: biten görev sayısı, yazılan
epizot sayısı, bütün koşullar birlikte ortalama süre. Bunun ötesinde görülenler A.7'nin dilim 2 içe
alımından sonra yazılan ekinde listelenir. Süre kuralı metni bu listeye bakılmadan yazıldı.

Birincil metrik karta bağlı değil, süre bağlı. Birincil metrik görev başına model çağrısı (A.2, A.5)
ve kartın hızı bu sayıyı değiştirmiyor. Bir epizot adım tavanında, durma kuralında ya da ajanın
görevi bitirmesiyle bitiyor; model tarafında epizodu duvar saatine bağlayan bir sınır yok: ajanın
model istemcisi zaman aşımına uğrayan bir isteği aynı istekle yeniden gönderiyor. Duvar saati
süresi ise karta bağlı. Ön kayıt süreyi bir metrik saymıyor (A.5). Yayım özeti artık ortalama süre
basmıyor (`K-229`); duvar saati süresinin kalan kullanım yeri süre kestirimidir (`S-88`) ve kayıttaki
süreler iki kartın epizotlarını karıştırıyor. (Cümle, daraltma sonrası düzeltildi; `K-230`.)

Ölçülmeyenler:
- Kartın hesabı örneklenen jetonları değiştirebilir. Aynı istek Ampere ve Blackwell'de farklı
  çekirdeklere düşebilir ve kayan nokta farkı 0,2 sıcaklık ve sabit tohumla bile başka bir jeton
  seçtirebilir. O zaman yörünge ve çağrı sayısı da değişir. Bu yol kartın hesabına bağlı, hızına
  bağlı değil; aynı epizot iki kartta koşturulmadı.
- AppWorld'ün kod yürütme sınırı (varsayılan 100 s) makinenin CPU'suna bağlı, GPU'ya bağlı değil. G4
  makinesinin CPU'su ortam ölçümünde yok.

Süre kuralı (SAHİBİN KARARI, 1 Aralık 2026) aşağıdaki beş maddedir. Sahip bu kuralı 1 Aralık 2026'da
kabul etti. Kural o tarihten itibaren yürürlüktedir; ilan edilmiş kuraldır, öneri değildir. Metin 3
Aralık 2026'da yazıldı.
1. Duvar saati süresini kullanan her analiz kartı bir tabaka olarak taşıyor. Kart epizoda açılış
   kimliğinden ortam ölçümüyle bağlanıyor.
2. Koşullar arasında bir süre karşılaştırması yalnız aynı kartta koşmuş epizotlar arasında yapılıyor.
   Hücreleri iki karta bölünmüş bir görev, bugün `83a7951_3`, görev içi süre karşılaştırmasından
   çıkıyor.
3. Kartlar arasında havuzlanmış bir süre keşifsel etiketleniyor ve kart başına sürelerle yan yana
   veriliyor.
4. Model çağrısı ve sayılan öteki metrikler bu kurala bağlı değil, ama her analiz kartı bir sütun
   olarak taşıyor.
5. Birincil metrik için duyarlılık analizi: görev başına model çağrısının birincil analizi iki kez
   raporlanır, bir kez kapsanan bütün görevler üzerinde ve bir kez `83a7951_3` hariç tutulmuş olarak.
   Bütün görevler üzerindeki rakam başlık rakamıdır; hariç tutma onun yerine geçmez, yanında
   duyarlılık analizi olarak verilir. İkinci rakamın gerekçesi, `83a7951_3`'ün hücreleri iki karta
   bölünmüş olan tek görev olması ve bir kartın hesabının örneklenen jetonlar üzerindeki etkisinin
   ölçülmemiş olmasıdır; bu yüzden o tek görevin görev içi farkı, öteki görevlerin taşımadığı bir
   kart farkı taşır. İki rakam farklı okumalara yol açıyorsa fark kendisi bir sonuçtur; tercihle
   çözülmez, raporlanır. Bu madde, dilim 2'nin hiçbir sonucu koşula, tohuma ya da göreve göre
   okunmadan önce yazıldı; bunun yerine okunanların tam listesi için A.7'nin dilim 2 içe alımından
   sonra yazılan ekindeki kayda bakılır.

Bu ek taksonomide ayar bütçesine (A.9) girmiyor: hiçbir kod, eşik ya da şart değişmedi. Kayıtları
`K-226`, `K-227` ve `S-97`.

### Ek, 4 Aralık 2026: faz 1'in geri kalanında çalışma zamanı seçimi G4 (KOŞUDAN ÖNCE, ETKİLENEN EPİZOTLAR KOŞMADAN)

**Tarih düzeltmesi, 13 Aralık 2026.** Başlık ilk olarak 1 Aralık 2026 diye tarihlendi. Eki depoya
getiren commit `697e2bc`, tarihi 4 Aralık 2026 19:12 +0300. Sahip kararı 1 Aralık 2026'da verildi,
metin 3 Aralık 2026'da yazıldı; depodaki commit'in tarihi git kaydının gösterdiğidir. Ek, etkilenen
epizotlar koşmadan önce yazıldı, bu yüzden «KOŞUDAN ÖNCE» etiketi geçerlidir.

Etkilenen epizotlar koşmadan önce, 1 Aralık 2026'da, sahip şuna karar verdi: faz 1'in geri kalanı için
Colab çalışma zamanı seçimi G4'tür. Bu ilanın metni 3 Aralık 2026'da yazıldı. O seçim 1 Aralık 2026'da
bir oturumda NVIDIA RTX PRO 6000 Blackwell Server Edition (97887 MiB) ölçülen bir makine verdi. Bu kart
bir oturumun kanıtıdır, gelecek oturumların kartı değildir. Bir oturumun kartı yalnız o
oturumun ortam ölçümünden okunur, defterin çalışma zamanı ayarından okunmaz (`S-87`).

Kararın gerekçesi, 1 Aralık sapma ekinin kaydettiği bulunabilirlik. Karar verilirken hiçbir dilimin
sonucu koşula, tohuma ya da göreve göre okunmadı.

Faz 1'de kartlar şöyle dağılıyor: ilk on altı görev ölçümü A100 olan oturumlarda koştu;
`83a7951_3`'ün yedi hücresi ve dilim 2'nin son üç görevinin yirmi yedi hücresi G4'te koştu. Dilim
3'ten itibaren her görevin bütün hücreleri tek bir çalışma zamanı seçiminde koşacak. Hücreleri iki
karta bölünmüş tek görev `83a7951_3` olarak kalıyor.

Bu karardan sonra çalışma zamanı seçimi büyük ölçüde dilimle ve dolayısıyla görevle karışıyor: dilim 1
ve 2 çoğunlukla A100, dilim 3 ve sonrası G4. Birincil karşılaştırmayı bu karışmadan görev içi
eşleştirilmiş tasarım koruyor: her görevin koşulları birbiriyle karşılaştırılıyor ve dilim 3'ten
itibaren aynı seçim altında. Görevler, dilimler veya fazlar arası karşılaştırmalar bu korumayı
taşımıyor ve kart farkını yanlarında götürüyor. Süre kuralının beşinci maddesindeki duyarlılık analizi,
görev içi korumayı tamamlamadığı tek yerdir (`83a7951_3`).

Geri dönüş kuralı şudur: gelecek bir oturumda G4 tahsis edilemezse oturum başlamaz; yeni bir ilan
yazılmadan başka bir kartta epizot koşulmaz.

Kurulum protokolü §19.6'daki şartlar tablosunun `runtime` satırı bu ekten itibaren G4; denetimler ve
defter seçim satırı bu satırla karşılaştırılır.

### Ayar bütçesi (A.9)

Bu değişiklik ayar bütçesine girmiyor ve hiçbir revizyon numarası tüketmiyor.

Bütçenin sayısı sıfır ve ayar sınıfı kapalı (ön kayıt A.9'un 25 Eylül eki). Değişiklik, ölçülen bir
niceliğe veriye bakılarak hedeflenmedi: A100'nin tahsis edilmemesi ve G4'ün seçilmesi bir bulunabilirlik
kararıdır, parametre ayarı değildir. Sıfırlanan parametrelerden hiçbiri değişmiyor; yalnız ilan edilen
çalışma zamanı seçimi ve onu okuyan denetim satırları güncelleniyor. Taksonomide bu, ölçümü tanımlayan
bir yolu değiştirmeyen tesisat ve ilan sınıfına yakın durur; ayar sınıfına girmez.

Kayıtları `K-228`.

Güncel seçim 12 Aralık 2026 tarihlidir: G4 ile sınırlı seçim ve geri dönüş kuralı sonradan
kaldırıldı
(`K-231`). Yukarıdaki ifadeler bu ekin 4 Aralık 2026 başlığı altındaki metin olarak durur; sahip kararı
1 Aralık 2026'daydı. Güncel seçim `### Ek, 12 Aralık 2026: faz 1'in geri kalanında çalışma
zamanı seçimi A100 veya G4 (KOŞUDAN ÖNCE, ETKİLENEN EPİZOTLAR KOŞMADAN)` ekinde ve `K-231` kaydında ilan
edilir.

### Ek, 12 Aralık 2026: faz 1'in geri kalanında çalışma zamanı seçimi A100 veya G4 (KOŞUDAN ÖNCE, ETKİLENEN EPİZOTLAR KOŞMADAN)

Etkilenen epizotlar koşmadan önce, 12 Aralık 2026'da, sahip şuna karar verdi: faz 1 oturumu Colab A100
ya da Colab G4 çalışma zamanında koşar, Colab hangisini tahsis ederse. Bu ilanın metni 12 Aralık 2026'da
yazıldı. Bir oturum ilk epizodundan son epizoduna kadar tek kart kullanır. Oturumun kartı ortam
ölçümünün kaydettiği karttır; defterin çalışma zamanı ayarı yalnız bir istektir (`S-87`).

Kararın gerekçesi bulunabilirlik. 12 Aralık 2026'da iki G4 isteği sırasıyla T4 ve L4 döndürdü. 1 Aralık
sapma ekinin kaydettiği gibi, 1 Aralık 2026'da on bir A100 isteği başka kart verdi. Tek başına ne A100
ne G4 güvenilir tahsis edilir. Tahsis denemeleri sahibin gözlemleridir.

Bu ek, 4 Aralık G4 ekindeki yalnız G4 seçiminin ve geri dönüş kuralının yerine geçer. Geri dönüş
kuralı artık şudur: ne A100 ne G4 tahsis edilirse oturum başlamaz; yeni bir ilan yazılmadan başka bir kartta
epizot koşulmaz.

Bu metin 12 Aralık 2026'da, dilim 3'ün hiçbir epizodu koşmadan önce ve hiçbir dilimin sonucu okunmadan
yazıldı. Kayıt o anda 574 epizottu; PR #88'in içe aldığı kayıtla aynı dosya.

Kart artık dilimi izlemiyor ve bunun analizde etkisi var. Birincil metrik (model çağrısı) için görev içi eşleştirilmiş
karşılaştırma, bir görevin bütün hücreleri aynı kartta koştuğunda görev içinde kalır. Hücreleri iki karta
bölünmüş görev bugün yalnız `83a7951_3`. Oturum bir görevin ortasında biter ve sonraki oturum görevi öteki
kartta tamamlarsa görev bu duyarlılık listesine eklenir. 1 Aralık sapma ekinin süre kuralının beşinci
maddesi genellenir: birincil metrik tüm kapsanan görevler üzerinden başlık kestirimi olarak raporlanır;
hücreleri karta bölünmüş görevler dışlanarak duyarlılık analizi tekrarlanır. Görevler, dilimler ve fazlar
arası karşılaştırmalar kart farkını taşır ve eşleştirilmiş tasarımın koruması dışındadır. Her analiz
tablosu kartı bir sütun olarak taşır; kart `zihin.colab_environment.for_session` ile ortam ölçümünden
okunur.

### Ayar bütçesi (A.9)

Bu değişiklik ayar bütçesine girmiyor ve hiçbir revizyon numarası tüketmiyor.

Bütçenin sayısı sıfır ve ayar sınıfı kapalı (ön kayıt A.9'un 25 Eylül eki). Değişiklik, ölçülen bir
niceliğe veriye bakılarak hedeflenmedi: tahsis edilemeyen kartlar bir bulunabilirlik sorunudur, parametre
ayarı değildir. Sıfırlanan parametrelerden hiçbiri değişmiyor; ilan edilen çalışma zamanı seçimi, geri
dönüş kuralı, analiz raporlama metni ve denetim satırları güncelleniyor. Taksonomide bu tesisat ve ilan
sınıfına yakın durur.

Kayıtları `K-231` ve `K-228` (yerine geçilen ilan).

### Ek, 25 Aralık 2026: duyarlılık listesinde ikinci görev, `d18139b_3` (KOŞUDAN SONRA, SONUÇ OKUNMADAN)

Dilim 5'in `d18139b_3` görevi (bildirilen sıranın 46. görevi) 16 Aralık 2026'da bir A100 oturumunda
başladı (sürücü oturumu `20261216T112103Z-7a765082`). Oturum görevin ortasında dondu (sahibin gözlemi).
Kalan hücreler 24 Aralık 2026'da bir G4 oturumunda koştu (`20261224T191153Z-9985ca28`). Kartlar
`zihin.colab_environment.for_session` ile ortam ölçümlerinden okundu.

12 Aralık ekinin kuralıyla görev duyarlılık listesine ekleniyor. Listede bugün iki görev var:
`83a7951_3` ve `d18139b_3`. Biten öteki 58 görevin her birinin bütün hücreleri tek bir oturumda koştu.

Kural, 12 Aralık ekinin yazdığı gibi kalıyor: birincil metrik kapsanan bütün görevler üzerinden başlık
kestirimi olarak raporlanır ve analiz listedeki görevler dışlanarak tekrarlanır. Tasarım, sıra, koşullar
ve ayar bütçesi (A.9) değişmiyor.

Bu ek dilim 5 ve 6 alınırken yazıldı. Kayıttan yalnız biten görev (104'ün 60'ı) ve yazılan epizot
(930'un 534'ü) okundu.

Kaydı `K-234`.

## A.3 Estimand ve sansür: iki ayrı nicelik

Estimand, bütün kapsanan görevlerde görev bazında eşleştirilmiş model çağrısı farkı. Çözülmeyen
epizotların gerçekte kaç adım süreceği bilinmiyor, bu yüzden adım tavanında sansürlenmiş gözlem olarak
giriyorlar.

Birincil kestirim tavana kadar kısıtlanmış ortalama; güven aralığı görev kümesiyle bootstrap. Sansürsüz
alt kümede sağlamlık kontrolü Wilcoxon. Duyarlılık analizi tavanın 1,5 ve 2 katıyla tekrarlanıyor.

"İki koşulun da çözdüğü" analizi ikincil ve adı koşullu verimlilik. Birincil sayılırsa sansür seçilime
dönüşür.

### Karıştırılmayacak iki nicelik

Bu ayrım ön kaydın en çok istismara açık yeri, o yüzden açıkça yazılıyor.

| | Tavana çarpma oranı | Sansür oranı |
|---|---|---|
| Ne | Adım tavanına dayanan epizot oranı | Doğrulayıcının geçirmediği epizot oranı |
| Türü | Ölçüm artefaktı | Sonuç |
| Kuralı | Yüzde onun altında kalmalı; tavan çarpanı buna göre seçiliyor | Yüzde on kuralı uygulanmıyor |

İkincisine yüzde on kuralı uygulansaydı tabana yüzde doksan başarı şartı konmuş olurdu ve bu ölçülmüş
hâlle bağdaşmıyor.

Sansür doğrulayıcı hükmüne göre sayılıyor, sonlandırma sebebine göre sayılmıyor. Doğrulayıcının
geçirmediği her epizot sansürlü: tavana çarpsın, durma kuralıyla kapansın ya da ajan tamamlandı bildirsin
(K-53). Sonlandırma sebebi ayrı bir tanı alanı ve ayrı raporlanıyor.

### Ek, 28 Aralık 2026: üç tohum görev başına tek değere iniyor (KOŞUDAN SONRA, ANALİZDEN ÖNCE)

Yukarıdaki estimand ve sansür kuralı değişmedi. A.3 kestirimi görev bazında yazıyor. Her görev her
koşulda üç tohumla koştu ve üç epizodun tek bir değere nasıl indiği hiçbir yerde yazılı değildi.

İlan edilen sıra, kullanıcının kararıyla, şu:
1. Her epizodun model çağrısı sayısı tavanda kısıtlanıyor.
2. Bir görev ve koşulun üç tohumunun ortalaması alınıyor.
3. Eşleştirilmiş fark görev başına alınıyor.
4. Bootstrap görevleri yeniden örnekliyor.

Birinci adım şöyle okunuyor: doğrulayıcının geçirmediği epizot tavan değeriyle giriyor, kendi sayısıyla
girmiyor (`K-40`, `K-53`). Geçen epizot kendi sayısıyla giriyor. Kısıtlama ortalamadan önce geliyor.

Aşağıdaki üç kuralı analizi yazan taraf önerdi. A.3 bunları da açık bırakıyordu. Sahip onları tek tek
yazmadı, önerilmelerini istedi. Onay, bu ekin sahibin eliyle `main`'e birleşmesidir.
- Tavanın 1,5 ve 2 katında dört adım aynı, yalnız birinci adımın tavanı büyüyor. Geçen epizodun değeri
  değişmiyor, sansürlü epizot 1,5 ya da 2 tavanla giriyor.
- Sansürsüz alt kümedeki Wilcoxon için bir görev, iki koşulun altı epizodunun altısı da geçtiyse alt
  kümede. Değeri birincil kestirimdeki farkın kendisi, yani tavanın katı onu değiştirmiyor. Sıfır farklar
  düşüyor ve sayıları yazılıyor, eşit farklar ortalama sıra alıyor, iki yönlü p değeri eşitliklere
  koşullu tam dağılımdan geliyor. Alt kümede sıfırdan farklı bir görev yoksa test hesaplanmadı diye
  raporlanıyor.
- Aralık iki yönlü %95 yüzdelik aralık. Sınırı tam sıfır olan bir aralık sıfırı dışlamış sayılmıyor.
  `Y-1` ve `Y-6`'nın ikinci dalı ayrı ayrı bu düzeyde okunuyor, ikisi için ortak bir düzeltme yok.

Estimand, sansür kuralı, kısıtlanmış ortalama, analiz kümeleri (kurulum protokolü §19.7), bootstrap'in
tohumu ve tekrar sayısı (`config/analysis.yaml`) değişmiyor.

Bu ek 930 epizodun hepsi yazıldıktan sonra yazıldı. Deneyin hiçbir sonucu koşula göre okunmadı. Daha önce
görülen toplamlar A.7'nin 24 Kasım ve 4 Aralık eklerinde yazılı. Yöntem sentetik kayıtlarda sınandı,
gerçek kaydı hiçbir analiz kodu açmadı.

Taksonomide bu ek ayar bütçesine (A.9) girmiyor: tanımsız kalmış bir hesap adımı tanımlanıyor, veriye
bakılarak değişen bir değer yok. Kaydı `K-240`.

## A.4 Altı koşul ve çıkarıcı kontrol

| Koşul | Beceri kartları | Hata kartları | Ne izole ediyor |
|---|---|---|---|
| `baseline` | yok | yok | referans noktası |
| `irrelevant_retrieval` | alakasız | alakasız | bağlam hacmi |
| `skills` | gerçek | alakasız | beceri içeriği |
| `failures` | alakasız | gerçek | hata içeriği |
| `skills_failures` | gerçek | gerçek | ikisinin birlikte etkisi |
| `naive_compiler` | naif madencilik | alakasız | madencilik kalitesi |

İki kritik kontrast var ve bunlar bozulursa analiz planı çöker:

1. Taban ile alakasız getirme arasındaki fark saf bağlam hacmi.
2. Sadece beceriler ile alakasız getirme arasındaki fark saf içerik.

Çıkarıcı kontrolde mekanizma etkisi, mekanizma koşulunun tabana göre kazancından alakasız getirme
koşulunun tabana göre kazancı çıkarılarak hesaplanıyor, görev bazında eşleştirilmiş.

Hacim etkisi ile içerik etkisinin toplanabilir olduğu varsayılıyor. Kurulum aşamasında ölçülen ayna
bulgusu bu varsayımın bu korpusta muhtemelen tutmayacağını söylüyor (K-84): beceri kütüphanesinin
dördü de giriş ve hata indeksinin en sık kalıpları da giriş hatası, yani ikisi aynı arızayı hedefliyor.
Birinin kapattığı arızayı diğeri ikinci kez kapatamaz. Bu beklenti, sonuç toplanabilir çıkmazsa
"sonradan fark ettik" denemesin diye ölçümden önce yazılıyor.

Kart sayısı göreve göre belirleniyor, koşula göre değişmiyor. Her görev için önce getirme koşuluyor;
bulunan kart sayısı o görevin dolgu payını belirliyor; kart taşıyan beş koşul aynı sayıda kart alıyor.
Mekanizmalı koşullara da dolgu konuyor, yoksa ölçülen şey mekanizma değil bağlam uzunluğu olur.

### Ek, 25 Eylül 2026: bir beceri kartı en az bir model çağrısı kazandırmalı (`min_expected_saving = 1`)

Bu ekin ilanına göre getirici, bir beceri kartını yalnız beklenen tasarrufu en az bir model çağrısı ise
slota koyuyor. Beklenen tasarruf `(observed_steps − 1) × support`: gövdenin oluşumlarında kapladığı adım
sayısının medyanı eksi bir, görev desteğiyle çarpılmış. Değer altı koşul yapılandırmasında aynı
(`retrieval.min_expected_saving`) ve koşucu onu oradan okuyor; bugüne kadar koşucunun içinde yazılı
`0`'dı ve hiçbir yerde ilan edilmemişti (`K-50`).

Gerekçe metriğin tanımından geliyor. Birincil metrik model çağrısı; bir adım bir model çağrısı (`K-82`).
Tek adımda yapılan bir diziyi önceden vermek o adımı ortadan kaldırmıyor, çünkü modelin diziyi yürütmek
için yine bir adıma ihtiyacı var. Sıfır tasarruflu bir kart birincil metriği hareket ettiremez; slotta
yalnız hacim olur.

Eşiğin düşürdüğü beceriler şunlar (`results/declared-filters.json`, getiricinin kendisiyle, birincil
örneklemin 104 görevinde):

| Beceri | Destek | Gövde | Oluşum başına adım | Tasarruf |
|---|---|---|---|---|
| `POST spotify.auth/token` | **27** | `GET supervisor.account_passwords` → `POST spotify.auth/token` | 28 oluşumun **28'i tek adım** | 0 |
| `following_artists` ×3 | 5 | aynı çağrının üç tekrarı | medyan 1 (oluşumların %82'si) | 0 |
| `following_artists` ×5 | 4 | aynı çağrının beş tekrarı | medyan 1 (%63) | 0 |

Düşenlerden ilki kütüphanenin en çok desteklenen becerisi, çünkü kimlik doğrulama spotify'a dokunan her
görevde gerekli. Ama ajan onu her seferinde, 28 oluşumun 28'inde, iki çağrıyı tek bir kod bloğunda
yazarak yaptı. Parolayı okumak ve jetonu almak zaten tek model çağrısı sürüyor; kart o çağrıyı
kaldıramaz. Destek, becerinin ne kadar sık gerektiğini ölçüyor; ne kadar kazandıracağını ölçmüyor ve bu
becerinin kazandırabileceği şey sıfır. İki tekrar becerisi de aynı sebepten düşüyor: ajan tekrarı bir
döngü olarak tek adımda yazıyor.

Üç beceri de aynı 25 görevin slotuna giriyordu; o 25 görevin hepsi slottaki bir beceri kartını
kaybediyor: beceri kartı 6 → 3 (17 görev), 7 → 4 (6 görev), 8 → 5 (2 görev). Beş slotlu bölümde bu 25
görevde slot beşten üçe, dörde ya da beşe iniyor. Hiçbir görev son beceri kartını kaybetmiyor; en az bir
kart alan görev 104'te 103, önce de 103. Kart sayısı görev başına getiriciden geliyor (A.4), yani bu 25
görevde kart taşıyan beş koşulun hepsi aynı daha küçük sayıyı alıyor.

Eşik becerileri kütüphaneden düşürmüyor: beceriler kayıtta duruyor ve eşik okuma anında uygulanıyor (Bölüm B,
Madde 3). Kütüphanenin boyutu `Y-5` için getirilebilir beceri sayısıyla ölçülüyor (A.8); bu eşikle
getirilebilir beceri 11'den 8'e iniyor.

### Ek, 25 Eylül 2026: alakasız kol aynı süzgeçten geçiyor ve hata kartları da alakasız

Bu ekin ilanına göre `irrelevant_retrieval` koşulunun kartları, kartlı koşulun kartlarıyla aynı
süzgeçlerden geçiyor: aynı kütüphane, aynı indeks, aynı değer eşiği (yukarıdaki ek), aynı hata kartı
süzgeçleri, aynı sıra. Yalnız görevin uygulamalarıyla ilişkide ters: alakasız kol görevin adlandırmadığı
uygulamaların hem beceri hem hata kartlarını alıyor. İki kol getiricide tek bir seçimden, alakayı ters
çeviren tek bir bayrakla geçiyor (`K-176`). Hiçbir görevin getiremeyeceği kartlar (uygulamaları yalnız
altyapı olanlar) alakasız kola da girmiyor.

Gerekçesi, kontrol kolunun kartlı koldan yalnız alakada farklı olması gerektiği; yukarıdaki iki kontrastın
ikincisi (içerik mi hacim mi) buna dayanıyor.

Bugüne kadar kurulu alakasız kol, §12'nin üç kollu koşusunda kullanılan hâliyle, yalnız beceri taşıyordu,
değer eşiği uygulamıyordu ve hata kartı hiç taşımıyordu; gerekçesi "başka bir uygulamanın hata kartı ile
hiç hata kartı aynı slot içeriği" idi. Bu ilan o tanımı ve gerekçesini düşürüyor. Fark ölçüldü
(`results/declared-filters.json`, getiricinin kendisiyle, 104 birincil görevde):

| | Eski alakasız kol | İlan edilen |
|---|---|---|
| Slotu kartlı koldan küçük olan görev | **86** | **2** |
| Slottaki hata kartı, toplam | 0 | 520 |
| Kartlı kol kadar beceri kartı veremediği görev | - | 2 (`d194965_1`, `d194965_3`) |

Eski kolun slotu 86 görevde kartlı koldan küçüktü, çünkü kartlı kolun hata kartlarının karşılığı yoktu;
"hacim kontrolü" hacmi eşlemiyordu.

Bu ekin kurmadığı ve açık kalan bir nokta var. Yeni kol çoğu görevde kartlı koldan fazla kart
verebiliyor: 93 görevde slotu 5 beceri artı 5 hata kartıyla dolu, oysa kartlı kol o görevlerin birçoğunda
daha az alıyor. A.4 kart sayısının görev başına getiriciden geldiğini ve kart taşıyan koşulların aynı
sayıyı aldığını söylüyor; iki kolu görev başına aynı sayıya indirmek koşucunun işi ve henüz kurulmadı.
Kurulana kadar hacim kontrastı eşlenmiş değil.

### Ek, 25 Eylül 2026: kart sayısı görev başına eşit; eşleşemeyen görevde kol koşmuyor

Bu ekin ilanına göre, kart taşıyan bir koşul bir kart türünü alakasız havuzdan doldurduğu her yerde, o
türden kartlı kolun o görevde slota koyduğu sayı kadar kart alıyor, ne fazla ne eksik; kartlı kol hiç
almıyorsa o da hiç almıyor. Sayı tür tür eşleniyor: beceri beceriyle, hata hatayla. Kesim getiricide tek
bir fonksiyon (`matched_to`, `K-179`).

Ölçülen sonuç şu (`results/declared-filters.json`, getiricinin kendisiyle, birincil örneklemin 104
görevinde):

| Kol | Kartlı kolla eşit | Eşleşemeyen |
|---|---|---|
| `irrelevant_retrieval` (iki tür de alakasız) | **102** | 2: `d194965_1`, `d194965_3` |
| `skills` (hata slotu alakasız havuzdan) | 104 | 0 |
| `failures` (beceri slotu alakasız havuzdan) | 102 | aynı 2 |

İki görevin sebebi aynı: kartlı kol beş beceri kartı alıyor, alakasız havuzda değer eşiğini geçen üç
beceri var. Bir görevde (`8ce6779_3`) kartlı kol hiç kart almıyor; orada kontrol de sıfır ve görev A.3'ün
tahmin tanımındaki "kapsanan görevler"in dışında.

Eşleşemeyen görevde o kol o görevde koşmuyor. Eksik kartla koşmuyor, çünkü eksik bir kontrol kolu kontrol ettiği
koldan daha az hacim taşır; bu ek ve yukarıdaki iki kontrast tam olarak bunu önlemek için var. Doldurulmuyor
da, çünkü havuzda o türden başka kart yok. Bu yüzden:

- Birincil hücre etkilenmiyor. `skills_failures` ile `baseline` iki görevde de tanımlı; `Y-1` 104 görevin
  kapsananlarında okunuyor.
- O kolu içeren her karşılaştırma, kolun tanımlı olduğu görevlerde yapılıyor ve dışarıda kalan görevler
  adıyla raporlanıyor: çıkarıcı kontrol ve `Y-6`'nın ikinci dalı 102 görevde, `Y-4` 102 görevde, `Y-5` 104
  görevde.
- Koşucu tanımsız bir kontrol kolunu başlatmıyor ve sebebini adıyla söylüyor.

**Düzeltme, 26 Eylül 2026: eşleşemeyen görevde kol eksik koşuyor ve işaretleniyor.**
Yukarıdaki ekin "o kol o görevde koşmuyor" hükmü düşüyor. Bu düzeltme ilk `dny` epizodundan önce, hiçbir
sonuç görülmeden yapıldı (`K-181`).

- Alakasız havuz bir türde kartlı kolun sayısına yetmiyorsa kol havuzda ne varsa onunla koşuyor:
  `d194965_1` ve `d194965_3`'te alakasız kol beş beceri kartı yerine üçle, beş hata kartıyla. Epizotları
  `volume_matched = 0` taşıyor.
- Tek kural var: `volume_matched = 0` bir kolu içeren her onaylayıcı analiz o görevleri dışlıyor. Kolu
  içermeyen analiz dışlamıyor.
- Gerekçe, kullanıcının kararı: eksik bir kontrol kolu kontrol ettiği koldan az hacim taşır ve bu "içerik
  önemli" yönünde yanlılık yapar; o yüzden içerik kontrastı o görevlerde okunmuyor. Ama koşmamak, kolu
  içermeyen karşılaştırmaların da elinden görevi alıyordu; işaret koşudan önce ilan edildiği için de
  dışlama sonuçtan bağımsız.
- Kartsız görev değişmiyor. Kartlı kolun hiç kart almadığı görevde (`8ce6779_3`) kart taşıyan hiçbir koşul
  başlamıyor; o görev A.3'ün kapsanan görevlerinin dışında.
- Yukarıdaki görev sayıları bu düzeltmeyle geçersiz: "`Y-4` 102, `Y-5` 104" kartsız görevi saymıyordu.
  Sayılar bu eke elle yazılmıyor: koşucunun kendi kart seçiminden türetiliyor ve kurulum protokolünün deney
  bölümünde duruyor.
- Beş koşul tek seçimden geçiyor (`zihin.slots`): alakasız havuzdan gelen her tür, kartlı kolun o görevde
  slota koyduğu sayıya kesiliyor. Koşucu ve analiz kümelerini sayan ölçüm aynı fonksiyonu çağırıyor.

### Ek, 26 Eylül 2026: deney iki fazda, fazın içinde görev dilimleri (KOŞUDAN ÖNCE)

Kullanıcının kararıyla deney koşullara göre iki faza bölünüyor. Her fazın içinde görevler dilim dilim
ilerliyor. Bu, ilk `dny` epizodundan önce ilan edildi (`K-188`).

- Faz 1: `baseline`, `skills_failures`, `irrelevant_retrieval`, eylem tabakasının 104 görevinin hepsinde.
  `Y-1` (birincil) ve `Y-6`'nın ikinci dalı (içerik mi hacim mi) bu üçle cevaplanıyor. Kartlı kolun hiç
  kart almadığı `8ce6779_3`'te yalnız baseline koşuyor, yani faz 1 930 epizot.
- Faz 2: `skills` ve `failures`, aynı 104 görevde. `Y-4` ve `Y-5` bu fazla cevaplanıyor. Faz 1 bittikten
  sonra, bütçe varsa koşuluyor. Beş koşulun hepsi ilk `dny` epizodundan önce koşucuda kuruldu ve koşucu
  donduruldu (`K-181`, `K-182`). Faz 2 için ölçümü tanımlayan kod değişmeyecek; faz 1'in baseline'ı faz
  2'nin kollarıyla bu yüzden karşılaştırılabilir kalıyor.

Fazlar koşula göre ayrıldı, çünkü böylece her faz kendi kontrastları için tam çift veriyor: faz 1
bittiğinde `Y-1` ve `Y-6`'nın ikinci dalı faz 2'yi beklemiyor. Fazın içinde görev görev ilerlemenin sebebi,
her dilimin kendi başına eşleştirilmiş analiz edilebilmesi. Bir dilimin görevleri, o fazın her koşulunun
her tohumunu taşıyor.

Atlanan görev yok, çünkü hacmi eşleşemeyen koşullar `d194965_1` ve `d194965_3`'te eksik koşuyor ve
işaretleniyor (yukarıdaki Düzeltme, `K-181`). Hangi analizin o iki görevi dışladığı koşudan önce ilan
edildi. Kümeler kurulum protokolünün §19.7'sinde, koşucunun kendi slotlarından (`K-184`).

`Y-1`'in görev kümesine gelince, `Y-1` eylem tabakasının kapsanan görevlerinde okunur (103); A.2'deki
görülmüş/görülmemiş bölmesi yönsel raporlanır.

Görevler ilan edilmiş bir tohumdan gelen sırayla alınıyor, ilerlerken seçilmiyor (`K-183`). Dilim, sıradaki
N görev (`K-185`). Ölçümü tanımlayan bir yol iki dilim arasında değişirse dilimler havuzlanmıyor ve
değişiklik tarihli bir ek istiyor (`K-186`).

## A.5 Metrikler

Birincil metrik görev başına model çağrısı. Ham API çağrısı sayısı birincil değil, çünkü bir beceri
çağrısını tek adım saymak sonucu totolojik kılar.

Totoloji itirazının cevabı ölçümden önce yazılıyor. Bu ortamda ajan durumlu Python yazıyor ve taban da tek
turda birden çok API çağırabiliyor. Beceri paketleme imkânı vermiyor, doğrulanmış paketi önceden veriyor;
kazanç ajanın hangi çağrıların hangi sırayla geleceğini keşfetmek için harcadığı turlardan geliyor.

Zorunlu tanı metriği, model çağrısı bölü başarılı API çağrısı. Yorumu burada yazılı: oran hareket etmiyorsa
kazanç paketlemeden geliyor, hareket ediyorsa israfın azalmasından da geliyor.

Dereceli skor bir tanı metriği, ikincil sonuç değil. Birincil metriğe ve yanlışlama kapılarına girmiyor.
Veriyi gördükten sonra doğduğu açıkça yazılıyor: kurulum aşamasında ikili başarı her yerde sıfırken ayrım
gücü olan tek nicelik olarak türetildi.

Eylemsizliğin ödüllendirilebildiği ölçüldü ve dereceli skorun sebebi bu. `0de03ea_1`'de ham skor 3'e
2, no-op tabanına göre düzeltilince 2/3'e 0/3; ve kartlı kol eyleme geçtiği için bedava bir geçişi kaybetti.
Birincil metrik ham geçiş sayısı olsaydı mekanizmaların eylemsizliği artırması ödüllendirilirdi.

### Ek, 28 Ağustos 2026: görev tipi tabakalaması (KEŞİFSEL)

Yukarıdaki A.5 değişmedi. Bu bir ek ve keşifsel etiketli: tip ayrımı sonuçlar görüldükten sonra yapıldı.
Onaylayıcı bir hipotez sınamasının parçası değil ve öyle raporlanmayacak.

Karar şu: cevap tipi görevler değerlendirme örnekleminden çıkarılmıyor. Tabakalanıyor ve ayrı
raporlanıyor:

| Tabaka | Görev | Rolü |
|---|---|---|
| Eylem tipi (`answer+world`) | 105 | birincil ölçüm |
| Cevap tipi (`answer`) | 18 | ayrı raporlanıyor, birincil sonuca girmiyor |

Sayılar `results/task-types.json` içinde; burada tekrarlanmıyor, atıf veriliyor. Sınıflandırıcı
`scripts/analyze_passes.py`'nin `task_shape` fonksiyonu; ikinci bir kopya yazılmadı.

Tabakalamanın gerekçesi, iki tabakada doğrulayıcının aynı güçte olmaması. Fark ölçüldü:

- Cevap tipi görevlerin on sekizinin on sekizi "hiçbir model değişmedi" iddiası taşıyor. Bu testi hiçbir
  şey yapmayan bir ajan tanım gereği geçiyor.
- Cevap tipi görevlerin test medyanı iki. Yani bedava geçen o test hükmün yarısı; geriye tek bir dizge
  eşitliği kalıyor.
- Eylem tipi görevlerin test medyanı yedi ve hiçbirinde o bedava test yok.

İkisini havuzlamak sıkı bir ölçümle gevşek bir ölçümü karıştırmak olurdu ve karışımın yönü belli: gevşek
tabaka mekanizmaların ölçülmesini kolaylaştırır, çünkü orada tesadüfi bir geçiş daha ucuz.

Bu ayrım daha önce bir kez sorun çıkardı. `0de03ea_1`'de ham skor 3'e 2, no-op tabanına göre düzeltilince
2/3'e 0/3 ve kartlı kol eyleme geçtiği için bedava bir geçişi kaybetti (A.5). Tabakalama o gözlemin örneklem
tarafındaki karşılığı. Bant etiketinin zorluğu değil referans çözümün yolunu göstermesi de aynı sınıftan
(`S-62`).

Mekanizmaların sınanabileceği yer zaten eylem tabakası. Beceri kütüphanesi API çağrı dizileri tutuyor, hata
indeksi çağrı başarısızlıkları; ikisi de yalnız dünyayı değiştiren görevlerde işe yarayabilir. Birincil
ölçümü oraya koymak mekanizmayı kayırmıyor, mekanizmayı iddia ettiği yerde ölçüyor.

Bunun kabul edilen bir bedeli var: birincil ölçümün örneklemi 123'ten 105'e iniyor. Güven aralığı genişliği
örneklem boyutuna bağlı, yani daralma bir maliyet ve okunan her aralıkta taşınacak.

Cevap tabakasının sayıları birincil sonuç gibi alıntılanamaz ve iki tabaka sonradan "toplam şu çıktı" diye
birleştirilemez; bu ek ikisine de izin vermiyor. Birleştirilirse birleştirmenin kendisi ayrıca yazılır.

A.7'nin üç yanlışlama kapısı eylem tabakasında değerlendiriliyor. Cevap tabakasında ayrıca hesaplanıyorsa
"keşifsel" damgasıyla ve kapı hükmü vermeden raporlanıyor.

### Ek, 25 Eylül 2026: tabakalar 104 ve 15

Yukarıdaki tablo değişmedi. Dokunulan görev listesi kayıttan üretilince (A.10'un eki) değerlendirme
örnekleminden dört görev daha çıktı ve tabakalar yeniden sayıldı (`results/task-types.json`):

| Tabaka | 28 Ağustos | 25 Eylül | Çıkan |
|---|---|---|---|
| Eylem tipi (`answer+world`) | 105 | **104** | `0de03ea_1` |
| Cevap tipi (`answer`) | 18 | **15** | `0a9d82a_1`, `0a9d82a_2`, `0a9d82a_3` |

Birincil ölçümün örneklemi 104. Tabakalamanın gerekçesi aynı: cevap tipinin on beşinin on beşi "hiçbir model
değişmedi" iddiası taşıyor, eylem tipinin hiçbiri taşımıyor.

`0de03ea_1` bu bölümün örnek görevi. Çıkması yukarıdaki kuralları değiştirmiyor: dereceli skorun tanı metriği
olması ve ham geçiş sayısının birincil olmaması, test dosyasının yapısına dayanıyor (eyleme geçen bir ajanın
düşürebileceği bir `no_op_pass` testi var) ve o yapı görevin örneklemde olup olmamasından bağımsız.

### Ek, 25 Eylül 2026: bu bölümün örneği tek bir epizot

Yukarıdaki kurallar değişmedi. "Eylemsizliğin ödüllendirilebildiği ölçüldü" cümlesinin dayandığı gözlem tek
bir epizot: `demo` koşusunun `0de03ea_1` üzerindeki kartlı epizodu. Aynı görevin sonraki dört kartlı
epizodunun hiçbirinde kol bir bedava testi kaybetmedi (`results/no-op-example.json`). Örnek tekrarlanmadı ve
`S-56`'nın sınıfında; sınırlaması `S-77`.

Kural ayakta, çünkü dayanağı bu gözlem değil, test dosyasının yapısı: eyleme geçen bir ajanın düşürebileceği
bir `no_op_pass` testi var. Yukarıdaki cümle "ölçüldü" değil "bir kez gözlendi" diye okunmalı.

## A.6 Ön koşul kapısı (bir kez ateşledi)

Kural şu: taban koşulu ayrılmış kümede ilan edilen asgari başarı oranını tutturamazsa deney hipotezi test
edememiştir ve mekanizma sonuçları raporlanmaz.

Kapı 11 Ağustos 2026'da ateşledi. Qwen2.5-Coder 1,5B, 3B ve 7B AppWorld'ün otuz görevlik tabakalanmış
örnekleminde hiçbir görevi çözmedi. Üç tabakalama denendi ve hiçbiri ölçülebilir bant açmadı: referans
uzunluk, güçlü modelin çözdüğü alt küme, uygulama kümesi.

Sıfırların düzenekten gelmediği 12 Ağustos 2026'da gösterildi. Aynı otuz görevde DeepSeek V4 Flash 0731 bizim
hattımızda 20/30, yayımlanmış gpt-4o koşusu 15/30. Buradan bir yazı kısıtı çıkıyor ve iki yerde ayrı
tartışılmasın diye burada sabitleniyor: "düşünme kapalı, 20/30" cümlesi kurulamaz. O koşuda düşünme açıktı ve
bu ilan edilen koşul değildi (S-34). Savunulabilir hâli: *DeepSeek V4 Flash 0731 aynı otuz görevde bizim
hattımızda 20/30 aldı; o koşuda düşünme açıktı ve bu ilan edilen koşul değildi.*

Kapının dayandığı ölçümün temizliği sonradan sınandı ve tuttu. İlk tarama eski durma kuralıyla koşulmuştu
(S-27). Üç tekrar yapıldı: `bant2` 0/30, `bant3` 0/30 ve `bant3-kapalı`, durma kuralı tamamen kapalıyken 26
epizotta 0. Kapı temiz veriye dayanıyor.

Ateşlemenin sonucu olarak model ailesi yeniden seçiliyor. Bu ön kayıt yeniden seçilen aileyle yapılacak koşuyu
bağlıyor.

### Ek, 28 Ağustos 2026: geçiş oranı eşiği türetildi (KEŞİFSEL)

Yukarıdaki ilanlar değişmedi. Bu ek onlardan bir sayı türetiyor, hiçbirini düzeltmiyor.

Sonuç üzerinde ayrım yapan her ilan örtük bir aralık genişliği şartı taşıyor. Şartlar çıkarıldı,
`results/interval-width.json`'daki ölçülmüş genişliklerle çaprazlandı ve eşik, en büyük şartın okunur hâle
geldiği oran olarak alındı. Hesap `results/pass-threshold.json` içinde; karar K-146.

Bulunan eşik beklenen etkiye göre 0,75-0,85; birincil tabakada ölçülen oran 0,280. Aradaki fark `S-68`.
Ezberleme kapısı, beklenen etki %10 ise hiçbir oranda hüküm veremiyor: `S-67`.

Bu ek keşifsel, çünkü türetme sonuçlar görüldükten sonra yapıldı ve üç payı (hacim, tek kol, eksen ayrışması)
ilan etmeyi gerektirdi. Yapılan, ilan edilmiş ayrımların bu tasarımda okunup okunamayacağının ölçümü;
onaylayıcı bir güç analizi değil.

Bu ek bir karar vermiyor. Hangi ayrımların düşürüleceği, örneklemin büyütülüp büyütülmeyeceği ya da modelin
değiştirilip değiştirilmeyeceği açık.

**Düzeltme, 25 Eylül 2026: aralık genişliği taraması 123 görevle yapıldı ve eşik ondan türetilmedi.**
Yukarıdaki "`results/interval-width.json`'daki ölçülmüş genişliklerle çaprazlandı" cümlesi yanlıştı ve bu
ölçüldü. İki ayrı ölçüm var:

| Eser | Örneklem | Eşiğe girdi mi |
|---|---|---|
| `results/interval-width.json` | değerlendirme örnekleminin tamamı, iki tabaka birlikte: 123 görev (bugün 119) | hayır, `scripts/setup/derive_pass_threshold.py` onu okumuyor |
| `results/pass-threshold.json` | eylem tabakası: 105 görev (bugün 104) | evet, genişlikler türetici tarafından bu tabakada yeniden ölçülüyor |

Yani eşik, eylem tabakasında ölçülen genişliklerle çaprazlandı; aralık genişliği taraması ise tabakalamadan
(`K-144`) önce yazılmıştı ve cevap tabakasını da içeren örneklemde kaldı. Eşiğin sayısı bu düzeltmeden
etkilenmiyor: yukarıdaki "0,75-0,85" eylem tabakasının ölçümü. Etkilenen, aralık genişliği tablosunun ne
hakkında olduğu: tablo iki tabakanın havuzlanmış örnekleminin genişliğini veriyor, birincil tahminin
genişliğini vermiyor. Bu sessizce düzeltilmedi; tablo olduğu gibi duruyor.

**Ek, 25 Eylül 2026.** Tarama eylem tabakasında yeniden koşuldu: `results/interval-width-action.json`, 104
görev. Havuzlanmış tablo yerinde ve süperseded işaretli (`K-174`).

### Ek, 28 Aralık 2026: kapının asgari oranı 0,25 (GEÇ İLAN: KAPININ VERİSİ GÖRÜLDÜKTEN SONRA, DENEYİN SONUCU OKUNMADAN)

Kullanıcının kararıyla ilan edilen asgari başarı oranı, taban koşulu için 0,25. Kapı, birincil modelin
deneyden önceki taban ölçümünde ve eylem tabakasında okunuyor: 7/25 = 0,280
(`results/stratum-rates.json`). Kapı geçiyor ve mekanizma sonuçları raporlanabilir.

Bu geç bir ilan. `K-58` sayının ön kayıt dondurulurken yazılacağını söylüyordu ve yazılmadı. Sayı şimdi,
kapının kendi verisi görüldükten sonra konuyor: 7/25 26 Ağustos 2026'dan beri depoda. Deneyin hiçbir sonucu
koşula göre okunmadı. 7/25'i bilen biri onun altında kalan bir sayı seçebilirdi ve bu ek o kuşkuyu ortadan
kaldırmıyor (`S-101`).

0,25, bu ölçüt için kapının verisinden önce yazılmış tek sayı. Depoya 12 Ağustos 2026'da girdi (`6f16e4f`),
aile elemesinin kaba eşiği olarak ve kesin sayının pilottan geleceği notuyla (`K-53`). O gün 32B'nin hiçbir
ölçümü yoktu: ilki 19 Ağustos'ta, kapının okunduğu `b32c` 25 Ağustos'ta koştu. Ama ilk veriden önce yazılmadı:
1,5B, 3B ve 7B'nin sıfırları bir gün önce, 11 Ağustos'ta ölçülmüştü.

Örtüşmeye yalnız görev kimliklerinden bakıldı. Kapının 25 görevinden deneyin 104 görevinde olan yok. Senaryo
düzeyinde ise örtüşme tam. AppWorld'de bir kimliğin ilk parçası senaryoyu, ikincisi onun varyantını söylüyor.
Kapının 25 görevi 22 senaryodan geliyor ve 22'sinin de başka bir varyantı deneyde: 48 senaryonun 22'si, 104
görevin 34'ü. `K-58`'in ayrılmış küme şartı görev düzeyinde tutuyor, senaryo düzeyinde tutmuyor.

`K-58` kapı koşusunda kodsuz adım oranının raporlanmasını istiyor ve oran sıfıra yakın değilse kapıyı geçersiz
sayıyor. Oran raporlanmamıştı. Şimdi, `b32c`'nin deneyden önceki kendi dosyasında, eylem tabakasında ölçüldü:
493 adımın 34'ü, %6,9. Otuz dördün 29'u tek görevde (`3b8fb7a_1`, kaldı). O görev olmadan 453 adımın 5'i, %1,1.
"Sıfıra yakın"ın bir sayısı ilan edilmemişti ve bu ek de ilan etmiyor. Adım başına jeton kaydedilmediği için
sebebin çıktı bütçesi olup olmadığı bilinmiyor. Bütçe bağlayıcı olduğunda ölçülen etkisi geçişi azaltmaktı
(`S-26`), yani bu oran kapının geçmesini açıklamıyor. Beklenen yönü, gerçek oranın ölçülenden yüksek olması.

Kapının geçmesinden gücün yeterli olduğu çıkmıyor. `K-58` sayıyı güç hesabının varsaydığı taban oranı diye
tanımlamıştı; 0,25 o oran değil. Yukarıdaki 28 Ağustos ekinin keşifsel 0,75-0,85'i ve `S-68` olduğu gibi
duruyor: kapı ölçülebilir bir bant olduğunu söylüyor, çalışmanın yeterli güçte olduğunu söylemiyor. Pay da tek
görev: 6/25 = 0,240 geçmezdi.

Deneyin kendi `baseline` geçiş oranı kapı değil, betimsel bir tanı olarak raporlanıyor. Kapı ondan okunmuyor,
çünkü o zaman raporlanıp raporlanmayacağına sonucun kendisi karar verirdi.

Taksonomide A.9 "ön koşul eşiği"ni ayar sınıfının örneği sayıyor ve bütçe sıfır. Bu ilan bir revizyon
sayılmıyor: değişen bir sayı yok, ilan edilen daha önce yazılmış olanın kendisi ve hiçbir epizodun ölçümü ona
bağlı değil. A.9'un örneği tersine de okunabilir, o yüzden bu okuma burada açıkça yazılı.

Kaydı `K-240`, sınırlaması `S-101`.

## A.7 Yanlışlama kapıları

Üçü de ölçümden önce yazılı ve sonucu görüp değiştirilmiyor.

| # | Gözlem | Hüküm |
|---|---|---|
| 1 | Mekanizmalar ayrılmış görevlerde model çağrısı sayısını düşürmüyorsa | hipotez desteklenmemiştir |
| 2 | Kazanç görülmemiş görevlerde görülmüşün yarısının altına düşüyorsa | ezberleme doğrulanmıştır |
| 3 | Kapsama oranı %25'in altındaysa | "test edemedik" değil, sembolik getiricinin bu ortamda ilgili deneyim bulamadığı bulgusudur |

Ezberleme kapısı için dağılım içi test kümesi ikiye ayrılıyor: eylem dizisi biriktirmede görülmüş ve
görülmemiş görevler. Bölme ölçütü biriktirme kaydındaki normalize eylem dizisiyle birebir eşleşme. Kapı,
görülmemiş görevlerdeki kazancın görülmüş görevlerdeki kazanca oranı; eşik yarım.

### Ek, 28 Ağustos 2026: onaylayıcı küme daraltıldı (KOŞUDAN ÖNCE)

Yukarıdaki üç kapı olduğu gibi duruyor. Hiçbiri silinmedi ve hiçbirinin metni değişmedi. Değişen tek şey
hangilerinin hüküm verdiği.

Karar şu: `Y-2` (ezberleme kapısı) ve `Y-6`'nın birinci dalı (hacim kontrolü) onaylayıcı kümeden çıkıyor. İkisi de
raporlanmaya devam ediyor, ama yönsel olarak: görülmüş ve görülmemiş kazançlar ayrı ayrı yazılıyor, alakasız
kolun tabana göre farkı ayrı yazılıyor ve hiçbiri "kapı ateşledi" ya da "ateşlemedi" hükmü vermiyor.

Kalan onaylayıcı ayrımlar üç tane:

| # | Ayrım | Durum |
|---|---|---|
| `Y-1` | mekanizmalar model çağrısını düşürüyor mu (birincil soru) | onaylayıcı |
| `Y-6`, ikinci dal | içerik mi hacim mi | onaylayıcı |
| `Y-4` / `Y-5` | tek mekanizma etki gösteriyor mu | onaylayıcı, beklenen etki %20 ve üstündeyse |

Bu iki kapı sonuç hoşa gitmediği için çıkarılmıyor; sonuç henüz yok, deney koşmadı. Çıkarılmalarının gerekçesi,
bu örneklem boyutunda hüküm üretememeleri ve bu ölçüldü: `S-67`. Ezberleme kapısı örneklemin yarısını okuyor, o
yarının aralığı birincil aralığın 1,42 katı ve "kazancın yarısı korundu" ile "hiç korunmadı"yı ayırmak zaten
etkinin yarısından dar bir aralık istiyor. Ölçülen geçiş oranında (0,280) o aralık hiçbir beklenen etkide o
kadar dar değil.

Bir kapıyı sonucu görmeden daraltmak ile gördükten sonra daraltmak aynı şey değil ve bu ek birincisi. Tarihi ve
commit'i kayıtta; `scripts/check_dates.py` ikisini karşılaştırıyor.

Tırmanma tetiği de şimdi yazılıyor. Deney 105 eylem görevinde koşulduğunda `Y-1`'in bootstrap aralığı sıfırı
dışlayamazsa (b) yoluna geçilir: örneklem büyütülür ve fiyatı K-149'da yazılı. Birincil sonuç okunuyorsa (b)
gerekmez ve istenmez. Tetik sonuç görülmeden konuyor, çünkü sonucu gördükten sonra konan bir tetik tetik
değildir.

Tetiğin onayının nasıl ve ne zaman alındığı da kayda geçiyor. Tetiğin metni değişmedi; değişen tek şey bu
paragrafın var olması. Tetik ilk kez 28 Ağustos 2026'da, yukarıdaki hâliyle yazıldı ve o anda onayı
varsayılmıştı: yazan taraf onu dört işten biri olarak listelendiği ve kapanış cümlesinin bütün ilanların
girmesini varsaydığı için onaylanmış saydı ve bu varsayımı aynı gün açıkça bildirdi. Onay aynı gün, ayrı ve
açık bir beyanla verildi.

Ara durum yazılıyor, çünkü bir tetiğin gücü ne zaman ve nasıl bağlandığında. "Varsayımla yazıldı, sonra açıkça
onaylandı" ile "açık onayla yazıldı" aynı şey değil ve bu belge, birincisini ikincisi gibi göstermek türünden
bir düzleştirmeyi engellemek için var. İki an arasında tetiğin metni değişmedi ve hiçbir sonuç görülmedi, yani
ara durum tetiğin bağlayıcılığını zayıflatmıyor; ama görünmez kalması onu doğrulanamaz kılardı.

Ön koşul kapısı (A.6), altı koşulun tanımı, estimand, sansür kuralı ve ölçek ekseni yorum tablosu aynı kalıyor.
Daralan şey yalnız hangi ayrımın hüküm verdiği.

`S-66` bu ekin altında duruyor. Bu daraltmanın dayandığı genişlikler iki tekrarlı hücreden ölçülen bir gürültü
katsayısıyla hesaplandı, yani her genişlik bir alt sınır. Gerçek değişkenlik büyükse çıkarılan iki kapı daha da
uzaklaşır, yaklaşmaz.

### Ek, 25 Eylül 2026: tetiğin fiyatı bir aralık ve tabaka 104

Yukarıdaki tetik değişmedi, metni de değişmedi. Okunuşunu etkileyen iki şey değişti.

Birincisi, tabaka artık 104. Tetik "105 eylem görevinde" diyor; dokunulan liste kayıttan üretilince `0de03ea_1`
eylem tabakasından çıktı (A.5'in 25 Eylül eki). Tetik 104 görevde koşulan deneye uygulanıyor.

İkincisi, fiyat bir aralık. Tetiğin işaret ettiği fiyat (`K-149`) yedi tekrarın medyanıydı. Tekrar başına
(`K-168`) bakınca: beklenen etki %20 ve üstüyse 400–557 eylem görevi; %30'da yedi tekrarın ikisinde, %50'de
birinde havuzun tamamı da yetmiyor; %10'da hiçbirinde yetmiyor. Tetik ateşlerse (b) yoluna bu aralıkla geçilir,
"500 görev" diye geçilmez. A.10'un 25 Eylül ekindeki "500 bu havuzda hâlâ var" cümlesi medyana bakıyor; aralığın
üst ucu havuzun tamamı.

Kapının bu katmanda okunamadığı hükmü değişmiyor: yedi tekrarın hiçbiri, hiçbir etkide, 104 görevde kapıya
ulaşmıyor. Bu hükmün gerekçesi artık bir medyan değil, dağılımın tamamı.

### Ek, 4 Aralık 2026: izin verilen öge listesi daraltıldı (KOŞUDAN ÖNCE)

**Tarih düzeltmesi, 13 Aralık 2026.** Başlık ilk olarak 1 Aralık 2026 diye tarihlendi. Eki depoya getiren commit
`dfd2a0a`, tarihi 4 Aralık 2026 19:12 +0300. Sahip kararı 1 Aralık 2026'da verildi, metin 3 Aralık 2026'da
yazıldı; depodaki commit'in tarihi git kaydının gösterdiğidir. Ek, etkilenen epizotlar koşmadan önce yazıldı, bu
yüzden «KOŞUDAN ÖNCE» etiketi geçerlidir.

Sahip 1 Aralık 2026'da izin verilen kısmi sonuç listesini iki ögeye indirdi: biten görev sayısı ve yazılan
epizot sayısı. Üçüncü öge olan bütün koşullar birlikte ortalama süre kaldırıldı. Gerekçesi, birikimli ortalama
sürelerin iki yayım arasında çıkarma ile oturum ortalaması vermesi. İlanın metni 3 Aralık 2026'da yazıldı. Kayıt
`K-229`.

### Ek, 26 Eylül 2026: kısmi okuma yasağı (KOŞUDAN ÖNCE)

Kural şu: deney 104 görevin hepsi bitmeden hiçbir onaylayıcı yorum yapılmıyor. Deney dilim dilim koşuyor ve aylara
yayılabilir; bir dilimin sonucuna bakılarak verilen her karar (durmak, büyütmek, bir şeyi düzeltmek) sonucu
görmüş bir karar olur. Bu ek ilk `dny` epizodundan önce yazılıyor (`K-186`).

Kısmi sonuç yalnız betimsel. Bir dilim bittiğinde yalnız üç şey raporlanıyor:
- kaç görev bitti,
- kaç epizot yazıldı,
- tüm koşulların birlikte ortalama süresi.

Geçiş oranı, model çağrısı sayısı, koşula göre hiçbir şey ve hiçbir aralık raporlanmıyor. Koşula göre süre de
yok: bir epizodun süresi model çağrısı sayısını izliyor, yani koşula göre süre birincil metriğin başka bir adı
olurdu.

`Y-1`'in aralığı tam kümede hesaplanıyor. Tam küme, planlanan her epizodun yazılmış olması: kapsanan her görevde
3 koşul × 3 tohum, kapsanmayan görevde baseline × 3. Dilim etkisine de tam kümeden sonra bakılıyor.

Kuralı kod zorluyor. `scripts/analyze_experiment.py` tam küme bitmeden yalnız bu üç satırı ve dilimlerin
havuzlanıp havuzlanamadığını basıyor. `--confirmatory` tam kümeden önce reddediliyor. Sürücünün kapanış özeti
aynı üç satır.

Güncel liste (3 Aralık 2026) farklı: izin verilen öge sayısı sonradan ikiye indirildi ve ortalama süre satırı
kaldırıldı (`K-229`). Yukarıdaki üç öge ifadesi bu ekin kendi tarihinde yazıldığı hâliyle durur; güncel liste
`### Ek, 4 Aralık 2026: izin verilen öge listesi daraltıldı (KOŞUDAN ÖNCE)` ekinde ve `K-229` kaydında ilan
edilir.

### Ek, 26 Eylül 2026: `Y-6`'nın ikinci dalı faz 1'de `skills_failures` ile okunuyor (SONUÇ GÖRÜLMEDEN)

`Y-6`'nın ikinci dalı, alakasız kolun tabana göre "mekanizma koşulu kadar" iyileşip iyileşmediğini soruyor.
Hangi mekanizma koşulu olduğunu ise söylemiyor; bu ek onu adlandırıyor. `K-31`'in iddia cümlesi içeriği "sadece
beceriler ile alakasız getirme arasındaki fark" olarak yazıyor ve `skills` faz 2'de.

Kullanıcının kararıyla ilan edilen, faz 1'de mekanizma koşulunun `skills_failures` olması. İkinci dal
`skills_failures` – `irrelevant_retrieval` karşılaştırmasıyla okunuyor, 101 görevde (kurulum protokolü §19.7).
İlan ilk `dny` epizodundan önce, hiçbir sonuç görülmeden yapıldı (`K-188`).

Gerekçesi şu: alakasız kol, kartlı kolun, yani `skills_failures`'ın slotuna tür tür eşleniyor (`K-179`,
`K-181`). Faz 1'deki karşılaştırma bu yüzden yalnız alakada farklı iki kolu karşılaştırıyor.

`K-31`'in kontrastı silinmiyor. `skills` – `irrelevant_retrieval`, faz 2'nin ikinci okuması olarak kalıyor (101
görev). Bu ek o okumanın hüküm verip vermediğini belirlemiyor; o, faz 2 başlamadan ayrıca ilan edilecek.

### Ek, 24 Kasım 2026: kısmi okuma yasağından bir sapma (SONUÇ GÖRÜLDÜKTEN SONRA)

Yayım betiği dilim 1'in geçen epizot sayısını ve sonlanma sayılarını, bütün koşullar birlikte,
`colab-sonuclari` dalındaki `4b792bb` commit'inin iletisine ve defter çıktısına yazdı. Yukarıdaki kısmi okuma
eki dilim sonunda yalnız üç şeye izin veriyor. O sayılar burada tekrarlanmıyor.

Sahip bu toplamları 23 ve 24 Kasım 2026'da gördü. İçe alma doğrulamasında, sahibin isteğiyle, görev başına
süreler ve bir sonlanma listesi hesaplandı. İkisi de yalnız deponun dışındaki bir raporda duruyor. Koşula göre
hiçbir şey hesaplanmadı ya da görülmedi.

Tasarım, görev sırası, adım tavanları, koşullar ve analiz bundan sonra değişmedi. Yukarıdaki ekin kuralı
geçerli: bunlardan birini değiştiren bir karar, sonucu görmüş bir karar olur.

Bu yol kapatıldı. İleti geçmişte kalıyor (`K-206`). Yayım betiği artık kayıttan yalnız üç satır
söylüyor ve kaydı sonuç sütunlarını okuyamayan bir bağlantıyla açıyor (`K-213`). Kaydı `S-90`.

Güncel yayımda (3 Aralık 2026) betik artık yalnız iki satır söyler (`K-229`). Üç satır ifadesi bu ekin 24 Kasım
2026 tarihinde yazıldığı hâliyle durur; güncel liste
`### Ek, 4 Aralık 2026: izin verilen öge listesi daraltıldı (KOŞUDAN ÖNCE)` ekinde ve `K-229` kaydında ilan
edilir.

### Ek, 4 Aralık 2026: dilim 2 içe alımında kısmi okuma yasağından sapma (SONUÇ GÖRÜLDÜKTEN SONRA)

**Tarih düzeltmesi, 13 Aralık 2026.** Başlık ilk olarak 3 Aralık 2026 diye tarihlendi. Eki depoya getiren commit
`173a155`, tarihi 4 Aralık 2026 19:12 +0300. Metin 3 Aralık 2026'da yazıldı; bu commit 4 Aralık 2026'da, yazar ve
committer kimliği düzeltilen dal commit'leri yeniden yazılırken yerine geçti (`K-230`). Depoda yalnız bu yeniden
yazılmış commit durur.

Dilim 2 içe alımının doğrulaması ve dal soy doğrulaması, kısmi okuma kuralının izin verdiği üç ögenin ötesinde
toplamlar bastı; ayrıntılı rakam bu ekte tekrarlanmıyor. Görülenler üç tane.

Birincisi, içe alım doğrulaması kayıttaki tabloların eski ve yeni satır sayılarını yazdı. Eklenen satırlar o
oturumun otuz dört epizodu ve ön kontrol epizoduydu; farklar o oturumun adım, eylem ve kalkan sayılarını bütün
koşullar birlikte verir, koşula ya da tohuma göre vermez.

İkincisi, dal soy doğrulaması dört görev yayımının commit zamanlarını bastı; bunlar görev başına duvar saati
süresini okunur kılar, koşula ya da tohuma göre süreyi okunur kılmaz.

Üçüncüsü, üçüncü ögeyi iki taraf bağımsız gördü: içe alan taraf yayımda basılmış iki birikimli ortalama süreden
oturum ortalamasını bir kez çıkardı; orkestra eden inceleyici de aynı çıkarımı yaptı. İnceleyici ayrıca dört
yayımın commit zamanlarını platform API'siyle dal ucunu doğrularken gördü. Hiçbir rakam koşula ya da tohuma göre
değildi; hiçbiri dosyaya, deftere, rapora ya da commit iletisine yazılmadı.

Tasarım, görev sırası, adım tavanları, koşullar ve analiz bundan sonra bu çıktılara göre değişmedi. Yukarıdaki
ekin kuralı geçerli: sonucu görmüş bir karar verilmez.

Bu yol kapatıldı. İçe alım doğrulaması artık yalnız sıfır fark kararı ve evet-hayır cevapları
basıyor. Dal soy doğrulaması commit kimliği ve ebeveyn kimliğini karşılaştırıyor, tarih yazdırmıyor.
Yayım özeti ortalama süre satırını kaldırıyor (`K-229`, ön kayıt A.7 güncellemesi). Kaydı `S-98`.

### Ek, 28 Aralık 2026: tırmanma tetiği ateşledi ve izlenmedi, faz 2 koşulmuyor (İLAN EDİLMİŞ SAPMA, SONUÇ OKUNDUKTAN SONRA)

28 Ağustos ekinin tetiği, `Y-1`'in bootstrap aralığı sıfırı dışlayamazsa örneklemin büyütüleceğini söylüyor.
Onaylayıcı analiz 28 Aralık 2026'da bir kez koştu (`K-242`). `Y-1`'in farkı 103 görevde +1,59 model çağrısı,
aralığı −1,21 ile 4,26. Aralık sıfırı içeriyor, yani tetik ateşledi.

Kullanıcının kararı şu: tetik izlenmiyor, örneklem büyütülmüyor ve faz 1 olumsuz sonuç olarak raporlanıyor.
`Y-1`'in hükmü "hipotez desteklenmemiştir" olarak kalıyor.

Bu bir sapma ve sonuç görüldükten sonra alındı. Tetik tam bu durum için, sonuç görülmeden yazılmıştı. Onu
izlememe kararı sonucu bilen birinin kararı. Aşağıdaki gerekçeler bunu değiştirmiyor (`S-102`).

1. Nokta kestirimi ters yönde: kartlı kol daha çok çağrı kullandı. Aralık sıfırı içerdiği için yönün kendisi
   gösterilmiş değil.
2. Hacmi eşleşen kontrole karşı bir içerik etkisi görülmedi. `Y-6`'nın ikinci dalı 101 görevde +2,28, aralığı
   −0,76 ile 5,26.
3. İki kolun da çözdüğü 45 görevde koşullu verimlilik küçük: −0,27 çağrı, tabanın aynı görevlerdeki ortalaması
   olan 15,62'nin %1,7'si. Bu ikincil bir ölçü ve sonuca göre seçilmiş görevlerden geliyor (A.3). Aynı ölçü
   alakasız kola karşı 39 görevde −1,18 çağrı, 15,00'in %7,9'u. Yüzdeler analizin çıktısında yok, karar yazılırken
   kayıttan hesaplandı. İki yüzde de sonuç okunduktan sonra türetildi ve hiçbiri hüküm vermiyor.
4. İlan edilen fiyat, 400-557 görev, başka bir sorudan geliyor: ezberleme kapısını okunur kılmaktan (`K-149`,
   `K-168`). `Y-1`'in o boyda ayırt edileceğini söylemiyor. Büyütme ayrıca bugüne kadar dokunulmamış
   `test_challenge` bölmesini harcardı.

Faz 2 koşulmuyor. `skills` ve `failures` koşulları koşmayacak. `Y-4`, `Y-5` ve `Y-6`'nın ikinci okuması
(`skills` – `irrelevant_retrieval`) bu yüzden hiçbir zaman okunmayacak. A.4 faz 2'yi bütçeye bağlamıştı; burada
onu durduran faz 1'in sonucu, bütçe değil.

Bu kararla bazı sorular cevapsız kalıyor. A.8'in terk kriteri `Y-4` ve `Y-5`'e dayanıyor; hata indeksi ve beceri
derleyicisi bu kurala göre ne terk edildi ne aklandı. A.4'ün toplanabilirlik varsayımı sınanmadı.

Analizin hiçbir sayısı ve hiçbir hükmü değişmiyor. Tetiğin metni yukarıda olduğu gibi duruyor. Hiçbir parametre
değişmedi, yani ayar bütçesine (A.9) giren bir şey yok.

Kaydı `K-243`, sınırlaması `S-102`.

## A.8 Mekanizma başına terk kriteri

Kural şu: kapsama yeterliyken ve indeks ilan edilen asgari boyuttayken sadece hatalar koşulu etki göstermiyorsa,
hata indeksi mekanizma olarak terk edilir, yeniden ayarlanmaz. Aynısı beceri derleyicisi için de geçerli.

"Asgari boyut" getirilebilir kalıp sayısıdır, indeks satırı sayısı değildir. Aradaki fark ölçüldü: indeksin en sık
kalıbı (`GET api_docs.api_descriptions`, 150 hata) hiçbir görev tarafından getirilemiyor, çünkü altyapı
uygulamaları getiricide düşüyor (K-86, S-48). 15 satırlık indeksin getirilebilir boyutu 14. Getirilemeyen
satırlarla dolu bir indeks yeterli görünür ve mekanizmayı haksız yere aklar.

Aynı kural kütüphaneye de uygulanıyor: kütüphane boyutu getirilebilir beceri sayısı.

## A.9 Ayar bütçesi ve değişiklik türü taksonomisi

Kurulum verisini gördükten sonra kaç parametre revizyonuna izin verildiği önceden yazılıyor. Bütçe tükendikten
sonra olumsuz sonuç parametreler hakkında değil tasarım hakkında bir sonuçtur.

Tüketilen dört revizyon şunlar:

| # | Revizyon | Ne değişti |
|---|---|---|
| 1 | Tavan çapası | Referans çözüm uzunluğundan doğrulayıcının beklediği çağrı sayısına, sonra `metadata.num_api_calls`'a (K-11, K-44) |
| 2 | Soğuk rejim | Isınmış rejim tekdüze olmadığı için epizot öncesi boşaltmaya geçildi (K-21) |
| 3 | Ön koşul eşiği | "Taban etkisinde mi" tanısından sansür/başarı temelli ölçüte (K-53, K-58) |
| 4 | Model ailesi | Qwen2.5-Coder ön koşulu geçemedi, aile yeniden seçiliyor (A-06, K-61) |

Her değişiklik üç türden birine giriyor ve yalnız birincisi bütçeden düşüyor:

| Tür | Bütçeden düşer mi | Örnek |
|---|---|---|
| Ayar: ölçümü değiştiren bir parametrenin değeri veriye bakılarak değişiyor | **Evet** | Tavan çapası, ön koşul eşiği |
| Düzeltme: ölçülen bir arıza gideriliyor, hedef değer değil doğruluk | Hayır | Durma kuralının kimlik tanımı (S-25), çıktı bütçesinin ortamdan alınması (S-30) |
| Tesisat: ölçülen hiçbir niceliği değiştirmiyor | Hayır | Kayıt vekilinin kurulması, CI'a kurulum eklenmesi |

Ayrım keyfi olmasın diye tek bir ölçütü var: değişiklik ölçülen bir sayıyı hedef alarak mı yapıldı, yoksa bir
arızayı gidermek için mi. Bir düzeltmenin ölçülen sayıyı değiştirmesi onu ayar yapmıyor; bir değişikliği ayar yapan
şey niyetin sayıya bakması.

Bütçenin sayısı hâlâ yazılmadı ve bu bir boşluk. Sayı konmadan "tükendi" hükmü verilemez, yani kural işlemez. Bu
belge o sayı konmadan donmuş sayılmıyor.

### Ek, 25 Eylül 2026: ayar bütçesi sıfır

Bu ek bütçenin sayısını 0 olarak ilan ediyor. Deney ilan edilen yapılandırmayla koşuyor; ilandan sonra hiçbir
parametre veriye bakılarak değişmiyor ve ölçümü tanımlayan bir şeyin değişmesi koşuyu durduruyor.

Böylece ön kaydın donmamış tek alanı doluyor. Bölüm A'nın girişi bu belgenin o sayı konmadan donmuş sayılmadığını
yazıyordu; sayı konduğu için Bölüm A bu tarihten itibaren donmuş.

Yukarıdaki dört revizyon bu sayı yokken ve hiçbir mekanizma sonucu görülmeden yapıldı; sıfır onları geriye dönük
aşılmış bir bütçe yapmıyor. Sıfır bu ekten sonrasını sayıyor: bütçe ilan anında tükenmiş sayılıyor. Yukarıdaki kural
da böylece hemen işliyor: deneyin olumsuz bir sonucu parametreler hakkında değil tasarım hakkında bir sonuç.

Bu ilan, deney verisini gördükten sonra ayar yapma imkânını bütünüyle düşürüyor. Veriye bakılarak
değiştirilemeyecek olanlar, bugünkü değerleriyle: değer eşiği (`min_expected_saving` 1), koşul sayısı sınırı (yok),
doğrulanmamış hata kartları (açık), slotlar (5 beceri, 5 hata), tavan kuralı (`min(max(2 × çapa, 20), 150)`), durma
eşiği (40), çıktı bütçesi (4000), sıcaklık (0,2), madencilik eşikleri (boşluk 2, destek 3) ve teslim edilen
kütüphane ile indeks. Taksonominin ayar sınıfı kapanıyor. Düzeltme ve tesisat sınıfları kapanmıyor, ama ölçümü
tanımlayan bir yola dokunan bir düzeltme koşuyu durduruyor ve devamı yeni bir ilan istiyor.

Bugün bunu zorlayan üç mekanizma kurulu ve bu ek onlara dayanıyor:

- Kirli ağaç kapısı (`K-76`): ölçümü tanımlayan yollarda (`config/`, getirici, kart biçimi, koşucu, derleyici,
  indeks, kayıt şeması ve diğerleri) commit'lenmemiş bir değişiklik varken koşu başlamıyor.
- Devam denetimi (`S-31`, `K-76`): bir koşunun yazılmış künyesindeki commit ile şimdiki commit arasında ölçümü
  tanımlayan bir yol değiştiyse devam reddediliyor; bir koşul alanı farklıysa da.
- İlan edilen koşul denetimi (`K-136`): koşudan önce ilan edilen değerler ile koşunun kullanacağı değerler
  karşılaştırılıyor.

Açık kalan bir nokta var: kirli ağaç kapısının bir kaçış bayrağı var (`--allow-dirty-tree`; künye "dirty" diye
yazıyor ama koşu başlıyor). Deneyin ilan edilen komutu bu bayrağı taşımamalı; bunun denetimi deneyin koşul
tablosuyla birlikte kurulacak.

### Ek, 23 Kasım 2026: kilit dosyası ölçümü tanımlayan yollarda (KOŞUDAN ÖNCE)

Kullanıcının kararıyla, yukarıdaki ekin saydığı üç mekanizma ilk `dny` epizodundan önce `uv.lock`'u da kapsıyor
(`K-208`). Kilit epizodun içinde koşan paketlerin sürümlerini sabitliyor: AppWorld'ün sunucusu, HTTP istemcileri ve
model istemcisinin taşıma katmanı. `K-207` bunlardan sekizini deneyden önce güncelledi ve o gün hiçbir kapı bunu
görmedi (`S-85`).

Bunun sonucu şu: deneyin ilk epizodundan sonra kilit değişirse sürücü duruyor, değişikliğin iki yanındaki dilimler
havuzlanmıyor ve devam yeni bir ilan istiyor. Commit'lenmemiş bir kilit değişikliği varken koşu başlamıyor.

Taksonomide bu değişiklik tesisat: ölçülen hiçbir niceliği değiştirmiyor, yalnız hangi değişikliğin koşuyu
durduracağını genişletiyor. Bütçeden düşmüyor. Deney verisi yokken yapıldı.

### Ek, 30 Kasım 2026: faz 1'in ortasında ölçümü tanımlayan bir yol değişti, dilimler havuzlanıyor (DİLİM 2'NİN ORTASINDA, SONUÇ OKUNMADAN)

Dilim 2'nin 57. epizodunda (`83a7951_3`, `irrelevant_retrieval`, tohum 0) model bir API parametresi olarak bytes
verdi. Durdurma kuralının kimliği parametreleri `json.dumps` ile yazıyordu ve durdu. Hata belirlenimli, üç koşuda
aynı hücrede tekrarlandı. O hücrenin bir epizodu yok (`K-220`).

Kullanıcının kararıyla serileştirme düzeltiliyor ve dilimler düzeltmenin iki yanında havuzlanıyor (`K-219`). Bu,
yukarıdaki ekin kuralının bir istisnası: ölçümü tanımlayan bir yol (`src/zihin/recording_agent.py` ve yeni
`src/zihin/parameter_text.py`) deneyin ilk epizodundan sonra değişti. İstisnanın şartı ve dayanağı şu: kayıttaki her
parametre metni yeni fonksiyonla bayt bayt aynı yazılıyor, kurulan kayıtta 28.944 metin, üç seride 42.005 metin, 0
fark. Düzeltmeden önce yazılmış hiçbir epizot farklı yazılmazdı.

Düzeltme önceden çöken epizotların kaydedilmesine izin veriyor. Düzeltmeden sonra kaydedilebilen epizotların kümesi
öncekinden geniş (`S-92`). Sürücü düzeltmeden sonraki her epizodu `path_change_accepted` ile kaydediyor, yani
düzeltmenin iki yanı kayıtta ayrı.

Sahip yayımın üç satırını gördü: biten görev 104'ün 16'sı, yazılan epizot 930'un 146'sı, ortalama süre bütün koşullar
birlikte 166,8 s. Bunlar kısmi okuma ekinin izin verdiği üç şey. Koşula göre hiçbir şey hesaplanmadı ya da görülmedi.

Taksonomide bu değişiklik tesisat: bir epizodun ölçülen hiçbir niceliğini değiştirmiyor, bir epizodu kaydedilebilir
yapıyor. Bütçeden düşmüyor.

### Ek, 30 Kasım 2026: ölçümü tanımlayan yolun ikinci değişikliği, parametre metni toplam (DİLİM 2'NİN ORTASINDA, SONUÇ OKUNMADAN)

Kullanıcının kararıyla parametre metni toplam oluyor (`K-223`): JSON'un yazamadığı bytes dışındaki her değer yalnız
türünün adıyla yazılıyor ve hiçbir epizot bir parametrenin türü yüzünden durmuyor. Bu, ölçümü tanımlayan bir yolun
(`src/zihin/parameter_text.py`) deneyin ilk epizodundan sonraki ikinci değişikliği. Dilimler bu değişikliğin iki
yanında da havuzlanıyor.

Dayanağı şu: kayıttaki her parametre metni yeni fonksiyonla bayt bayt aynı yazılıyor, kurulan kayıtta ve öbür iki
seride 42.005 metin, 0 fark, 0 ayrıştırılamayan. Hiçbir saklanmış satır bytes işaretini (`b64'`)
ya da tür işaretini (`obj'`) taşımıyor. Değişiklikten önce yazılmış hiçbir epizot farklı yazılmazdı.

Kabul kalıcı bir bayrakla yapılmıyor. Kabul edilen değişiklikler `zihin.declared.ACCEPTED_PATH_CHANGES`'te yol ve git
blob kimliği çiftleri olarak bildiriliyor (`K-222`). Sürücü bildirilmemiş her farkta duruyor. Her epizot
`path_change_accepted` taşımaya devam ediyor.

Toplam metin, önceden kaydedilemeyen epizotların kümesini bytes'ın ötesine genişletiyor (`S-92`). Yalnız türüyle
yazılan bir değerde ayrılan iki çağrı tek bir kimliği paylaşıyor (`S-95`).

Taksonomide bu değişiklik de tesisat: bir epizodun ölçülen hiçbir niceliğini değiştirmiyor, bir epizodu
kaydedilebilir yapıyor. Bütçeden düşmüyor.

## A.10 Bölme kullanımı ve dokunulan görevler

Biriktirme train, dev ve kullanılmayan normal test görevlerinden yapılıyor. Değerlendirme normal testten; örneklem
biriktirmede temsil edilen uygulamalarla sınırlı.

Zorluk bölmesi bütün ve dokunulmamış kalıyor, biriktirme oradan yapılmıyor. Elimizdeki tek gerçekten görülmemiş
uygulama verisi o.

Kurulumda dokunulan görevler değerlendirme örnekleminden çıkarılıyor, biriktirme havuzunda kalabilirler. Sayıları
ölçüldü ve kimlikleri `results/touched-tasks.json` içinde:

| Bölme | Dokunulan görev |
|---|---|
| train | 13 |
| dev | 0 |
| test_normal | **45** |
| test_challenge | **0** |

Zorluk bölmesinin sıfır olması tesadüf değil, kuralın kendisi.

### Ek, 25 Eylül 2026: liste kayıttan üretiliyor; dört görev çıktı, train doksana çıktı

Yukarıdaki tablo değişmedi; 28 Ağustos'ta ölçülen buydu. Kural da değişmedi: kurulumda dokunulan görev değerlendirme
örnekleminden çıkıyor. Değişen, listenin nereden geldiği. Liste elle yazılmıştı ve kayıttan geride kalmıştı; artık
kayıttan üretiliyor ve okunduğu her yerde kayda karşı denetleniyor (`K-166`).

| Bölme | 28 Ağustos | 25 Eylül | Fark |
|---|---|---|---|
| train | 13 | **90** | `bir1` bölmenin tamamını süpürdü |
| dev | 0 | 0 | - |
| test_normal | 45 | **49** | `0a9d82a_1`, `0a9d82a_2`, `0a9d82a_3`, `0de03ea_1` |
| test_challenge | 0 | **0** | - |

Dört görevin geride kalmasının sebebi, listenin bazı koşuları saymamış olması. Bu dördünü uçtan uca demo, üç kollu
kart koşusu ve karşılaştırılabilirlik koşusu koştu; `0de03ea_1`'i on iki epizotla, üç koşulda, kartlı kol dahil. Liste
bu koşulardan sonra yazıldı ama onları saymadı. Dördü de değerlendirme örneklemindeydi, `0de03ea_1` eylem tabakasında.

`test_normal`'dan kalan değerlendirme örneklemi 123 → 119. Tabakalara dağılımı `results/task-types.json`'da; A.5'in
ekine ayrı bir tarihli ek düşülüyor.

Kural `train` için bir kısıt koymuyor (dokunulan görev biriktirme havuzunda kalabilir), yani `train`'in doksana
çıkmasının biriktirmeye etkisi yok. Etkisi örneklem büyütme yolunun havuzunda: `scripts/setup/measure_sample_size.py`
genişleme havuzundan dokunulan görevleri her bölmede çıkarıyor ve `train`'in payı 65 → 0. Havuz 623 → 557 eylem
görevi: `test_normal` 104, `test_challenge` 408, `dev` 45. `K-149`'un (b) yolunun istediği 500 bu havuzda hâlâ var;
`test_normal` ile `test_challenge` birlikte 512.

Zorluk bölmesi sıfır. Kayıtta o bölmeden tek bir epizot bile olursa yükleyici artık reddediyor.

### Ek, 25 Eylül 2026: deney sınırı `dny`

Yukarıdaki kural değişmedi, sınırı yazıldı. "Kurulumda dokunulan görev" (K-166'nın ifadesiyle "deney öncesi her
koşu") bundan sonra "`dny` dışındaki her koşu" demek. Deneyin koşuları `dny` önekini taşıyor (kurulum protokolü
§19) ve dokunma sayılmıyor; kural sınırı bilmeseydi deneyin ilk epizodu değerlendirme örneklemini boşaltırdı.

Bu sınır iki şart getiriyor. `dny` epizotları listenin dışında kaldığı için onları yükleyici ayrıca denetliyor: görev
değerlendirme örnekleminde olmalı ve koşu bir ön kontrol olmamalı. Deneye ait ama ölçüm olmayan koşular `dnyk`
önekiyle koşuyor ve dokunma sayılıyor (`K-178`).

## A.11 Ölçek ekseni yorum tablosu

Dört olası şekil için yorum ölçümden önce yazılıyor. Sonradan yorum yasak.

| Şekil | Ne demek |
|---|---|
| Düz | Etki model boyutundan bağımsız; biriken deneyim boyutla ikame edilmiyor. İkinci soruya cevap "hayır, ortadan kalkmıyor". |
| Düşen | Etki boyut büyüdükçe azalıyor; mekanizma modelin kendi yeteneğiyle ikame ediliyor. İkinci soruya cevap "evet, kalkıyor" ve birincil hücrenin en büyük noktada seçilmiş olması bu yüzden en zor durum. |
| Yükselen | Etki boyut büyüdükçe artıyor; büyük model derlenmiş deneyimi daha iyi kullanıyor. Beklenmiyor ve çıkarsa açıklama gerektirir, çünkü küçük modelin daha çok yardıma ihtiyacı olduğu varsayımıyla çelişir. |
| Ters U | Ortada tepe; en küçük nokta mekanizmayı kullanamayacak kadar zayıf, en büyük nokta ihtiyaç duymayacak kadar güçlü. Üç noktayla ayırt edilmesi zor ve bu ölçekte onaylayıcı sayılmıyor. |

Üç nokta bir eğrinin şeklini belirlemeye yetmiyor; tablo yorum disiplinini sağlıyor, istatistiksel bir iddia
kurmuyor.

### Ek, 20 Ağustos 2026: eksene dördüncü nokta

Yukarıdaki ilan değişmedi. Bu bir ek; özgün metin olduğu gibi duruyor ve tablo aynı tablo.

Ölçek eksenine dördüncü nokta girdi: `qwen2.5-coder:14b-instruct-q4_K_M`. Karar K-133'te, gerekçesiyle.

Eklenmesinin nedeni şu: bant taraması eksenin üç noktasının birden taban etkisine yapıştığını ölçtü:
1.5B, 3B ve 7B, üçünde de ikili başarı sıfır. S-14 bu durumu pilottan önce öngörmüş ve kuralı
yazmıştı: en küçük nokta tabana yapışırsa eksen yukarı kaydırılır. Ama aynı kayıt telafinin neden
yapılamayacağını da yazıyordu: *"14B 8 GB'a sığmadığı için yukarı doğru telafi yok."* Engel
donanımdı, tasarım değil. Colab'ın GPU'su o engeli kaldırdı.

Bu nokta KEŞİFSEL, çünkü sıfırlar görüldükten sonra seçildi, yani veri güdümlü. Ne kadar iyi çıkarsa çıksın
onaylayıcı sayılmıyor. Yukarıdaki dört şekil tablosu dört noktayla da onaylayıcı olarak ayrılamıyor; disiplini
sağlıyor, iddiayı kurmuyor.

Aile kilidi değişmiyor: dört nokta da `qwen2.5-coder`, dördü de `q4_K_M`. Eksenin ölçtüğü şey boyut; aile ya da
kuantalama değişseydi eksen iki değişkeni birden taşırdı. Bu kilit açılmadı.

Ortam farkından bir şart doğuyor. 14B yerel makinede koşamıyor, yani bu nokta başka bir GPU'da ölçülecek. Sunucunun
istenen yapılandırmayı gerçekten koşturup koşturmadığı koşudan önce ölçülüyor (kurulum protokolü §15.3). İstenen ile
etkin tutmazsa koşu yine yapılıyor ama sonuç "yerelle karşılaştırılamaz" diye etiketleniyor.

**Düzeltme, 25 Eylül 2026: `S-14` yukarı uzatmaya izin vermemişti.** Yukarıdaki "`S-14` bu durumu pilottan önce
öngörmüş ve kuralı yazmıştı — en küçük nokta tabana yapışırsa eksen yukarı kaydırılır" aktarımı aşırıydı ve
silinmiyor. `S-14`'ün kuralı aşağı daralmaydı (eksen 3B ve 7B'ye iner); yukarı yol aynı kayıtta donanım yüzünden
açıkça kapalıydı. Colab o engeli kaldırdı, ama uzatma `S-14` tarafından önceden yetkilendirilmiş değil: sonradan,
kullanıcının açık onayıyla alınmış bir karar (`K-133`'ün 25 Eylül ekleri). Bu, noktanın keşifsel etiketini
değiştirmiyor, güçlendiriyor: seçim hem sıfırlardan sonra hem de önceden yazılmış bir kural olmadan yapıldı.

### Ek, 25 Ağustos 2026: eksene beşinci nokta

**Tarih düzeltmesi, 26 Ağustos 2026.** Bu ek ilk yazıldığında 21 Ağustos 2026 diye tarihlendi ve o tarih kayıtta yok.
Eki depoya getiren commit `e2e40dd`, tarihi 25 Ağustos 2026 14:06 UTC; ilan ettiği koşu `b32c`, künyesindeki ilk
epizot 25 Ağustos 2026 18:55 UTC. Yani ilan koşudan dört saat kırk dokuz dakika önce yapıldı, dört gün önce değil.
"Koşudan önce ilan edildi" iddiası ayakta duruyor ama payı bu kadar ve yanlış tarih onu olduğundan geniş
gösteriyordu. Bu sessizce düzeltilmedi, çünkü bir ön kaydın değeri tarihlerinin `git log` ile doğrulanabilir
olmasında ve doğrulanabilirlik yanlışın da yazılmasını gerektiriyor.

Yukarıdaki ilan ve bir önceki ek değişmedi. Bu ikinci bir ek.

Eksenin beşinci noktası `qwen2.5-coder:32b-instruct-q4_K_M`. Karar K-137'de, şartları kurulum protokolü §16'da,
koşudan önce.

Eklenmesinin nedeni şu: 14B Colab'ın L4'ünde 3/30 verdi, yani bant sıfırdan çıktı. Bir üst nokta,
bandın büyüklükle nasıl davrandığını gösterebilecek tek şey. Yeni bir kilit açılmıyor: yerel donanım
kilidi 14B ile zaten açılmıştı.

Bu nokta da KEŞİFSEL; sıfırlar görüldükten sonra seçildi. Beş nokta da bir eğrinin şeklini onaylayıcı olarak
belirlemeye yetmiyor; yukarıdaki dört şekil tablosu disiplini sağlıyor, iddiayı kurmuyor.

Aile kilidi burada da değişmiyor: beş nokta da `qwen2.5-coder`, beşi de `q4_K_M`.

Önceden ilan edilen yorum protokol §16.5'te, üç dalıyla: sıfırdan büyük, sıfır ve hiçbirine uymayan. Sıfır çıkması
daha ilginç sayılıyor ve bu, sonuç görüldükten sonra değil şimdiden yazılı.

Bu nokta A100'de (Ampere 8.0) ölçülecek; eksenin diğer noktaları Ada 8.9 kartlarda ölçüldü. İstenen yapılandırmanın
gerçekten koştuğu koşudan önce okunuyor; tutmazsa sonuç "yerelle karşılaştırılamaz" diye etiketlenir.

## A.12 Dış inceleme

Dış inceleme kaydı `docs/10-external-review.tr.md` içinde. Dosya henüz konmadı; içerik proje sahibinde ve bu bölüm
dosya geldiğinde ona atıf verecek biçimde bırakıldı.

---

# Bölüm B: Kurulum fazının madde kayıtları

Aşağıdakiler mekanizma yol haritasının maddeleri koşmadan önce yazıldı; her birinin altında sonradan gelen sonuç ayrı
başlıkta duruyor.

## Madde 3: Derleyici v0 ve `skills` tablosu

Bu kayıt, derleyici henüz yazılmamışken ve hiçbir beceri üretilmemişken yazıldı.

### Korpusun ölçülmüş sınırları

Beceriler yalnız başarılı epizotlardan madencileniyor (`docs/06-skill-language.tr.md`). Seri 2'de:

| | |
|---|---|
| Toplam epizot | 105 |
| **Geçen epizot** | **22** |
| **Geçen epizotların farklı görev sayısı** | **20** |
| İki kez geçen görev | `024c982_1`, `024c982_3` |

Destek farklı görev üzerinden sayıldığı için görev desteğinin tavanı 20. Örüntülerin çoğunun tek görevde kalması
bekleniyor; bu bir arıza değil, korpusun küçüklüğünün doğrudan sonucu.

### Beklenti 1: giriş ailesi uygulama başına parçalanacak

Kimlik doğrulama dizisi (supervisor'dan parola, `auth/token`, jetonla çağrı) 22 geçen epizodun 22'sinde var (16'sında
bir, 5'inde iki, 1'inde üç `auth/token` çağrısı).

Ama tek bir yüksek destekli aile olarak çıkmayacak, çünkü `POST spotify.auth/token` ile `POST venmo.auth/token` farklı
çağrılar, aynı çağrının farklı argümanı değil. Uygulama adı çağrı kimliğinin parçası, argüman değil. Ölçülmüş
parçalanma:

| Uygulama | Destek (farklı görev) |
|---|---|
| venmo | 7 |
| spotify | 6 |
| phone | 5 |
| simple_note | 5 |
| file_system | 1 |
| todoist | 1 |
| **herhangi bir auth (birleşim)** | **20** |

Yani "her görevde var" doğru, ama derleyicinin göreceği en yüksek giriş desteği 20 değil, 7.

### Beklenti 2: en yüksek destekli örüntü giriş değil, belge okuma olacak

Destek-20 taşıyan üç tekil çağrı var ve üçü de keşif: `GET api_docs.api_descriptions`,
`GET supervisor.account_passwords`, `GET api_docs.api_doc`. Uzunluk alt sınırı iki olduğu için tekil çağrılar beceri
olmuyor, ama bitişik çiftlerde de aynı desen sürüyor:

| Destek | Çift |
|---|---|
| 12 | `api_descriptions -> account_passwords` |
| 10 | `api_descriptions -> api_doc` |
| 10 | `api_doc -> account_passwords` |
| 6 | `account_passwords -> spotify.auth/token` |

Bu sayılar bitişik çiftlerden; madencilik boşluk kısıtıyla çalışıyor, dolayısıyla gerçek destekler bu sayıların
alt sınırı.

Burada ilan edilen bir risk var: derleyicinin bulacağı en yüksek destekli örüntü, görev yetkinliği yerine iskelenin
kendi keşif davranışı olabilir.

Sonuç görülmeden verilen karara göre salt okuma örüntüleri kütüphaneye girmiyor (K-75). Etki soneki boş olan örüntüler
madencileniyor ama ayrı bir sınıf olarak (*keşif öneki*) ayrı raporlanıyor, birincil kütüphaneye girmiyor, getiriciye
verilmiyor. Gerekçesi `SKILL_SPEC.md` içinde; asıl olan üçüncüsü: alakasız getirme kontrolü evrensel boilerplate'i
ayıramıyor, çünkü uygulama-bağımsız bir boilerplate'in alakasız sürümü yok. Kütüphaneye alınırsa ölçülen kazancın bir
kısmı hiçbir kontrolle ayrılamaz.

Bulgu kaybolmuyor: keşif öneki kendi başına raporlanacak. Boilerplate önbelleklemesi bir kazanç
olarak iddia edilecekse ayrı ve açıkça etiketli olur.

Bu karar aşağıdaki üç yorumun sayımını değiştiriyor. "Eşikleri geçen beceri sayısı" yalnız `kind == "skill"`
kayıtlarını sayıyor. Keşif önekleri o sayının dışında ve ayrı bir satırda raporlanıyor.

### Beklenti 3: en değerli beceri mekanik kimlik doğrulama olacak

Bu korpusta derlenmeye değer en anlamlı beceri, zayıf modellerin tam olarak beceremediği mekanik kimlik doğrulama
dizisi. Anlatı olarak da tutarlı: dizi her görevde gerekli, tamamen mekanik ve hata payı yüksek.

Parçalanma bunu zayıflatmıyor, biçimini değiştiriyor: bir "giriş" becerisi yerine uygulama başına giriş
becerileri.

### Üç sonucun yorumu

Bu yorumlar sonuç görülmeden yazılıyor.

1. Üç ya da daha çok beceri eşikleri geçerse: ilerle ve raporla.

2. Yalnız giriş ailesi geçerse: bu, korpus çeşitliliği hakkında bir bulgudur, mekanizma hakkında değil. Beceri sayısı
   neyse odur ve öyle raporlanır.

3. Hiçbiri geçmezse: eşikler 20 görevlik bir korpus için yüksek demektir. Dürüst hamle eşik duyarlılığını raporlamak,
   yani eşik değiştikçe beceri sayısının nasıl değiştiğini göstermek; sayı tutturmak için eşiği düşürmek değil.

### İki sınır, şimdiden yazılı

"Üç ile beş gerçek beceri" bir hedef, taahhüt değil. Eşiği o sayıya ulaşmak için düşürmek, vekili doğrulayıcısına
uydurmanın aynısı olurdu; K-70'te yapılmayan şey tam olarak buydu ve %75,5'i anlamlı kılan da odur.

Korpusu büyütmek ayrı bir karar; kendiliğinden gelen bir sonraki adım değil. Önce 20 görevle koşulacak, sonuç
getirilecek, sonra bakılacak.

---

## Madde 3: sonuç

*Aşağıdaki bölüm derleyici koştuktan sonra yazıldı. Yukarıdaki hiçbir satıra dokunulmadı.*

İkinci yorum gerçekleşti. Öncü yapılandırmada (boşluk 2, destek 3, koşudan önce seçilmişti) birleşme sonrası 4 beceri
çıktı ve dördü de giriş ailesinden:

| Destek | Etki soneki | Kaç örüntüden birleşti |
|---|---|---|
| 8 | `POST venmo.auth/token` | 19 |
| 7 | `POST spotify.auth/token` | 7 |
| 5 | `POST simple_note.auth/token` | 4 |
| 5 | `POST phone.auth/token` | 8 |

Bu, korpus çeşitliliği hakkında bir bulgu, mekanizma hakkında değil. Beceri sayısı neyse odur ve eşik düşürülmedi.

Beklenti 1 doğrulandı: giriş ailesi gerçekten uygulama başına parçalandı ve en yüksek destek 8 çıktı, 20 değil.

Beklenti 2 doğrulandı ve karara bağlandı. En yüksek destekli örüntü gerçekten iskelenin keşif davranışıydı; K-75 onu
keşif öneki sınıfına ayırdı, K-80 ise iskelenin tamamlama çağrısını beceri gövdesinden çıkardı.

Beklenti 3 biçim değiştirerek doğrulandı. En değerli beceri sınıfı mekanik kimlik doğrulama oldu, ama tek bir "giriş
becerisi" olarak çıkmadı, uygulama başına dört ayrı beceri olarak çıktı.

Eşik duyarlılığı, birleşme sonrası beceri sayısıyla:

| Boşluk \ Destek | 2 | 3 | 4 | 5 | 6 | 8 | 10 |
|---|---|---|---|---|---|---|---|
| 0 | 8* | 4 | 4 | 3 | 2 | 0 | 0 |
| 2 | 11* | **4** | 4 | 4 | 2 | 1 | 0 |
| 5 | 35* | 7 | 4 | 4 | 2 | 1 | 0 |

`*` aramanın sınıra dayandığı ve sonucun eksik olduğu hücreler.

Sayı destek 3–5 aralığında ve boşluk 0–5 aralığında 4'te sabit. Bu istikrar, sayının bir eşik seçiminin artefaktı
olmadığını gösteriyor.

Tek istisna, boşluk 5 / destek 3'te hayatta kalan üç ortam eylemi becerisi; üçü de
`venmo.payment_requests` içeriyor ve destekleri 3. Daha geniş bir boşluk `payment_requests`
çağrısını daha uzaktaki bir çağrıyla eşleştirmeye izin verdiği için asgari uzunluk şartı sağlanıyor.
Üçünün etki sonekleri farklı (`payment_requests` tek başına, `phone.auth + payment_requests`,
`venmo.auth + payment_requests`), dolayısıyla birleşmiyorlar; tasarımın kendi notu bunu öngörüyor:
aynı hedefe farklı etkiyle varan diziler v1'de ayrı kalıyor.

Son koşulların dördü de ölçülebilir, dördü de boş. Sebebi ölçüldü ve olgu: `auth/token` 213 tek çağrılı adımda sıfır
durum farkı üretiyor. Giriş jeton üretiyor, satır üretmiyor (S-41).

### Dört becerinin ikisi kimlik doğrulamanın zor kısmını çözüyor

Bir giriş becerisi, kimlik okumasını gövdesinde taşıyorsa parolayı kendisi getiriyor. Taşımıyorsa çağıranın parolayı
zaten bilmesi gerekiyor ve beceri yalnız bir model çağrısı kazandırıyor.

| Beceri | Destek | Kimlik okuması gövdede | `password` |
|---|---|---|---|
| `venmo.auth/token` | 8 | **hayır** | serbest parametre |
| `spotify.auth/token` | 7 | evet | bağlı |
| `simple_note.auth/token` | 5 | evet | bağlı |
| `phone.auth/token` | 5 | **hayır** | serbest parametre |

En yüksek destekli beceri en zayıfı. Pilot iddiası bu ayrımla kurulacak: "dört giriş becerisi" değil, "ikisi kimlik
bilgisini kendi getiren dört giriş becerisi".

### Değer eşiği uygulanmamıştı, duyarlılığı ölçüldü

Şartnameye göre asıl filtre beklenen tasarruf: `(uzunluk − 1) × görev desteği ×
başarı oranı`. Değeri hiç seçilmedi (K-50) ve derleyici bugüne kadar yalnız destek ve asgari uzunluk üzerinden
filtreliyordu. Yani yukarıdaki dört sayısı değer filtresi öncesi.

Başarı oranı v0'da yapı gereği 1: beceriler yalnız geçen epizotlardan madencileniyor. Çarpan, becerilerin çağrılma
sicili biriktikten sonra anlam kazanacak.

Formülün payı ölçüldü ve bir uçta abartıyor. Model çağrısı adım demek, API çağrısı değil; iskele bir
adımda birkaç çağrı yapabiliyor.

| Beceri | Çağrı | Adım (medyan) | `(L−1)×d` | `(adım−1)×d` |
|---|---|---|---|---|
| venmo | 2 | 2 | 8 | 8 |
| **spotify** | **3** | **2** | **14** | **7** |
| simple_note | 7 | 7 | 30 | 30 |
| phone | 5 | 5 | 20 | 20 |

Dörtte üçünde aynı; spotify becerisinde formül tasarrufu iki katına çıkarıyor, çünkü o üç çağrı iki adımda yapılmış.

Aşağıdaki duyarlılık ızgaraları boşluk 2 için; satır değer eşiği, sütun destek eşiği.

Şartnamenin formülüyle:

| eşik | d≥3 | d≥4 | d≥5 | d≥6 |
|---|---|---|---|---|
| 0–8 | **4** | 4 | 4 | 2 |
| 10–14 | 3 | 3 | 3 | 1 |
| 16–20 | 2 | 2 | 2 | 0 |
| 25–30 | 1 | 1 | 1 | 0 |
| 40 | 0 | 0 | 0 | 0 |

Adım tabanlı tasarrufla:

| eşik | d≥3 | d≥4 | d≥5 | d≥6 |
|---|---|---|---|---|
| 0–4 | **4** | 4 | 4 | 2 |
| 8 | 3 | 3 | 3 | 1 |
| 10–20 | 2 | 2 | 2 | 0 |
| 25–30 | 1 | 1 | 1 | 0 |

Dört sayısı yalnız eşik ≤ 8 (formül) ya da ≤ 4 (adım tabanlı) için geçerli. Destek eşiğinin aksine değer eşiği sayıyı
hızla düşürüyor, yani bu parametre sonucun asıl belirleyicisi.

İlk düşen, kimlik okumasını taşımayan `venmo` becerisi. İki bağımsız ölçüt (kendi kimlik bilgisini getirme ve beklenen
tasarruf) en yüksek destekli beceride aynı yöne bakıyor.

Eşik, sonuca bakarak seçmemek için seçilmedi ve tabloya yazılırken filtrelenmiyor: beklenen tasarruf bir sütun olarak
saklanıyor ve eşik okuma anında uygulanıyor. Böylece seçilmemiş bir sayı kayda gömülmüyor.

---

## Madde 6: Kart jeton bütçesi

Bu kayıt kart biçimi yazılmadan önce yazıldı. Bütçeler ve geçme kuralı ölçümden önce verildi ve olduğu gibi alındı.

Beceri kartının bütçesi yedi alan ve ≤180 jeton, hata kartının bütçesi beş alan ve ≤120 jeton.

Geçme kuralı da sonucu görmeden kondu: taşan kart varsa biçim yanlış demektir, bütçe değil, ve düzeltmesi bu maddenin
içinde. Kural bir yorum serbestliği bırakmıyor: bütçeyi yükseltmek bir seçenek olarak yazılmadı.

Ölçümün nasıl yapılacağı da önceden yazılı: modelin kendi tokenizer'ıyla ve gerçek kartlara karşı. Bayt sayısından
türetilmiş bir kestirim geçerli sayılmıyor, çünkü sınanan şey bir jeton bütçesi.

## Madde 6: sonuç

Ölçülen değerler (`results/card-tokens.json`; veri setinde `card_tokens`):

| Kart | Sayı | Jeton | Bütçe | Aşan |
|---|---|---|---|---|
| Beceri | 4 | 78–122, medyan 88 | ≤180 | **0** |
| Hata | 14 | 36–48, medyan 42 | ≤120 | **0** |

Alan sayısı beceride 7, hatada 5; hepsinde. Biçim düzeltmesi gerekmedi.

Bütçenin bolluğu da bir bulgu. En büyük beceri kartı bütçesinin %68'ini kullanıyor ve o kart yedi çağrılık gövdesiyle
kütüphanenin en uzunu. Bütçe bu kütüphane için bağlayıcı değil; bağlayıcı hâle gelmesi ya çok daha uzun gövdeler ya da
alan başına düzyazı gerektirirdi. İkincisi kasten yok, renderer öğüt yazmıyor (K-87).

Ölçekle ilgili tek soru kapandı. Ölçek ekseninin üç modeli her kart için aynı jeton sayısını veriyor, yani "180 jeton"
tek bir sayıyı adlandırıyor ve bütçe modele göre yeniden yazılmak zorunda değil.

---

## Madde 7: Uçtan uca demo: ayrıştırma ile kullanma ayrı ölçülüyor

Bu kayıt demo koşulmadan önce, hiçbir kartlı epizot yokken yazıldı.

İki ayrı ölçüm var, çünkü model kartı ayrıştırabilir ve yine de yok sayabilir. Kartın bağlama girdiğini göstermek,
kullanıldığını göstermiyor; tek bir "demo çalıştı" cümlesi ikisini birbirine karıştırırdı.

| Ölçüm | Nasıl | Modele bakıyor mu |
|---|---|---|
| Giriş | Blok prompt dosyasının içinde bayt bayına; iki prompt yalnız blok kadar farklı; künye özetleri farklı | Hayır, mekanik |
| Kullanım | Karttaki dizi çağrı dizisinde geçiyor mu, ve kartsız koşuda ne oluyor | Evet |

Eşleştirilmiş taban zorunlu; ölçümün geçerliliği buna bağlı. Eşleşen bir dizi tek başına hiçbir şey
söylemiyor: kütüphanedeki dört becerinin dördü de giriş ve model giriş çağrılarını kartsız da
yapardı. Bu yüzden her görev iki kez, kartlı ve kartsız koşuyor (aynı seed, aynı model, aynı soğuk
rejim) ve karşılaştırma epizot çiftleri üzerinden yapılıyor.

Eşleşme kısıtı kartın üretildiği kısıtın aynısı: boşluk 2 (K-81). Daha gevşek bir arama kartla
ilgisi olmayan bir diziyi de eşleşme sayardı.

Dört olası sonucun yorumu, sonuç görülmeden yazıldı:

1. Blok girmediyse mekanizma bozuk ve kullanım sorusu anlamsız. Betik bu durumda sıfırdan farklı çıkıyor; bu bir ölçüm
   değil, arıza.
2. Blok girdi ve yörüngeler birebir aynıysa kart yok sayıldı. Bu bir başarısızlık değil, bir sonuç:
   kartın içeriği bu modelde davranışı değiştirmiyor. Pilotun mekanizma koşullarının bu modelde
   taban koşulundan ayrışmayacağını da önceden söyler.
3. Blok girdi, yörünge değişti ve gövde eşleştiyse kart kullanıldı. Kazanç iddiası yine yok (demo üç görev ve başarı
   ölçmüyor), ama mekanizmanın davranışa ulaştığı gösterilmiş olur.
4. Blok girdi, yörünge değişti ama gövde eşleşmediyse kart davranışı başka bir yoldan değiştirdi. Bu
   en dikkatli okunması gereken hâl: bağlama fazladan metin koymak da yörüngeyi değiştirir ve o fark
   mekanizmanın değil hacmin sonucu olabilir. Ayrımı yalnız `irrelevant_retrieval` koşulu verebilir
   (K-29, S-19) ve o koşul demoda koşmuyor.

Demo bir pilot değil ve olmayacak. Ön koşul kapısı ateşledi, taban sıfır çözüyor, birincil metrik tanımsız. Üç görev
seçiliyor ve seçim ölçütleri koşudan önce yazılı: kütüphanenin madencilendiği görevlerden olmayacak, en az bir beceri
kartı alacak, tek uygulama adlandıracak. Sıra görev kimliğine göre.

### Seçim ölçütüne dördüncü madde eklendi: farklı senaryo

Ölçütlerdeki bir kusur koşu sırasında bulundu ve kaydı burada. Yukarıdaki üç ölçüt kimliğe göre sıralandığında ilk üç
eşleşme `0a9d82a_1`, `0a9d82a_2`, `0a9d82a_3` çıktı: aynı senaryonun üç varyantı, aynı uygulama (`simple_note`), aynı
kart. "Üç görev" diye yazılan şey tek bir kartın üç kez sınanmasıydı ve başka kartların davranışı hakkında hiçbir şey
söylemezdi.

Bunu düzeltmek için artık her görev farklı senaryodan seçiliyor. AppWorld kimliği `senaryo_varyant`
biçiminde, yani ayrım mekanik ve seçim hâlâ deterministik.

Koşmuş epizotlar silinmedi. İlk iki varyantın dört epizodu kayıtta duruyor ve raporda senaryo içi tekrar olarak ayrı
etiketli: aynı kart, aynı uygulama, farklı varyant. Bu bir bonus
gözlem, düzeltilmiş demonun parçası değil.

Burada bir sonucu görüp ölçütü değiştirmek söz konusu değil. Ölçüt sonuç sayısına bakılarak değişmedi; değişme sebebi
seçimin niyetini karşılamaması ve niyet ("üç görev") ölçütten önce yazılıydı. İkisi de bu ayrım için burada duruyor.

### Beşinci yorum eklendi: soru sorulamayan hâl

Dört yorumun öngörmediği bir hâl gerçekleşti. `0a9d82a_1`'de iki kol da hiç çağrı üretmedi: yirmi
adımın yirmisi yürütme hatası. İkinci yorum ("yörüngeler birebir aynıysa kart yok sayıldı") bu
duruma uyar görünüyor, çünkü iki boş dizi eşit. Ama uymuyor.

İki boş dizinin eşitliği bir kimlik iddiası değil. Model hiç eylem üretmediyse kartın davranışı
değiştirip değiştirmediği sorulamıyor; "değiştirmedi" demek, ölçülmemiş bir şey hakkında olumlu bir
iddia olur. Ayrım K-79'un ayrımının aynısı: *ölçüldü, değişim yok* ile *ölçülemedi* ayrı şeyler ve
karıştırılmaları bir kez düzeltildi.

Eklenen beşinci yorum şu: iki kol da eylem üretmediyse kullanım sorusu o görevde sorulamaz ve görev "yok sayıldı"
sayılmaz. Veri dosyasında `answerable` alanı bunu taşıyor; özet ikisini ayrı sayıyor.

Yerel 7B'nin hiç çağrı üretmemesi beklenmedik de değil: kayıtlı 59 7B epizodunun 14'ünde (%24) sıfır çağrı var. Eksik
olan yorumdu, olgu sürpriz değildi.

Beceri yürütücüsü yok, yani atomiklik sınanmıyor. Kart çağrı dizisini yazıyor, model o diziyi
kendisi yapıyor. `06-skill-language.tr.md`'nin atomik yürütmesi, kırılan becerinin yapılandırılmış
dönüşü ve üç kapılı suç atfı bu demoda yok; sınanan şey kartın içeriğinin davranışa ulaşıp
ulaşmadığı.
