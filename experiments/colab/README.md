# Colab'da koşturma

Defter: `zihin-colab.ipynb`. Şartlar ve önceden ilan edilmiş yorum:
`experiments/setup-protocol.tr.md` §15.

> ## Defter her oturumda depodan açılıyor
>
> Drive'a kaydedilmiş bir kopya kullanılmıyor. Tek kaynak deponun içindeki
> `experiments/colab/zihin-colab.ipynb` dosyası.
>
> Sebebi ölçüldü: Drive'a kaydedilen bir kopya kaydedildiği anda donuyor. Bir kopya birleşmiş bir dalı
> çekmeye devam etti; o daldan sonra eklenen dosyalar temiz kurulumda yoktu. Arıza kendini
> `FileNotFoundError` diye adlandırdı, yani "bu dosya hiç yazılmadı" gibi okundu. Depodaki defter düzeltildi,
> ama düzeltme koşan esere ulaşmadı.
>
> Kaydedilmiş bir kopya kullanılırsa hiçbir düzeltme ulaşmaz. Depodaki defterin doğruluğunu denetleyen test
> (`tests/test_colab_ref.py`) deponun dosyasını okuyor; Drive'daki kopya o denetimin öznesi değil (`S-69`).
>
> Defteri açmak için aşağıdaki doğrudan bağlantıyı ya da Colab'da **Dosya → Not defteri aç → GitHub** yolunu
> kullanın. Colab "Drive'a bir kopya kaydet" önerirse, o kopya okumak içindir, koşturmak için değil.

---

## Bir kez yapılacak: GitHub jetonu

Colab'ın GitHub yetkilendirmesi bu iş için yetmiyor. O yetkilendirme defteri açmaya yarıyor; depoyu klonlamak
ve sonuçları geri itmek ayrı bir jeton istiyor. İkisi farklı şey ve ilk denemede bu karıştırıldı.

1. <https://github.com/settings/personal-access-tokens/new> adresini açın; jeton türü fine-grained.
2. Repository access: Only select repositories → `zihin`.
3. Permissions → Repository permissions → Contents: `Read and write`.
   Başka izin gerekmiyor.
4. Jetonu oluşturun ve kopyalayın (bir daha gösterilmiyor).
5. Colab'da soldaki anahtar simgesi (Secrets) → **Add new secret**:
   - Name: `GITHUB_TOKEN`
   - Value: kopyaladığınız jeton
   - **Notebook access** anahtarını açın.

Jeton hiçbir dosyaya yazılmıyor, ekrana basılmıyor ve commit'lenmiyor. Adreste de durmuyor: `origin` düz
`https://github.com/` adresi ve depo adı. Jeton defterin süreç ortamında `GITHUB_TOKEN` olarak duruyor, git
onu `GIT_ASKPASS` yardımcısından alıyor (`K-124`). Yardımcı dosyada değişkenin adı var, jetonun kendisi yok.
Oturum sanal makinesi tek kullanıcılı ve oturum bitince yok oluyor.

---

## Defteri açma: iki ayrı yetki, iki ayrı adım

Bu iş iki yetkiye dayanıyor ve ilk denemenin çoğunu ikisinin karıştırılması yedi:

| Yetki | Neye yarıyor | Nerede duruyor |
|---|---|---|
| Colab'ın GitHub yetkilendirmesi | Defteri **açmaya** | Colab ↔ GitHub, bir kez |
| `GITHUB_TOKEN` (yukarıdaki jeton) | Depoyu **klonlamaya**, sonuçları **itmeye** | Colab Secrets |

Biri diğerinin yerine geçmiyor: yetkilendirme olmadan defter açılmıyor, jeton olmadan ikinci bölümdeki klon ve
beşinci bölümdeki itme düşüyor.

Doğrudan bağlantı, yetkilendirme tamamlandıktan sonra çalışıyor:

<https://colab.research.google.com/github/yusuferengerek/zihin/blob/main/experiments/colab/zihin-colab.ipynb>

Adresin içinde dal adı var; dal değişirse bu bağlantı da değişiyor. Dal adı tek yerde, defterdeki `ZIHIN_REF`
varsayılanında duruyor ve bu belgenin onunla aynı adı söylediğini `tests/test_colab_ref.py` denetliyor. Bir
kez ayrıştı: defter birleşmiş bir özellik dalını çekmeye devam etti ve temiz bir Colab kurulumu `main`'de olan
dosyaları eksik gördü.

404 görürseniz yetkilendirme tamamlanmamış demektir, adres doğru. GitHub, özel bir depoyu göremeyen bir isteğe
403 değil 404 döndürüyor. Bu kasıtlı: 403 "burada bir depo var ama giremezsin" demek olurdu ve deponun
varlığını açık ederdi. Yani buradaki "bulunamadı" çoğu zaman "henüz yetkin yok" demek. (403 yerine 404
GitHub'ın belgelenmiş davranışı; bu depoda ölçülmedi. Gözlenen kısım şu: yetkilendirme tamamlanmadan 404
geldi, tamamlandıktan sonra aynı adres açıldı.)

Yetkilendirme şu yolla tamamlanıyor; bu aynı zamanda ikinci açma yolu:

1. Colab'da **Dosya → Not defteri aç**.
2. **GitHub** sekmesi, ve istenirse GitHub'a yetki verin.
3. **"Özel depoları dahil et"** kutusunu işaretleyin.
4. Depo: `yusuferengerek/zihin`, dal: `main`.
5. `experiments/colab/zihin-colab.ipynb`.

Yetkilendirmeden sonra iki yol da çalışıyor.

Sonra **Çalışma zamanı → Çalışma zamanı türünü değiştir → A100 GPU veya G4 GPU**.
Şartlar tablosu (`runtime`, §19.6) A100 ya da G4 diyor; ilan edilen modelin
ölçülen dosyası 19,851 GB ve T4'ün 15360 MiB'ine sığmıyor. Colab seçilen GPU
türünü veremeyip başka bir kart bağlarsa çalışma zamanını silip yeniden deneyin.

---

## Kayıt dalda: her oturum uçtan başlıyor, her görevden sonra yayımlanıyor

Kayıt `colab-sonuclari` dalında duruyor, Drive'da tutulmuyor (`K-224`); Drive isteğe bağlı. Bir sonraki oturumu
Drive'sız açın: ikinci hücrede `MOUNT_DRIVE = False` kalsın. Drive bağlanırsa yalnız AppWorld verisinin
önbelleği oluyor. Bağlanmazsa veri her oturumda kaynağından indiriliyor ve süresi
`results/colab-bootstrap.json`'a yazılıyor (`data_source`, `data_seconds`). O süre henüz ölçülmedi: Drive'sız
ilk oturumda okuyun.

E adımı kaydı dalın ucundan alıyor. Ucun kaydını çalışma zamanının diskine yazıyor, onun ucun blob'u olduğunu
git blob kimliğiyle doğruluyor ve seri denetimini üstünde koşuyor. Geçerse şunu söylüyor:

```
record: colab-sonuclari@9193de6, blob 91c3cd11cd71, 27185152 bytes, dny 146, dnyk 4, in <saniye> s -> ...
episodes: 539 (the merge left 389); prefixes: {...}
the series holds everything the merge left, and the ledger table
series 3: taken from the results branch and verified; resume will skip what is already written
```

- Uzak depoya sorulamazsa, dal yoksa, uç getirilemezse ya da uçtaki kayıt okunamazsa duruyor ve hangisi
  olduğunu yazıyor. Denetim kapalı kalıyor.
- Drive bağlıysa ve bir kayıt tutuyorsa dal kazanıyor. Drive'daki kopya yalnız sayılıp karşılaştırılıyor.
  Geride ya da eşitse "Not used" diyor ve oturum sürüyor. Herhangi bir önekte öndeyse duruyor: Drive dalın
  taşımadığı deney epizotları tutuyor demek. O kopyayı yayımlayın ya da kenara koyun, sonra yeniden başlatın.

Sürücü biten her görevden sonra bütün kaydı dala yayımlıyor: dalın ucunun üstüne, zorla itmeden, kayıttan
yalnız iki satırla (biten görev, yazılan epizot). Çıktıda her görevden sonra bir `published after <görev>: ...`
satırı görünür. GitHub başarılı bir itmede uyarı verirse uyarı onun altında ayrı satırlarda durur
(`warning during the publish: ...`). Çalışma zamanı ölürse en çok o anki görevin epizotları kaybolur. Bir
sonraki oturum uçtan başlar ve yarım görevi tamamlar.

Bir görev yayımı düşerse çıktıda şu satır görünür:

```
  PUBLISH FAILED after <görev> (exit 1), 1 in a row: ... The record is whole on this runtime and the next task's publish carries it. Output: /root/.cache/zihin/failed-episodes/...
```

Dilim sürüyor ve bir sonraki görevin yayımı her şeyi taşıyor. Satırda yazan dosyada yayımın bütün çıktısı
var. Üç yayım üst üste düşerse sürücü görev sınırında `STOPPED: 3 per-task publishes failed in a row` diyerek
duruyor. O zaman jetonu ve ağı denetleyin, beşinci bölümü (yayım) elle çalıştırın, sonra deney hücresini
yeniden çalıştırın.

Arşiv her dilimi `colab-sonuclari` dalından okuyor, doğruluyor ve yerel kaydın yerine koyuyor (`K-209`).

> İşletme kuralı: yayım bir oturumun son işi ve son görev yayımından sonra bir şey değişmediyse yeni bir
> commit açmıyor. Dal elle yeniden yazılmıyor ve zorla itilmiyor.

---

## Çalıştırma sırası: "tümünü çalıştır" DEĞİL

Defterde kasıtlı bir kontrol noktası var: dilim başlamadan önce ortam ölçümüne bakılıyor.

| Sıra | Hücreler | Ne yapıyor |
|---|---|---|
| 1 | 1 → 3 | Drive (isteğe bağlı), jeton kontrolü, klon, önyükleme, **ortam ölçümü** |
| - | **durun ve okuyun** | GPU, VRAM, tam yerleşiklik, yükleme süresi |
| 2 | 4 | Deney, faz 1: bildirilen sıranın sıradaki `--tasks` görevi, her görevde üç tohum ve üç koşul |
| 3 | 5 | Sonuçları `colab-sonuclari` dalının üstüne itme |

Dördüncü hücre kendini de koruyor: ortam ölçümü koşmamışsa ya da model tamamen VRAM'de değilse başlamıyor.
Kontrol noktası insana bırakılmıyor, ama insanın bakması da bekleniyor.

> İşletme kuralı: bir dilim koşarken onu 30 dakikada bir denetleyin. Dördüncü hücrenin çıktısına bakın, son
> epizodun satırı ilerliyor mu ve bir "episode failed" satırı var mı. Dilim 2'nin ilk hatası bir saatten fazla
> fark edilmedi (`K-220`).

Dördüncü hücre bayrak taşımıyor (`K-222`). `--accept-path-change` kaldırıldı. Ölçümü tanımlayan bir yolun
değişikliği yalnız `zihin.declared.ACCEPTED_PATH_CHANGES`'te bildirilen bir blob çiftiyse geçiyor. Sürücü
bildirilen değişiklikleri listeliyor, "going on: every change is a declared pair of blob ids" diyor ve her
epizot bunu `experiment_episodes.path_change_accepted` ile kaydediyor. Başka bir fark sürücüyü yolu ve iki
blob kimliğini adlandırarak durduruyor: o zaman koşuyu başlatmayın, sahibe bildirin.

Düşen bir epizot çıktıda bir `episode failed` satırı ve hemen altında bütün çıktısının yazıldığı dosyanın
yolunu bırakıyor (`K-225`). Dosya deponun dışında, yayıma girmiyor.

**Çalışma zamanı.** G4, High RAM kapalı (`S-93`). İstek bir L4'e düşerse çalışma zamanını
hiçbir hücre koşmadan silin ve yeniden isteyin.

Önyükleme git-lfs'i kendisi kuruyor; Colab imajı artık git-lfs taşımıyor. C2 adımı onu yoksa `apt-get`
ile kuruyor ve sürümünü basıyor (`K-212`). Elle bir hücrede kurmaya gerek yok.

Önyükleme uv'yi de dilim 1'in sürümüne sabitliyor (`K-217`). Sürüm yalnız
`zihin.declared.COLAB_UV_VERSION`'da yazılı. C3 adımı imajın getirdiği uv başka bir sürümse onu `pip` ile
kuruyor, sürümü yeniden soruyor ve PATH'teki uv hâlâ farklıysa duruyor. Bulduğu sürümü, sabiti ve eşitlemenin
`uv_build` sınırı uyarısını basıp basmadığını `results/colab-bootstrap.json`'a yazıyor. Uyarı beklenen bir şey:
`pyproject.toml`'daki sınır faz 1'den sonra yeniden ele alınıyor (`S-89`). Elle uv kurmayın.

Beşinci bölüm dalı uzak depodaki hâliyle okuyor ve yeni commit'i onun üstüne kuruyor: ağaç koşan kod artı
`results/`, zorla itme yok, HEAD yerinde kalıyor (`K-213`). Dalın ucundaki `results/colab-ortam/` dosyaları
yeni ağaca taşınıyor, yani bir oturumun yayımı önceki oturumların ölçümlerini silmiyor (`K-234`). Kayıttan
yalnız iki satır söylüyor: biten görev ve yazılan epizot (ön kayıt A.7, `K-229`). İkinci yayım artık
reddedilmiyor. Sürücü aynı yolu her görevden sonra kullanıyor (`K-224`), bu bölüm oturumun son yayımı. Kayıt
artık sıradan bir dosya. Eski bir oturumdan kalma bir Drive bağı olsaydı yayım ona dokunmazdı (`K-215`).

Oturum kesilirse dördüncü bölümü yeniden çalıştırmak yeterli: yarım dilim önce tamamlanıyor, yazılmış
epizotlar atlanıyor ve bu sınanmış (`tests/test_run_experiment.py`). Dilimin boyutunu Pro+ tahsisine göre siz
seçiyorsunuz. İlk dilim, on görev, 5,0 saat sürdü ve önyükleme 22 dakika (`S-88`).

Dilim 2, 1 Aralık 2026'da tamamlandı (`K-226`). İkinci oturumu ilan edilen A100 yerine G4'te koştu ve bu bir
sapma (ön kayıt A.2'nin 1 Aralık eki, `K-227`). Dilim 3, 15 Aralık 2026'da tamamlandı (`K-232`); `K-231`
ilanının altındaki ilk oturum ve ölçülen kart A100. Dilim 4, 15–16 Aralık 2026 gecesi tamamlandı (`K-233`);
ölçülen kart G4. Dilim 5 ve 6, 24 Aralık 2026'daki oturumlarla tamamlandı (`K-234`). Ölçülen kartlar A100 ve
G4. Dilim 7 ve 8, 25 Aralık 2026'da tamamlandı (`K-235`, `K-236`). Dilim 9, 27 Aralık 2026'da tamamlandı
(`K-237`). Dilim 10 ve 11, 27 ve 28 Aralık 2026'da aynı çalışma zamanında tamamlandı (`K-238`). Ölçülen kart
beşinde de A100. Faz 1'in veri toplaması bununla bitti (`K-239`).

---

## Klon adımı düşerse

İkinci bölüm, git'i çağırmadan önce üç şeyi ayrı ayrı kontrol ediyor ve düşerse hangisinin düştüğünü yazıyor.
Sebebi ölçülmüş: `git clone` en az dört ayrı arızayı aynı `128` çıkış koduyla bildiriyor ve kod hiçbirini
ayırmıyor.

| Gördüğünüz satır | Anlamı | Yapılacak |
|---|---|---|
| `/user -> 401` | Jeton geçersiz ya da süresi dolmuş | Yeni jeton, `GITHUB_TOKEN` güncelle |
| `/repos/... -> 404` | Jeton geçerli, bu depoyu göremiyor | Jetonda `zihin` seçili mi, `Contents` verilmiş mi |
| `... dalı -> 404` | Dal adı yanlış ya da dal itilmemiş | Dal adını kontrol edin |
| `... var ama checkout değil` | Dizin dolu, klon yazamıyor | Hücrenin yazdığı `rm -rf` komutunu koşturun |

Bunların dışında bir şey düşerse git'in kendi cümlesi ekrana geliyor; çıkış kodu tek başına gösterilmiyor.

Jeton hiçbir hata metninde görünmüyor. Komut satırına girmiyor: git onu `GIT_ASKPASS` ile ortamdan okuyor. Bu
bir ölçümün sonucu: önceki biçim jetonu klon adresinde taşıyordu ve klon düşünce Python'un hata izi jetonu tam
metin hâlinde bastı.
