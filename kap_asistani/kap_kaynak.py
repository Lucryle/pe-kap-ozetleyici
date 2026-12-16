"""KAP veri kaynağı: modelin çağırdığı bildirim_ara ve bildirim_getir araçlarının arkası.

İki kaynak var (.env içinde KAP_KAYNAK):
- ornek (varsayılan): data/ornek_bildirimler.json içindeki sentetik bildirimler.
- gercek: kap.org.tr'den indirilmiş 16 gerçek, kamuya açık bildirim. Bildirimlerin künyesi
  data/gercek_bildirimler.json içinde. Metinleri `python -m evals.kap_indir` KAP'ın herkese
  açık PDF adresinden indirip evals/gercek_metinler/ klasörüne yazar (repoya girmez).

Canlı KAP araması bilerek yok. Denenen kap-client kütüphanesi çalışmadı ve KAP'ın
güvenlik duvarını tarayıcı gibi görünerek aşıyordu. Ayrıntı: README, "Veri" bölümü.
"""
from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

from .metin import kucult

KOK = Path(__file__).resolve().parent.parent
ORNEK_DOSYA = KOK / "data" / "ornek_bildirimler.json"
GERCEK_KUNYE = KOK / "data" / "gercek_bildirimler.json"
GERCEK_METINLER = KOK / "evals" / "gercek_metinler"
KAP_BAGLANTI = "https://www.kap.org.tr/tr/Bildirim/{no}"

_onbellek: dict[str, dict] = {}


class KaynakHatasi(RuntimeError):
    """Veri kaynağı kullanıma hazır değil (örneğin metinler indirilmemiş)."""


def _kaynak() -> str:
    return os.getenv("KAP_KAYNAK", "ornek")


def _tarih(metin: str) -> date:
    return date.fromisoformat(metin)


def _gercek_bildirimler() -> list[dict]:
    """Metni indirilmiş gerçek bildirimleri künyeleriyle birlikte döndürür."""
    sonuc = []
    for b in json.loads(GERCEK_KUNYE.read_text(encoding="utf-8")):
        yol = GERCEK_METINLER / f"{b['no']}.txt"
        if yol.exists():
            sonuc.append({**b, "metin": yol.read_text(encoding="utf-8"),
                          "baglanti": KAP_BAGLANTI.format(no=b["no"])})
    if not sonuc:
        raise KaynakHatasi("Gerçek bildirim metinleri indirilmemiş. Önce: python -m evals.kap_indir")
    return sonuc


def tum_bildirimler() -> list[dict]:
    if _kaynak() == "gercek":
        return _gercek_bildirimler()
    return json.loads(ORNEK_DOSYA.read_text(encoding="utf-8"))


def _eslesir(b: dict, aranan: str) -> bool:
    """Hisse kodu tam eşleşirse ya da aranan metin şirket adında geçerse True."""
    if b.get("hisse_kodu") and b["hisse_kodu"].upper() == aranan.upper():
        return True
    return len(aranan) >= 3 and kucult(aranan) in kucult(b["sirket"])


def bildirim_ara(hisse_kodu: str, baslangic: str, bitis: str, tur: str | None = None) -> list[dict]:
    aranan = hisse_kodu.strip()
    bas, son = _tarih(baslangic), _tarih(bitis)
    if bas > son:
        raise ValueError("Başlangıç tarihi bitişten sonra olamaz.")
    sonuc = [b for b in tum_bildirimler()
             if _eslesir(b, aranan) and bas <= _tarih(b["tarih"]) <= son]
    for b in sonuc:
        _onbellek[str(b["no"])] = b
    liste = [{k: b[k] for k in ("no", "tarih", "sirket", "konu", "tur_etiketi")} for b in sonuc]
    if tur:
        # Türe uyan yoksa tüm listeyi döndür: model yanlış tür tahmin ettiyse bildirimi kaçırmasın.
        liste = [b for b in liste if b.get("tur_etiketi") == tur] or liste
    return liste


def bildirim_getir(bildirim_no: str) -> dict:
    b = _onbellek.get(str(bildirim_no))
    if b is None:
        raise KeyError(f"{bildirim_no} numaralı bildirim bulunamadı. Önce bildirim_ara çağrılmalı.")
    return {k: b.get(k) for k in ("no", "tarih", "sirket", "konu", "metin", "baglanti")}


def arac_calistir(ad: str, girdi: dict) -> str:
    """Modelin istediği aracı çalıştırır ve sonucu JSON metni olarak döndürür."""
    if ad == "bildirim_ara":
        sonuc = bildirim_ara(girdi["hisse_kodu"], girdi["baslangic"], girdi["bitis"], girdi.get("tur"))
        if not sonuc:
            return "Bu hisse ve tarih aralığında bildirim bulunamadı."
    elif ad == "bildirim_getir":
        sonuc = bildirim_getir(girdi["bildirim_no"])
    else:
        raise KeyError(f"Bilinmeyen araç: {ad}")
    return json.dumps(sonuc, ensure_ascii=False)
