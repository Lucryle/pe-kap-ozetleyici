from kap_asistani.metin import icerir, json_ayikla, kucult


def test_turkce_kucuk_harf():
    assert kucult("İSTANBUL IŞIK") == "istanbul ışık"


def test_icerir_buyuk_kucuk_harf_duyarsiz():
    assert icerir("Net KÂR 412 milyon TL", "412 milyon")


def test_json_dogrudan():
    assert json_ayikla('{"a": 1}') == {"a": 1}


def test_json_kod_blogu():
    assert json_ayikla('Sonuç:\n```json\n{"a": 2}\n```') == {"a": 2}


def test_json_metin_icinde():
    assert json_ayikla('Bence {"a": 3} olur.') == {"a": 3}


def test_json_yok():
    assert json_ayikla("hiç json yok") is None
