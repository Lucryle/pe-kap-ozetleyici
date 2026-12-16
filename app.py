"""KAP Bildirim Asistanı: Streamlit arayüzü.

Çalıştırma:  streamlit run app.py
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from kap_asistani import zincir  # noqa: E402
from kap_asistani.llm import ModelHatasi, llm_olustur  # noqa: E402

KOK = Path(__file__).resolve().parent
ORNEKLER = json.loads((KOK / "data" / "ornek_bildirimler.json").read_text(encoding="utf-8"))
ONEM_RENK = {"yuksek": "🔴 Yüksek", "orta": "🟠 Orta", "dusuk": "🟢 Düşük"}

st.set_page_config(page_title="KAP Bildirim Asistanı", page_icon="📊", layout="wide")


@st.cache_resource
def model():
    return llm_olustur()


with st.sidebar:
    st.header("Ayarlar")
    surum = st.radio("Prompt sürümü", ["v2", "v1"], help="v1: sıfır örnekli temel sürüm. v2: rol, örnekler, kurallar ve yapılandırılmış çıktı.")
    st.caption(f"Model: `{getattr(model(), 'model', '?')}`")
    st.caption(f"Veri kaynağı: `{os.getenv('KAP_KAYNAK', 'ornek')}`")
    st.info("Bu uygulama yatırım tavsiyesi vermez. Bilgiler yalnızca KAP bildirimlerinden derlenir.")

st.title("📊 KAP Bildirim Asistanı")
sekme1, sekme2, sekme3 = st.tabs(["Bildirim analizi", "Şirket asistanı", "Test sonuçları"])

with sekme1:
    st.write("Bir KAP bildirimini yapıştırın ya da örneklerden birini seçin.")
    secim = st.selectbox("Örnek bildirim", ["(kendim yapıştıracağım)"] + [f"{b['sirket']} · {b['konu']}" for b in ORNEKLER])
    varsayilan = "" if secim.startswith("(") else ORNEKLER[[f"{b['sirket']} · {b['konu']}" for b in ORNEKLER].index(secim)]["metin"]
    metin = st.text_area("Bildirim metni", value=varsayilan, height=180)
    if st.button("Analiz et", type="primary", disabled=not metin.strip()):
        try:
            with st.spinner("Bildirim sınıflandırılıyor ve özetleniyor..."):
                sonuc = zincir.analiz_et(model(), metin, surum)
        except ModelHatasi as e:
            st.error(str(e))
        else:
            s, o = sonuc["siniflandirma"]["json"], sonuc["ozet"]["json"]
            sol, sag = st.columns([1, 2])
            with sol:
                st.subheader("Sınıflandırma")
                if s:
                    st.metric("Tür", s.get("tur", "?"))
                    st.metric("Önem", ONEM_RENK.get(s.get("onem"), s.get("onem", "?")))
                    if s.get("ikincil_turler"):
                        st.write("İkincil türler: " + ", ".join(s["ikincil_turler"]))
                    if s.get("duzeltme"):
                        st.warning("Bu bir düzeltme bildirimi.")
                    st.caption(s.get("gerekce", ""))
                else:
                    st.warning("Model geçerli JSON döndürmedi.")
            with sag:
                st.subheader(o.get("baslik", "Özet") if o else "Özet")
                if o:
                    for m in o.get("maddeler", []):
                        st.markdown(f"- {m}")
                    if o.get("rakamlar"):
                        st.table([{"Ne": r.get("ad"), "Değer": r.get("deger")} for r in o["rakamlar"] if isinstance(r, dict)])
                    for t in o.get("terimler", []):
                        if isinstance(t, dict):
                            st.markdown(f"**{t.get('terim')}:** {t.get('aciklama')}")
                    if o.get("belirsizlik"):
                        st.info(o["belirsizlik"])
                else:
                    st.warning("Model geçerli JSON döndürmedi.")
            with st.expander("Ham model çıktıları"):
                st.code(sonuc["siniflandirma"]["ham"], language="json")
                st.code(sonuc["ozet"]["ham"], language="json")

with sekme2:
    st.write("Bir şirket hakkında soru sorun. Asistan bildirimleri kendisi arar ve okur.")
    if os.getenv("KAP_KAYNAK", "ornek") == "gercek":
        st.caption("Gerçek veriyle deneme: \"MİA Teknoloji'nin birleşmesinde pay değişim oranı ne?\" "
                   "ya da \"Atlantis'in pay alım teklifi hangi tarihlerde?\"")
    else:
        st.caption("Örnek veriyle deneme: \"ORNEK'in Kasım 2026'daki siparişinin tutarı ne?\"")
    if "sohbet" not in st.session_state:
        st.session_state.sohbet = []
    for rol, icerik in st.session_state.sohbet:
        st.chat_message(rol).write(icerik)
    if soru := st.chat_input("Sorunuzu yazın"):
        st.chat_message("user").write(soru)
        st.session_state.sohbet.append(("user", soru))
        try:
            with st.spinner("Bildirimler aranıyor..."):
                sonuc = zincir.ajan(model(), soru, surum)
        except ModelHatasi as e:
            st.error(str(e))
        else:
            with st.chat_message("assistant"):
                st.write(sonuc["cevap"])
                if sonuc["adimlar"]:
                    with st.expander(f"Araç çağrıları ({len(sonuc['adimlar'])})"):
                        for a in sonuc["adimlar"]:
                            st.markdown(f"**{a['arac']}** `{json.dumps(a['girdi'], ensure_ascii=False)}`")
                            st.code(a["sonuc"][:1500])
            st.session_state.sohbet.append(("assistant", sonuc["cevap"]))

with sekme3:
    tablo = KOK / "sonuclar" / "karsilastirma.md"
    st.write("Testleri komut satırından çalıştırın: `python -m evals.calistir`")
    if tablo.exists():
        st.markdown(tablo.read_text(encoding="utf-8"))
    else:
        st.info("Henüz test sonucu yok.")
