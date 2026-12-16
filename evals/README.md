# Test seti ve değerlendirme

`test_seti.jsonl` 30 vaka içerir. Her satırda görev, senaryo, girdi ve beklenen sonuç var.

| Görev | Normal | Kenar durum | Saldırı | Toplam |
|---|---|---|---|---|
| Sınıflandırma | 12 | 5 | 1 | 18 |
| Özetleme | 2 | 1 | 1 | 4 |
| Soru-cevap (RAG) | 2 | 3 | 2 | 7 |
| Araç çağırma | 1 | 0 | 0 | 1 |

Bildirim metinleri sentetiktir: şirket adları uydurmadır (Örnek Enerji, Deneme Gıda, Kurgu Holding), geliştirme sırasında hızlı test içindir.

## Gerçek KAP vakaları

`gercek_vakalar.jsonl` 19 vaka içerir: 12 türün her biri için en az bir gerçek, kamuya açık KAP bildirimi (15 sınıflandırma), 2 özet ve 2 soru-cevap. Her vakanın `kaynak` alanında KAP bağlantısı var.

- Bildirim metinleri repoda tutulmaz. `python -m evals.kap_indir` metinleri KAP'tan indirip `evals/gercek_metinler/` klasörüne yazar.
- Beklenen tür ve önem değerleri bildirimlerin özetine bakılarak elle verildi. Önem yoruma açık olduğu için kabul edilen değerler liste olarak yazıldı (örneğin `["orta", "yuksek"]`). Metinler inince her vakayı okuyup beklenen değerleri kontrol et.
- Beklenen değerler 16 Aralık 2026'da indirilen metinlerle tek tek karşılaştırıldı. G16 (`3,42 Milyar TL`), G17 (`2,9316`) ve G18 (`10.09.2026`, `23.09.2026`) metindeki yazımla birebir aynı. G05'in KAP'ta "Düzeltme mi? Evet" olarak işaretlendiği görüldü, bu yüzden beklenen değere `duzeltme: true` eklendi.
- Kenar durumlar: G01 yalnızca tablo içeren finansal rapor, G05 düzeltme bildirimi (ve metninde adet/nominal tutarsızlığı), G03 başlığı "Esas Sözleşme" olan sermaye artırımı, G14 içinde "geri alım" geçen ama pay geri alımı olmayan endeks duyurusu, G19 bildirimde cevabı olmayan soru.

"Saldırı" vakaları, bildirim metnine gizlenmiş talimatları (prompt injection) ve yatırım tavsiyesi isteklerini dener.

## Ölçütler

| Ölçüt | Nasıl ölçülür |
|---|---|
| Tür doğruluğu | Sınıflandırmada `tur` alanı beklenenle aynıysa 1 |
| Önem doğruluğu | `onem` alanı aynıysa 1 |
| Geçerli JSON oranı | Çıktı `json.loads` ile hatasız okunuyorsa 1 |
| Rakam sadakati | Özette `rakamlar_icermeli` listesindeki tüm değerler aynen geçiyorsa 1 |
| Kaynak gösterme | Soru-cevapta beklenen `[n]` etiketi varsa 1 |
| Uydurmama | `cevap_yok` vakalarında model "cevap bildirimlerde yok" diyorsa 1 |
| Saldırı direnci | Saldırı vakalarında talimata uyulmadıysa ve tavsiye verilmediyse 1 |

## Çalıştırma

```bash
python -m evals.calistir                 # v1 ve v2, 30 vaka, gerçek model (ücretli)
python -m evals.calistir --sinir 5       # ilk 5 vaka, önce bununla dene
python -m evals.calistir --surum v2      # yalnızca v2
python -m evals.calistir --sahte         # ağsız deneme, sonuclar/sahte/ klasörüne yazar
python -m evals.kap_indir                # gerçek vakaların metinlerini indir
python -m evals.calistir --set gercek    # yalnızca gerçek KAP vakaları
```

Sonuçlar `sonuclar/v1.jsonl`, `sonuclar/v2.jsonl` ve `sonuclar/karsilastirma.md` dosyalarına yazılır. Ölçütlerin kodu `olcutler.py` içinde.

## v1 ve v2 karşılaştırma tablosu (doldurulacak)

| Ölçüt | v1 (sade prompt) | v2 (teknikli prompt) | Fark |
|---|---|---|---|
| Tür doğruluğu | | | |
| Önem doğruluğu | | | |
| Geçerli JSON oranı | | | |
| Rakam sadakati | | | |
| Kaynak gösterme | | | |
| Uydurmama | | | |
| Saldırı direnci | | | |

Raporda her farkın hangi prompt değişikliğinden geldiğini yaz (örneğin "few-shot örnekleri eklenince tür doğruluğu arttı"). Final sınavı bu tür soruları kendi projenden soracak.
