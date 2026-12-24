import io
import math
from urllib.parse import quote

import requests
import streamlit as st
from google import genai
from gtts import gTTS
from streamlit_js_eval import get_geolocation

MODEL = "gemini-3.5-flash-lite"


def metres(a, b, c, d):
    x = math.radians(d - b) * math.cos(math.radians((a + c) / 2))
    y = math.radians(c - a)
    return round(6371000 * math.hypot(x, y))


@st.cache_data(ttl=600)
def nearby(lat, lon):
    q = (f'[out:json][timeout:20];nwr(around:1500,{lat},{lon})'
         '[amenity~"^(hospital|pharmacy|place_of_worship|school|bank|fuel|police)$"][name];out center 60;')
    r = requests.post(
        "https://overpass-api.de/api/interpreter",
        data={"data": q},
        headers={"User-Agent": "MeinKahanHoon-hackathon"},
        timeout=30,
    )
    r.raise_for_status()
    out = []
    for e in r.json()["elements"]:
        p = e.get("center", e)
        tags = e["tags"]
        out.append((
            metres(lat, lon, p["lat"], p["lon"]),
            tags.get("name:ur", tags["name"]),
            tags["amenity"],
        ))
    return sorted(out)[:8]


def describe(places):
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
    prompt = (
        "سادہ اردو میں دو تین جملوں میں بتائیں کہ یہ شخص کن نشانیوں کے قریب ہے۔ "
        "صرف دی گئی جگہیں اور فاصلے استعمال کریں، راستہ یا سمت خود سے نہ بنائیں۔ "
        f"(distance in metres, name, type): {places}"
    )
    return client.models.generate_content(model=MODEL, contents=prompt).text


def main():
    st.set_page_config(page_title="میں کہاں ہوں", page_icon="📍")
    st.markdown(
        "<style>.stMarkdown,h1,h3{direction:rtl;text-align:right}</style>",
        unsafe_allow_html=True,
    )
    st.title("میں کہاں ہوں؟")
    if not st.toggle("📍 میری لوکیشن تلاش کریں"):
        return

    loc = get_geolocation()
    if not loc or "coords" not in loc:
        st.info("لوکیشن کی اجازت دیں اور چند سیکنڈ انتظار کریں۔")
        return

    lat, lon = loc["coords"]["latitude"], loc["coords"]["longitude"]
    st.map({"lat": [lat], "lon": [lon]}, zoom=15)
    link = f"https://maps.google.com/?q={lat},{lon}"
    st.link_button(
        "واٹس ایپ پر بھیجیں",
        "https://wa.me/?text=" + quote("میں یہاں ہوں: " + link),
    )

    try:
        places = nearby(round(lat, 5), round(lon, 5))
    except Exception:
        st.warning("قریبی جگہیں نہیں مل سکیں۔ دوبارہ کوشش کریں۔")
        return
    if not places:
        st.info("قریب کوئی نشانی نہیں ملی۔")
        return

    st.subheader("قریبی جگہیں")
    for d, name, kind in places:
        st.markdown(f"**{name}**، {d} میٹر ({kind})")

    try:
        text = describe(places)
        st.markdown(text)
        audio = io.BytesIO()
        gTTS(text, lang="ur").write_to_fp(audio)
        st.audio(audio.getvalue(), format="audio/mp3")
    except Exception:
        st.info("آواز والی وضاحت ابھی دستیاب نہیں۔")


if __name__ == "__main__":
    main()
