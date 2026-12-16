"""Türkçe metin karşılaştırma ve JSON ayıklama yardımcıları."""
import json
import re


def kucult(metin: str) -> str:
    """Türkçe harfleri doğru küçültür (İ -> i, I -> ı)."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def icerir(metin: str, parca: str) -> bool:
    return kucult(parca) in kucult(metin)


def json_ayikla(metin: str):
    """Model çıktısından ilk JSON nesnesini çıkarır. Bulamazsa None döner.

    v1 promptlarında JSON zorlanmadığı için model çıktıyı ``` blokları içinde
    ya da açıklamayla birlikte verebilir. Bu fonksiyon o durumları da dener.
    """
    metin = metin.strip()
    try:
        return json.loads(metin)
    except (json.JSONDecodeError, ValueError):
        pass
    blok = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", metin, re.S)
    if blok:
        try:
            return json.loads(blok.group(1))
        except json.JSONDecodeError:
            pass
    bas, son = metin.find("{"), metin.rfind("}")
    if bas != -1 and son > bas:
        try:
            return json.loads(metin[bas : son + 1])
        except json.JSONDecodeError:
            return None
    return None
