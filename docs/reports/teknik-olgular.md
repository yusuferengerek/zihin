# Projenin teknik olguları

Bu dosya projenin atıf verilebilir teknik olgularını çıkarıyor: ne kuruldu, ne ölçüldü, hangi sayı
söylenebilir ve hangi cümle kurulamaz. Sunumu besliyor.

Sayılar tek yerde duruyor; burada manşet değerler ve kaynak dosyaları var.

---

## Bir cümlede

AppWorld üzerinde, derlenmiş becerilerin ve açık bir başarısızlık indeksinin görev çözmek için gereken model
çağrısı sayısını düşürüp düşürmediğini ölçen bir araştırma koşum aracı. Mekanizmalar kuruldu ve çalıştıkları
gösterildi. Hipotez faz 1'de 32B modelle test edildi ve desteklenmedi (`docs/result.tr.md`).

## Ne kuruldu

| Bileşen | Ne yapıyor |
|---|---|
| Kayıt defteri | Yalnız ekleme SQLite şeması, dört düzey, yedi kayıt tablosu artı iki türetilmiş projeksiyon; `UPDATE`/`DELETE` tetikleyiciyle engelli |
| Beceri derleyicisi | Kayıttan kapalı örüntü madenciliği; boşluk kısıtlı dizi eşleme, serbest parametre çıkarımı |
| Hata indeksi | Başarısız çağrılardan kalıp çıkarımı, ayırt edici koşul araması |
| Sembolik getirici | Görev metninden uygulama çıkarımı, kart eşleme; gömme yok (bilerek) |
| Kart biçimi | Yedi alanlı beceri kartı, beş alanlı hata kartı, jeton bütçeli |
| Kalkan | Eylem öncesi yüklem; saf fonksiyon karar, ayrı montaj noktası |
| Sandbox | Kök yetkisiz konteyner, ağsız, salt okunur kök; kayıt konteyner dışında bir loopback vekilinde |
| Koşum aracı | Referans iskeleye dokunmadan kayıt; künye sözleşmesi, devam denetimi, kirli ağaç kapısı |

Ölçek, 28 Aralık 2026 itibarıyla: kütüphane `src/zihin/` altında 8830 satır Python; betikler ve testler
41184 satır. 1117 test, beş CI kontrolü.

## Atıf verilebilir ölçümler

Hepsi makine okunur bir dosyada; parantez içinde kaynak.

Mekanizma ölçümleri:

- Kart jeton bütçeleri sınandı: beceri kartı ≤180, hata kartı ≤120; üç tokenizer aynı sayıyı verdi
  (`results/card-tokens.json`)
- Birleştirilmiş bağlam k=5+5 ile 32K pencereye sığıyor; sabit blok pencerenin %9,7'si (train medyanı
  0,0968) (`results/context-cost.json`)
- Etkin bağlamı jeton penceresi değil, iskelenin karakter tavanı belirliyor: 50000 karakter = 12799 jeton
  (S-47)
- Getirme kapsaması `test_normal`'da 168/168; ölçüm tek boyutlu (`results/retrieval-coverage.json`)
- Kalkanın yanlış pozitif oranı %4,1; uygulama kümesi hata oranı %24,5. İkisi ayrı sayı
  (`results/pilot-dataset.json`)

Ölçümün kendisine dair ölçümler:

- Sandbox katmanı ajanın gördüğü metni değiştirmiyor: üç kol, aynı özet (`results/transparency.json`)
- Vekilin telden kurduğu kimlik kayıtlı kimlikle 5261/5261 eşleşiyor; imzasız kontrol kolunda 1090
  eşleşmiyor (`results/wire-identity.json`)
- Konteynerin ağ yalıtımı iki platformda ölçüldü; dört kipten biri sıfır erişim veriyor
  (`results/container-network.json`)
- Yörünge tekdüzeliği: iki modelde 0/30 ayrışma, Clopper-Pearson tek yanlı %95 üst sınır %4,9 (S-21)
- CI kapsaması: koşan test 365 → 446, bedeli duvar saatinde 26 saniye (`results/ci-kapsam.json`)

Ön koşul kapısı:

- 11 Ağustos 2026'da ateşledi: üç yerel model, otuz görev, 0/30
- Durma kuralı tamamen kapalıyken tekrarlandı: yine 0
- Üç tabakalama denendi, hiçbiri ölçülebilir bant açmadı
- 32B model aynı otuz görevde 11/30 çözdü, dünyayı değiştirmeyi isteyen 25 görevde 7/25. Kapının asgari
  oranı 0,25 ve kapı bu modelle geçiyor (`K-240`)

Deneyin sonucu (`results/phase-one-analysis.json`, `K-242`):

- Kartlı kol 103 görevde tabandan 1,59 fazla model çağrısı kullandı, %95 aralığı −1,21 ile 4,26. Hipotez
  desteklenmedi
- Kartlı kolun alakasız karta göre farkı 101 görevde +2,28, aralığı −0,76 ile 5,26. İçerik hacimden ayırt
  edilemedi

## Kurulamayan cümleler

Sunum bu cümleleri kuramaz; hepsinin sebebi ölçülmüş.

| Kurulamayan | Sebep |
|---|---|
| "Mekanizmalar model çağrısı sayısını %X düşürdü" | Deney bunu göstermedi: kartlı kol 103 görevde 1,59 fazla çağrı kullandı, aralığı −1,21 ile 4,26 (`K-242`) |
| "Kazanç içerikten geliyor, hacimden değil" | Gösterilemedi: alakasız karta göre fark 101 görevde +2,28, aralığı −0,76 ile 5,26 (`K-242`) |
| "Etki model boyutuyla azalıyor" | Ölçek ekseni koşulmadı |
| "DeepSeek V4 Flash 0731, düşünme kapalı, 20/30" | O koşuda düşünme açıktı ve ilan edilen koşul değildi (S-34) |
| "Kütüphane aynı kimlikle yeniden üretilebiliyor" | İçerik üretilebiliyor, kimlik derleyici commit'i taşıdığı için üretilemiyor |

## Projenin ayırt edici yanı: yöntem

Teknik beceriden çok yöntem tarafı ayırt edici. Olgular şunlar:

- Ön kayıt ölçümden önce yapıldı. Hipotez, birincil hücre, estimand, altı kapı ve yorum tablosu koşudan önce
  yazıldı (`experiments/preregistration.md`). Sapmaların listesi `docs/result.tr.md`'nin sonunda.
- Yanlışlama kapıları ve terk kriterleri var. Bir mekanizmanın hangi gözlemle bırakılacağı ve yeniden
  ayarlanmayacağı önceden yazılı (`docs/11-falsification.tr.md`).
- Kapı ateşlediğinde tasarım korundu. Ön koşul kapısı ateşleyince mekanizma sonuçları raporlanmadı ve model
  ailesi yeniden seçildi; eşik oynatılmadı.
- Sınırlamalar numaralandırılıp takip ediliyor. 101 kayıt var (`docs/09-limitations.tr.md`), her biri
  ölçülmüş bir arızadan geliyor.
- Bir kontrol, yakalaması gereken şeyi yakaladığı gösterilmeden kabul edilmiyor. Güvenlik testlerinin her
  biri korumasız kolda başarılı olduğu gösterilerek yazıldı.
- Ölçüm aletinin kendisi sınandı. Kaydedicinin montaj noktası mutasyonla sabitlendi; CI ortamı yerelde
  yeniden üretiliyor ve o kancanın kendisi de ateşlediği gösterilerek kabul edildi.

## Kullanılan teknolojiler

Python 3.11, SQLite, FastAPI/uvicorn (AppWorld'ün sunulan kipi), podman (kök yetkisiz konteyner), Ollama
(yerel model sunumu), pytest, ruff, uv, GitHub Actions.
