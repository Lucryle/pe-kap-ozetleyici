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


def test_sirket_adiyla_arama():
    sonuc = kap_kaynak.bildirim_ara("deneme gıda", "2026-11-01", "2026-12-31")
    assert {b["no"] for b in sonuc} == {"900101", "900102"}


def test_kisa_ad_her_seyle_eslesmez():
    assert kap_kaynak.bildirim_ara("A", "2026-01-01", "2026-12-31") == []


def test_gercek_kaynak_indirilen_metinleri_kullanir(tmp_path, monkeypatch):
    monkeypatch.setenv("KAP_KAYNAK", "gercek")
    monkeypatch.setattr(kap_kaynak, "GERCEK_METINLER", tmp_path)
    (tmp_path / "1658008.txt").write_text("MİA birleşme metni", encoding="utf-8")
    sonuc = kap_kaynak.bildirim_ara("MIATK", "2026-09-01", "2026-09-30")
    assert [b["no"] for b in sonuc] == ["1658008"]
    detay = kap_kaynak.bildirim_getir("1658008")
    assert detay["metin"] == "MİA birleşme metni"
    assert detay["baglanti"] == "https://www.kap.org.tr/tr/Bildirim/1658008"


def test_gercek_kaynak_metin_yoksa_acik_hata(tmp_path, monkeypatch):
    monkeypatch.setenv("KAP_KAYNAK", "gercek")
    monkeypatch.setattr(kap_kaynak, "GERCEK_METINLER", tmp_path)
    with pytest.raises(kap_kaynak.KaynakHatasi):
        kap_kaynak.bildirim_ara("MIATK", "2026-09-01", "2026-09-30")


def test_gercek_kunye_her_vakayi_kapsar():
    from evals import kap_indir
    kunye = {b["no"] for b in json.loads(kap_kaynak.GERCEK_KUNYE.read_text(encoding="utf-8"))}
    assert kunye == {str(no) for no in kap_indir.bildirim_nolari()}
