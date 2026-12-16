"""Gerçek test vakalarının bildirim metinlerini KAP'tan indirir.

Kullanım:
    python -m evals.kap_indir            # eksik metinleri indirir
    python -m evals.kap_indir --yeniden  # hepsini yeniden indirir

Her bildirim KAP'ın herkese açık PDF adresinden alınır, metne çevrilir ve
evals/gercek_metinler/<bildirim_no>.txt dosyasına yazılır. Bu klasör repoya
girmez (.gitignore). Metinleri repoya koymadan önce KAP'ın kullanım koşullarını
kontrol et. İstekler arasında 2 saniye beklenir.
"""
from __future__ import annotations

import argparse
import io
import json
import time
import urllib.request
from pathlib import Path

KLASOR = Path(__file__).resolve().parent
VAKALAR = KLASOR / "gercek_vakalar.jsonl"
METINLER = KLASOR / "gercek_metinler"
PDF_ADRESI = "https://www.kap.org.tr/tr/api/BildirimPdf/{no}"


def bildirim_nolari() -> list[int]:
    nolar = []
    for satir in VAKALAR.read_text(encoding="utf-8").splitlines():
        if not satir.strip():
            continue
        v = json.loads(satir)
        for no in v.get("girdi", {}).get("kaynak_nolar") or [v["bildirim_no"]]:
            if no not in nolar:
                nolar.append(no)
    return nolar


def pdf_metne(veri: bytes) -> str:
    from pypdf import PdfReader
    okuyucu = PdfReader(io.BytesIO(veri))
    metin = "\n".join((sayfa.extract_text() or "") for sayfa in okuyucu.pages)
    return "\n".join(s.strip() for s in metin.splitlines() if s.strip())


def indir(no: int) -> str:
    istek = urllib.request.Request(PDF_ADRESI.format(no=no), headers={"User-Agent": "kap-ozetleyici-ders-projesi"})
    with urllib.request.urlopen(istek, timeout=30) as cevap:
        veri = cevap.read()
    if not veri.startswith(b"%PDF"):
        raise ValueError("PDF yerine başka bir içerik geldi")
    return pdf_metne(veri)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--yeniden", action="store_true")
    a = p.parse_args(argv)
    METINLER.mkdir(exist_ok=True)
    for no in bildirim_nolari():
        hedef = METINLER / f"{no}.txt"
        if hedef.exists() and not a.yeniden:
            print(f"{no}: zaten var")
            continue
        try:
            metin = indir(no)
        except Exception as e:  # ağ, PDF ya da ayrıştırma hatası
            print(f"{no}: indirilemedi ({e})")
            continue
        hedef.write_text(metin, encoding="utf-8")
        print(f"{no}: {len(metin)} karakter")
        time.sleep(2)


if __name__ == "__main__":
    main()
