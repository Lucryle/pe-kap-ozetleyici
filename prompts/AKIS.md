# KAP Bildirim Asistanı: prompt akışı

Kullanıcı bir hisse kodu ve tarih aralığı seçer ya da serbest bir soru sorar. Sistem dört adımda çalışır (prompt zincirleme):

1. **Getir (araç çağırma):** Model, `prompts/araclar.json` içindeki `bildirim_ara` ve `bildirim_getir` araçlarıyla ilgili bildirimleri KAP'tan çeker.
2. **Sınıflandır (few-shot + yapılandırılmış çıktı):** Her bildirim `siniflandirici.txt` ile türüne ve olası önemine göre etiketlenir. Çıktı JSON'dur.
3. **Özetle (rol verme + yapılandırılmış çıktı):** `ozetleyici.txt` her bildirimi yatırımcının anlayacağı dille 3 maddede özetler.
4. **Soru-cevap (RAG):** Kullanıcının sorusu, getirilen bildirim metinleriyle birlikte `soru_cevap.txt`'ye gider. Cevap yalnızca bu metinlere dayanır ve kaynak gösterir.

Her prompt'un iki sürümü var: `prompts/v1/` (sade, sıfır örnekli temel sürüm) ve `prompts/v2/` (teknikli sürüm). Kodu `kap_asistani/zincir.py` çalıştırır. Araç çağıran ajan için `ajan.txt` kullanılır.

Kullanılan teknikler ve ödevdeki karşılıkları:

| Teknik | Nerede | Neden |
|---|---|---|
| Rol verme (role prompting) | Tüm sistem promptları | Tutarlı, sade ve tarafsız bir dil |
| Örnekle yönlendirme (few-shot) | Sınıflandırıcı | Türler arasındaki ince farkları göstermek |
| Yapılandırılmış çıktı (JSON) | Sınıflandırıcı, özetleyici | Arayüzün çıktıyı doğrudan kullanabilmesi |
| Prompt zincirleme | Getir, sınıflandır, özetle, cevapla | Her adımı ayrı test edip iyileştirebilmek |
| Belgeden bilgi çekme (RAG) | Soru-cevap | Uydurma bilgiyi engellemek |
| Araç çağırma (tool calling) | Getir adımı | Güncel veriyi modelin kendisi istesin |

Karşılaştırma planı: her prompt için v1 (sade, tekniksiz) ve v2 (teknikli) sürüm aynı test setinde çalıştırılır, sonuçlar `python -m evals.calistir` ile `sonuclar/karsilastirma.md` dosyasına yazılır, sonra `evals/README.md`'deki tabloya aktarılır. Bu, ödevdeki "prompt optimizasyonu" (15 puan) ve "test" (15 puan) kısımlarını karşılar.

Veri kaynağı: yalnızca kap.org.tr'deki kamuya açık bildirimler. Araçların arkasında iki kaynak var: sentetik örnekler (`KAP_KAYNAK=ornek`) ve KAP'ın herkese açık PDF adresinden indirilmiş 16 gerçek bildirim (`KAP_KAYNAK=gercek`). Canlı KAP araması bilerek yok (bkz. README, "Veri"). Hiçbir kurumun iç verisi kullanılmaz.
