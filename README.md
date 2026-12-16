# KAP Bildirim Asistanı

Kamuyu Aydınlatma Platformu (KAP) bildirimlerini sınıflandıran, sade dille özetleyen ve bir şirket hakkındaki soruları bildirimlere dayanarak, kaynak göstererek cevaplayan web uygulaması. Prompt Engineering dersi dönem projesi.

> Uygulama yatırım tavsiyesi vermez. Yalnızca kamuya açık KAP bildirimleri kullanılır.

## Ne yapıyor

- **Bildirim analizi:** Yapıştırılan bildirimin türünü (12 tür) ve önemini bulur, 3 maddelik özet, önemli rakamlar ve terim açıklamaları çıkarır.
- **Şirket asistanı:** "ORNEK'in kasımdaki siparişi ne kadar?" gibi bir soruda model `bildirim_ara` ve `bildirim_getir` araçlarıyla bildirimleri kendisi bulur, okur ve kaynak numarasıyla cevaplar.
- **Test sonuçları:** v1 ve v2 prompt'larının 30 vakalık test setindeki karşılaştırmasını gösterir.

## Kullanılan prompt teknikleri

| Teknik | Nerede |
|---|---|
| Rol verme | Tüm v2 sistem prompt'ları |
| Örnekle yönlendirme (few-shot) | `prompts/v2/siniflandirici.txt` |
| Yapılandırılmış çıktı (JSON şeması) | Sınıflandırıcı ve özetleyici, `kap_asistani/semalar.py` |
| Prompt zincirleme | Sınıflandır, sonra özetle: `kap_asistani/zincir.py` |
| Belgeye dayalı cevap (RAG) | `prompts/v2/soru_cevap.txt` |
| Araç çağırma | `prompts/v2/ajan.txt`, `prompts/araclar.json` |
| Talimat sızdırmaya karşı koruma | Tüm v2 prompt'ları: `<bildirim>` içindeki talimatlar yok sayılır |

Ayrıntılı akış: `prompts/AKIS.md`.

## Kurulum

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
ant auth login                   # ya da .env içine ANTHROPIC_API_KEY yaz
```

## Çalıştırma

> Windows PowerShell'de `KAP_LLM=sahte komut` biçimi çalışmaz. Bu ayarları `.env` dosyasına yazın ya da önce `$env:KAP_LLM="sahte"` komutunu verin.

```bash
streamlit run app.py             # arayüz
KAP_LLM=sahte streamlit run app.py   # internetsiz, ücretsiz deneme (çıktılar anlamsızdır)
pytest                           # birim testleri
python -m evals.calistir --sinir 5   # prompt testleri, önce 5 vakayla
python -m evals.kap_indir        # gerçek KAP vakalarının metinlerini indir
KAP_KAYNAK=gercek streamlit run app.py   # şirket asistanı gerçek KAP bildirimleriyle
python -m evals.calistir         # tam karşılaştırma (v1 + v2, 30 sentetik + 19 gerçek vaka)
```

## Model ve maliyet

- Varsayılan model `claude-opus-5-5`, çaba düzeyi `low`. İkisi de `.env` içinden değiştirilebilir (`KAP_MODEL`, `KAP_EFFORT`).
- Tam test yaklaşık 100 model çağrısı yapar ve ücretlidir. Önce `--sinir 5` ile dene.
- Modelin güvenlik denetimi bir isteği reddederse, istek sunucuda başka bir modelle otomatik tekrarlanır (server-side fallback). Bu özellik Opus 5.5, Opus 5, Sonnet 5.5, Fable 5.1 ve Fable 5.2 modellerinde açıktır (`kap_asistani/llm.py`).

## Veri

- `data/ornek_bildirimler.json` ve `evals/test_seti.jsonl` içindeki bildirimler **sentetiktir**, şirket adları uydurmadır.
- `evals/gercek_vakalar.jsonl` 12 türün hepsini kapsayan 19 gerçek KAP vakası içerir (16 farklı bildirim). Metinleri `python -m evals.kap_indir` KAP'ın herkese açık PDF adresinden indirir. Ayrıntı: `evals/README.md`.
- **Bildirim metinleri repoda yok.** KAP'ın içeriğin yeniden yayımlanmasına dair açık bir kullanım koşulu bulunamadığı için metinler yalnızca yerel olarak indirilir (`evals/gercek_metinler/`, `.gitignore`'da). Repoda yalnızca bildirim numaraları, KAP bağlantıları ve kısa künyeler (`data/gercek_bildirimler.json`) var.
- Şirket asistanı sekmesi `KAP_KAYNAK=gercek` ile bu 16 gerçek bildirim üzerinde çalışır. Şirket adıyla da aranabilir ("Kontrolmatik", "Atlantis").
- **Canlı KAP araması neden yok?** Denenen açık kaynak `kap-client` kütüphanesi (1.2.0) Aralık 2026'da THYAO dahil hiçbir şirketi bulamadı. Ayrıca KAP'ın güvenlik duvarını tarayıcı gibi görünerek (sahte User-Agent) aşıyordu. Bu proje kendini açıkça tanıtan tek bir istemciyle (`kap_indir.py`, istekler arası 2 sn) ve yalnızca kamuya açık bildirimlerle çalışır. Hiçbir kurumun iç verisi kullanılmamıştır.

## Klasörler

```
app.py                 Streamlit arayüzü
kap_asistani/          model bağlantısı, prompt zinciri, KAP veri kaynağı
prompts/v1, prompts/v2 sistem prompt'ları (sade ve teknikli sürüm)
evals/                 test seti, ölçütler, karşılaştırma betiği
tests/                 pytest birim testleri
data/                  örnek bildirimler
sonuclar/              test çıktıları (betik oluşturur)
```

## Teslim kontrol listesi (30 Aralık 2026, 09:00)

- [ ] Gerçek modelle `python -m evals.calistir` çalıştırıldı, tablo `evals/README.md`'ye yazıldı
- [ ] v1'den v2'ye her değişikliğin etkisi raporda açıklandı
- [ ] Rapor repoda (PDF ya da Markdown)
- [ ] Ekran görüntüleri README'de
- [ ] `.env` repoda yok
- [ ] Hocaya e-posta: proje adı, üye adları, öğrenci numaraları, repo bağlantısı (ek dosya yok)

## Ekip

- Mustafa Burak Loğoğlu, 1306230027 (tek kişilik proje)
