"""Yapılandırılmış çıktı (structured output) için JSON şemaları. Yalnızca v2 kullanır."""

TURLER = [
    "finansal_rapor", "sermaye_artirimi", "temettu", "pay_geri_alim", "genel_kurul",
    "yonetici_degisikligi", "sozlesme_yatirim", "birlesme_devralma", "pay_devri",
    "hukuki_surec", "derecelendirme", "diger",
]
ONEMLER = ["yuksek", "orta", "dusuk"]

SINIFLANDIRMA = {
    "type": "object",
    "properties": {
        "tur": {"type": "string", "enum": TURLER},
        "ikincil_turler": {"type": "array", "items": {"type": "string", "enum": TURLER}},
        "onem": {"type": "string", "enum": ONEMLER},
        "duzeltme": {"type": "boolean"},
        "gerekce": {"type": "string"},
    },
    "required": ["tur", "ikincil_turler", "onem", "duzeltme", "gerekce"],
    "additionalProperties": False,
}

_AD_DEGER = {
    "type": "object",
    "properties": {"ad": {"type": "string"}, "deger": {"type": "string"}},
    "required": ["ad", "deger"],
    "additionalProperties": False,
}
_TERIM = {
    "type": "object",
    "properties": {"terim": {"type": "string"}, "aciklama": {"type": "string"}},
    "required": ["terim", "aciklama"],
    "additionalProperties": False,
}

OZET = {
    "type": "object",
    "properties": {
        "baslik": {"type": "string"},
        "maddeler": {"type": "array", "items": {"type": "string"}},
        "rakamlar": {"type": "array", "items": _AD_DEGER},
        "terimler": {"type": "array", "items": _TERIM},
        "belirsizlik": {"type": "string"},
    },
    "required": ["baslik", "maddeler", "rakamlar", "terimler", "belirsizlik"],
    "additionalProperties": False,
}
