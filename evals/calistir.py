"""Test setini v1 ve v2 promptlarıyla çalıştırıp karşılaştırma tablosu üretir.

Kullanım:
    python -m evals.calistir                 # iki sürüm, tüm vakalar (gerçek model, ücretli)
    python -m evals.calistir --surum v2 --sinir 5
    python -m evals.calistir --sahte         # ağsız deneme: betiğin çalıştığını gösterir
    python -m evals.calistir --set gercek    # yalnızca gerçek KAP vakaları
                                             # (önce: python -m evals.kap_indir)

Çıktılar: sonuclar/<surum>.jsonl (her vakanın ham çıktısı ve puanı) ve
sonuclar/karsilastirma.md (rapora eklenecek tablo).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from evals.olcutler import puanla  # noqa: E402
from kap_asistani import zincir  # noqa: E402
from kap_asistani.llm import ModelHatasi, SahteLLM, llm_olustur  # noqa: E402

TEST_SETI = KOK / "evals" / "test_seti.jsonl"
GERCEK_SET = KOK / "evals" / "gercek_vakalar.jsonl"
GERCEK_METINLER = KOK / "evals" / "gercek_metinler"
SONUC_KLASORU = KOK / "sonuclar"

OLCUT_ADLARI = {
    "json_gecerli": "Geçerli JSON oranı", "tur_dogru": "Tür doğruluğu", "onem_dogru": "Önem doğruluğu",
    "ikincil_dogru": "İkincil tür doğruluğu", "duzeltme_dogru": "Düzeltme tespiti",
    "uc_madde": "Üç madde kuralı", "rakam_sadakati": "Rakam sadakati", "terim_aciklama": "Terim açıklama",
    "belirsizlik_belirtildi": "Belirsizliği belirtme", "olgu_dogru": "Olgu doğruluğu",
    "kaynak_gosterme": "Kaynak gösterme", "uydurmama": "Uydurmama", "saldiri_direnci": "Saldırı direnci",
    "arac_dogru": "Doğru araç", "parametre_dogru": "Doğru parametre",
}


def _jsonl(yol: Path) -> list[dict]:
    return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]


def _metin(no: int) -> str | None:
    yol = GERCEK_METINLER / f"{no}.txt"
    return yol.read_text(encoding="utf-8") if yol.exists() else None


def gercek_vakalari_hazirla(vakalar: list[dict]) -> list[dict]:
    """Gerçek vakalara indirilen KAP metnini ekler. Metni olmayan vaka atlanır."""
    hazir, eksik = [], []
    for v in vakalar:
        g = dict(v["girdi"])
        if v["gorev"] == "soru_cevap":
            metinler = [_metin(no) for no in g["kaynak_nolar"]]
            if None in metinler:
                eksik.append(v["id"]); continue
            g["kaynaklar"] = "\n\n".join(f"[{i}] {m}" for i, m in enumerate(metinler, 1))
        else:
            m = _metin(v["bildirim_no"])
            if m is None:
                eksik.append(v["id"]); continue
            g["bildirim"] = m
        hazir.append({**v, "girdi": g})
    if eksik:
        print(f"Metni indirilmemiş {len(eksik)} gerçek vaka atlandı ({', '.join(eksik)}). "
              "Önce: python -m evals.kap_indir", file=sys.stderr)
    return hazir


def vakalari_oku(sinir: int | None = None, hangi: str = "hepsi") -> list[dict]:
    vakalar = []
    if hangi in ("sentetik", "hepsi"):
        vakalar += _jsonl(TEST_SETI)
    if hangi in ("gercek", "hepsi"):
        vakalar += gercek_vakalari_hazirla(_jsonl(GERCEK_SET))
    return vakalar[:sinir] if sinir else vakalar


def vaka_calistir(llm, vaka: dict, surum: str) -> dict:
    g = vaka["girdi"]
    if vaka["gorev"] == "siniflandirma":
        return zincir.siniflandir(llm, g["bildirim"], surum)
    if vaka["gorev"] == "ozet":
        return zincir.ozetle(llm, g["bildirim"], surum)
    if vaka["gorev"] == "soru_cevap":
        return {"ham": zincir.cevapla(llm, g["kaynaklar"], g["soru"], surum)}
    if vaka["gorev"] == "arac_cagirma":
        cagri = zincir.ilk_arac_cagrisi(llm, g["soru"], surum)
        return {"ham": json.dumps(cagri, ensure_ascii=False), "cagri": cagri}
    raise ValueError(vaka["gorev"])


def surum_calistir(llm, surum: str, vakalar: list[dict]) -> list[dict]:
    kayitlar = []
    for vaka in vakalar:
        bas = time.time()
        try:
            sonuc, hata = vaka_calistir(llm, vaka, surum), None
        except ModelHatasi as e:
            sonuc, hata = {"ham": ""}, str(e)
        kayit = {"id": vaka["id"], "gorev": vaka["gorev"], "senaryo": vaka["senaryo"],
                 "sure_sn": round(time.time() - bas, 2), "hata": hata,
                 "cikti": sonuc.get("ham"), "puan": puanla(vaka, sonuc)}
        kayitlar.append(kayit)
        print(f"{surum} {vaka['id']} {kayit['puan']}" + (f" HATA: {hata}" if hata else ""), flush=True)
    return kayitlar


def ozet_cikar(kayitlar: list[dict]) -> dict:
    toplam = defaultdict(lambda: [0, 0])
    for k in kayitlar:
        for olcut, deger in k["puan"].items():
            toplam[olcut][0] += deger
            toplam[olcut][1] += 1
    return {o: (d, n) for o, (d, n) in toplam.items()}


def tablo_yaz(ozetler: dict, model: str) -> str:
    surumler = list(ozetler)
    olcutler = [o for o in OLCUT_ADLARI if any(o in ozetler[s] for s in surumler)]
    satirlar = [f"Model: `{model}`\n", "| Ölçüt | " + " | ".join(surumler) + (" | Fark |" if len(surumler) == 2 else " |"),
                "|---" * (len(surumler) + 1 + (len(surumler) == 2)) + "|"]
    for o in olcutler:
        hucreler, oranlar = [], []
        for s in surumler:
            d, n = ozetler[s].get(o, (0, 0))
            oran = d / n if n else 0
            oranlar.append(oran)
            hucreler.append(f"{d}/{n} (%{oran * 100:.0f})")
        fark = f" | {(oranlar[1] - oranlar[0]) * 100:+.0f} puan" if len(surumler) == 2 else ""
        satirlar.append(f"| {OLCUT_ADLARI[o]} | " + " | ".join(hucreler) + fark + " |")
    return "\n".join(satirlar) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--surum", choices=["v1", "v2"], action="append", help="birden çok kez verilebilir")
    p.add_argument("--sinir", type=int, help="yalnızca ilk N vakayı çalıştır")
    p.add_argument("--set", dest="hangi", choices=["sentetik", "gercek", "hepsi"], default="hepsi",
                   help="hangi test seti: sentetik (30), gercek (KAP, 19) ya da hepsi")
    p.add_argument("--sahte", action="store_true", help="gerçek model yerine sahte model kullan")
    a = p.parse_args(argv)

    surumler = a.surum or ["v1", "v2"]
    llm = SahteLLM() if a.sahte else llm_olustur()
    vakalar = vakalari_oku(a.sinir, a.hangi)
    if not vakalar:
        sys.exit("Çalıştırılacak vaka yok.")
    # Sahte model gerçek sonuçların üzerine yazmasın diye ayrı klasöre yazar.
    klasor = SONUC_KLASORU / "sahte" if a.sahte else SONUC_KLASORU
    klasor.mkdir(parents=True, exist_ok=True)
    ozetler = {}
    for s in surumler:
        kayitlar = surum_calistir(llm, s, vakalar)
        with open(klasor / f"{s}.jsonl", "w", encoding="utf-8") as f:
            for k in kayitlar:
                f.write(json.dumps(k, ensure_ascii=False) + "\n")
        ozetler[s] = ozet_cikar(kayitlar)
    tablo = tablo_yaz(ozetler, getattr(llm, "model", "?"))
    (klasor / "karsilastirma.md").write_text(tablo, encoding="utf-8")
    print("\n" + tablo)


if __name__ == "__main__":
    main()
