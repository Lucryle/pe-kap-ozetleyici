"""Prompt zinciri: sınıflandır -> özetle -> soru-cevap, ve araç çağıran ajan."""
from __future__ import annotations

import json

from . import semalar
from .kap_kaynak import KaynakHatasi, arac_calistir
from .metin import json_ayikla
from .promptlar import araclar, sistem_promptu

AJAN_EN_COK_TUR = 8


def _etiketsiz(metin: str, etiket: str) -> str:
    """Metnin içindeki kapanış etiketini bozar; bildirim metni etiketin dışına taşıp
    kendini sistem talimatı gibi gösteremesin (prompt injection'a karşı)."""
    return metin.replace(f"</{etiket}>", f"</ {etiket}>")


def _bildirim_mesaji(metin: str) -> list:
    return [{"role": "user", "content": f"<bildirim>{_etiketsiz(metin, 'bildirim')}</bildirim>"}]


def siniflandir(llm, metin: str, surum: str = "v2") -> dict:
    """Dönüş: {"ham": model çıktısı, "json": ayıklanan sözlük ya da None}"""
    sema = semalar.SINIFLANDIRMA if surum == "v2" else None
    cevap = llm.olustur(sistem=sistem_promptu("siniflandirici", surum),
                        mesajlar=_bildirim_mesaji(metin), sema=sema)
    return {"ham": cevap.metin, "json": json_ayikla(cevap.metin)}


def ozetle(llm, metin: str, surum: str = "v2") -> dict:
    sema = semalar.OZET if surum == "v2" else None
    cevap = llm.olustur(sistem=sistem_promptu("ozetleyici", surum),
                        mesajlar=_bildirim_mesaji(metin), sema=sema)
    return {"ham": cevap.metin, "json": json_ayikla(cevap.metin)}


def analiz_et(llm, metin: str, surum: str = "v2") -> dict:
    """Zincirin ilk iki halkası: önce tür ve önem, sonra özet."""
    return {"siniflandirma": siniflandir(llm, metin, surum), "ozet": ozetle(llm, metin, surum)}


def cevapla(llm, kaynaklar: str, soru: str, surum: str = "v2") -> str:
    icerik = f"<kaynaklar>\n{_etiketsiz(kaynaklar, 'kaynaklar')}\n</kaynaklar>\n\nSoru: {soru}"
    cevap = llm.olustur(sistem=sistem_promptu("soru_cevap", surum),
                        mesajlar=[{"role": "user", "content": icerik}])
    return cevap.metin


def ilk_arac_cagrisi(llm, soru: str, surum: str = "v2") -> dict | None:
    """Test için: modelin soruya karşılık ilk istediği aracı döndürür, çalıştırmaz."""
    cevap = llm.olustur(sistem=sistem_promptu("ajan", surum),
                        mesajlar=[{"role": "user", "content": soru}], araclar=araclar())
    return cevap.arac_cagrilari[0] if cevap.arac_cagrilari else None


def ajan(llm, soru: str, surum: str = "v2") -> dict:
    """Araç çağırma döngüsü. Dönüş: {"cevap": metin, "adimlar": [araç çağrıları ve sonuçları]}"""
    mesajlar = [{"role": "user", "content": soru}]
    adimlar = []
    for _ in range(AJAN_EN_COK_TUR):
        cevap = llm.olustur(sistem=sistem_promptu("ajan", surum), mesajlar=mesajlar, araclar=araclar())
        if not cevap.arac_cagrilari:
            return {"cevap": cevap.metin, "adimlar": adimlar}
        mesajlar.append({"role": "assistant", "content": cevap.ham_icerik})
        sonuclar = []
        for cagri in cevap.arac_cagrilari:
            try:
                cikti, hata = arac_calistir(cagri["name"], cagri["input"]), False
            except (KeyError, ValueError, TypeError, KaynakHatasi) as e:
                cikti, hata = f"Hata: {e}", True
            adimlar.append({"arac": cagri["name"], "girdi": cagri["input"], "sonuc": cikti, "hata": hata})
            sonuclar.append({"type": "tool_result", "tool_use_id": cagri["id"],
                             "content": cikti, "is_error": hata})
        mesajlar.append({"role": "user", "content": sonuclar})
    return {"cevap": "Asistan izin verilen adım sayısında cevabı bitiremedi.", "adimlar": adimlar}
