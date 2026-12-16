"""Model bağlantı katmanı.

İki arka uç var:
- ClaudeLLM: Anthropic API (gerçek model). Kimlik bilgisini ortamdan okur.
- SahteLLM: ağ bağlantısı olmadan testler ve arayüz denemesi için.

Model ve düşünme düzeyi .env dosyasındaki KAP_MODEL ve KAP_EFFORT ile değişir.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Callable

VARSAYILAN_MODEL = "claude-opus-5-5"
# Sunucu tarafı yedek model (server-side fallback) yalnızca bu modellerde var.
_YEDEKLI_MODELLER = {"claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5",
                     "claude-fable-5-1", "claude-fable-5-2"}


class ModelHatasi(RuntimeError):
    """Model cevap vermedi ya da cevap kesildi."""


@dataclass
class Cevap:
    metin: str
    arac_cagrilari: list = field(default_factory=list)  # [{"id", "name", "input"}]
    ham_icerik: list = field(default_factory=list)  # bir sonraki tura geri gönderilecek bloklar
    durma_nedeni: str = "end_turn"


class ClaudeLLM:
    def __init__(self, model: str | None = None, effort: str | None = None):
        import anthropic  # yalnızca gerçek model kullanılırken gerekli

        self._anthropic = anthropic
        self.client = anthropic.Anthropic()
        self.model = model or os.getenv("KAP_MODEL", VARSAYILAN_MODEL)
        self.effort = effort or os.getenv("KAP_EFFORT", "low")

    def olustur(self, *, sistem: str, mesajlar: list, araclar: list | None = None,
                sema: dict | None = None, max_tokens: int = 8000) -> Cevap:
        output_config: dict = {"effort": self.effort}
        if sema is not None:
            output_config["format"] = {"type": "json_schema", "schema": sema}
        istek = dict(model=self.model, max_tokens=max_tokens, system=sistem,
                     messages=mesajlar, output_config=output_config)
        if araclar:
            istek["tools"] = araclar
        try:
            if self.model in _YEDEKLI_MODELLER:
                # Güvenlik sınıflandırıcısı reddederse istek sunucuda başka modelle tekrarlanır.
                yanit = self.client.beta.messages.create(
                    betas=["server-side-fallback-2026-07-01"], fallbacks="default", **istek)
            else:
                yanit = self.client.messages.create(**istek)
        except self._anthropic.AuthenticationError as e:
            raise ModelHatasi("API kimlik bilgisi geçersiz. README'deki kurulum adımlarına bakın.") from e
        except self._anthropic.RateLimitError as e:
            raise ModelHatasi("İstek sınırına takıldı, biraz bekleyip tekrar deneyin.") from e
        except self._anthropic.APIStatusError as e:
            raise ModelHatasi(f"API hatası ({e.status_code}): {e.message}") from e
        except self._anthropic.APIConnectionError as e:
            raise ModelHatasi("API'ye bağlanılamadı. İnternet bağlantısını kontrol edin.") from e
        except TypeError as e:
            # SDK, hiç kimlik bilgisi bulamazsa istek atmadan TypeError fırlatır.
            if "authentication" in str(e):
                raise ModelHatasi("API kimlik bilgisi bulunamadı. `ant auth login` çalıştırın ya da "
                                  ".env içine ANTHROPIC_API_KEY yazın.") from e
            raise

        if yanit.stop_reason == "refusal":
            raise ModelHatasi("Model bu isteği güvenlik nedeniyle reddetti.")
        if yanit.stop_reason == "max_tokens":
            raise ModelHatasi("Cevap uzunluk sınırında kesildi; max_tokens değerini artırın.")
        metin = "".join(b.text for b in yanit.content if b.type == "text")
        cagrilar = [{"id": b.id, "name": b.name, "input": b.input}
                    for b in yanit.content if b.type == "tool_use"]
        return Cevap(metin=metin, arac_cagrilari=cagrilar,
                     ham_icerik=list(yanit.content), durma_nedeni=yanit.stop_reason)


class SahteLLM:
    """Ağsız testler için. Verilen fonksiyon her çağrıda (sistem, mesajlar) alıp metin
    ya da {"arac": ad, "girdi": {...}} döndürür."""

    model = "sahte"

    def __init__(self, cevaplayici: Callable[[str, list], object] | None = None):
        self.cevaplayici = cevaplayici or (lambda sistem, mesajlar: "{}")
        self.cagri_sayisi = 0

    def olustur(self, *, sistem: str, mesajlar: list, araclar: list | None = None,
                sema: dict | None = None, max_tokens: int = 8000) -> Cevap:
        self.cagri_sayisi += 1
        sonuc = self.cevaplayici(sistem, mesajlar)
        if isinstance(sonuc, dict) and "arac" in sonuc:
            cagri = {"id": f"sahte_{self.cagri_sayisi}", "name": sonuc["arac"], "input": sonuc["girdi"]}
            blok = SimpleNamespace(type="tool_use", **cagri)
            return Cevap(metin="", arac_cagrilari=[cagri], ham_icerik=[blok], durma_nedeni="tool_use")
        metin = sonuc if isinstance(sonuc, str) else json.dumps(sonuc, ensure_ascii=False)
        return Cevap(metin=metin, ham_icerik=[{"type": "text", "text": metin}])


def llm_olustur(arka_uc: str | None = None):
    arka_uc = arka_uc or os.getenv("KAP_LLM", "claude")
    if arka_uc == "sahte":
        return SahteLLM()
    return ClaudeLLM()
