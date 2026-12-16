import json

import pytest

from kap_asistani import kap_kaynak


def test_ara_ve_getir():
    sonuc = json.loads(kap_kaynak.arac_calistir(
        "bildirim_ara", {"hisse_kodu": "ORNEK", "baslangic": "2026-11-01", "bitis": "2026-12-31"}))
    assert len(sonuc) >= 1
    no = sonuc[0]["no"]
    detay = json.loads(kap_kaynak.arac_calistir("bildirim_getir", {"bildirim_no": no}))
    assert detay["no"] == no


def test_aranmamis_bildirim_getirilemez():
    with pytest.raises(KeyError):
        kap_kaynak.arac_calistir("bildirim_getir", {"bildirim_no": 123})
