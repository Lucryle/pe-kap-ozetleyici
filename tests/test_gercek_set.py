import json
from pathlib import Path

from evals import calistir, kap_indir
from evals.olcutler import puanla
from kap_asistani.semalar import TURLER

KOK = Path(__file__).resolve().parents[1]


def _vakalar():
    return [json.loads(s) for s in (KOK / "evals" / "gercek_vakalar.jsonl").read_text(encoding="utf-8").splitlines() if s.strip()]


def test_gercek_set_her_turu_kapsar():
    vakalar = _vakalar()
    assert len({v["id"] for v in vakalar}) == len(vakalar)
    turler = {v["beklenen"]["tur"] for v in vakalar if v["gorev"] == "siniflandirma"}
    assert turler == set(TURLER)
    assert all(v["kaynak"].startswith("https://www.kap.org.tr/tr/Bildirim/") for v in vakalar)


def test_indirilecek_bildirimler_tekil():
    nolar = kap_indir.bildirim_nolari()
    assert len(nolar) == len(set(nolar)) >= 15


def test_onem_listesi_kabul_edilir():
    vaka = {"senaryo": "gercek", "gorev": "siniflandirma", "beklenen": {"tur": "temettu", "onem": ["dusuk", "orta"]}}
    assert puanla(vaka, {"json": {"tur": "temettu", "onem": "orta"}})["onem_dogru"] == 1
    assert puanla(vaka, {"json": {"tur": "temettu", "onem": "yuksek"}})["onem_dogru"] == 0


def test_metni_olan_vaka_hazirlanir_olmayan_atlanir(tmp_path, monkeypatch):
    monkeypatch.setattr(calistir, "GERCEK_METINLER", tmp_path)
    (tmp_path / "1659698.txt").write_text("Teklif 10.09.2026 - 23.09.2026", encoding="utf-8")
    hazir = calistir.gercek_vakalari_hazirla(_vakalar())
    idler = {v["id"] for v in hazir}
    assert idler == {"G11", "G18"}
    g18 = next(v for v in hazir if v["id"] == "G18")
    assert g18["girdi"]["kaynaklar"].startswith("[1] Teklif")
