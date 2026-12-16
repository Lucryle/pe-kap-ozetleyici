"""prompts/ klasöründeki sistem promptlarını ve araç tanımlarını yükler."""
import json
from datetime import date
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent / "prompts"
SURUMLER = ("v1", "v2")


def sistem_promptu(ad: str, surum: str) -> str:
    if surum not in SURUMLER:
        raise ValueError(f"Bilinmeyen sürüm: {surum}")
    metin = (KOK / surum / f"{ad}.txt").read_text(encoding="utf-8").strip()
    return metin.replace("{bugun}", date.today().isoformat())


def araclar() -> list:
    return json.loads((KOK / "araclar.json").read_text(encoding="utf-8"))
