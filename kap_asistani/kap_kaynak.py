"""KAP veri kaynağı.

KAP_KAYNAK=kap ise açık kaynaklı kap-client kütüphanesiyle kap.org.tr'den kamuya açık
bildirimleri çeker. KAP_KAYNAK=ornek (varsayılan) ise data/ornek_bildirimler.json
dosyasındaki sentetik bildirimleri kullanır.

Not: kap-client bağlantısı henüz gerçek veriyle denenmedi. Kullanmadan önce kütüphanenin
kodunu ve KAP'ın kullanım koşullarını kontrol edin.
"""
from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

ORNEK_DOSYA = Path(__file__).resolve().parent.parent / "data" / "ornek_bildirimler.json"
_onbellek: dict[str, dict] = {}


def _kaynak() -> str:
    return os.getenv("KAP_KAYNAK", "ornek")


def _tarih(metin: str) -> date:
    return date.fromisoformat(metin)


def bildirim_ara(hisse_kodu: str, baslangic: str, bitis: str, tur: str | None = None) -> list[dict]:
    hisse_kodu = hisse_kodu.strip().upper()
    bas, son = _tarih(baslangic), _tarih(bitis)
    if bas > son:
        raise ValueError("Başlangıç tarihi bitişten sonra olamaz.")
    if _kaynak() == "kap":
        sonuc = _kap_ara(hisse_kodu, baslangic, bitis)
    else:
        sonuc = [b for b in json.loads(ORNEK_DOSYA.read_text(encoding="utf-8"))
                 if b["hisse_kodu"] == hisse_kodu and bas <= _tarih(b["tarih"]) <= son]
    for b in sonuc:
        _onbellek[str(b["no"])] = b
    liste = [{k: b[k] for k in ("no", "tarih", "sirket", "konu", "tur_etiketi")} for b in sonuc]
    if tur:
        liste = [b for b in liste if b.get("tur_etiketi") == tur] or liste
    return liste


def bildirim_getir(bildirim_no: str) -> dict:
    b = _onbellek.get(str(bildirim_no))
    if b is None:
        raise KeyError(f"{bildirim_no} numaralı bildirim bulunamadı. Önce bildirim_ara çağrılmalı.")
    return {k: b.get(k) for k in ("no", "tarih", "sirket", "konu", "metin", "baglanti")}


def _kap_ara(hisse_kodu: str, baslangic: str, bitis: str) -> list[dict]:
    from kap_client import Kap  # pip install kap-client

    sonuc = []
    with Kap() as kap:
        for d in kap.fetch_disclosures(hisse_kodu, baslangic, bitis):
            sonuc.append({
                "no": str(d.index),
                "tarih": str(d.publish_datetime)[:10],
                "hisse_kodu": hisse_kodu,
                "sirket": d.company_name,
                "konu": d.subject,
                "tur_etiketi": d.disclosure_type,
                # kap-client tam metin değil özet veriyor; tam metin için bağlantıdaki sayfa okunmalı.
                "metin": d.summary or d.subject,
                "baglanti": d.url,
            })
    return sonuc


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
