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
    r = requests.post("https://overpass-api.de/api/interpreter", data={"data": q},
                      headers={"User-Agent": "MeinKahanHoon-hackathon"}, timeout=30)
    r.raise_for_status()
    out = []
    for e in r.json()["elements"]:
        p = e.get("center", e)
        tags = e["tags"]
        out.append((metres(lat, lon, p["lat"], p["lon"]), tags.get("name:ur", tags["name"]), tags["amenity"]))
    return sorted(out)[:8]

@st.cache_data(ttl=3600)
def find_place(name, lat, lon):
    r = requests.get("https://nominatim.openstreetmap.org/search",
                     params={"q": name, "format": "json", "limit": 5, "accept-language": "ur",
                             "viewbox": f"{lon - 0.3},{lat + 0.3},{lon + 0.3},{lat - 0.3}"},
                     headers={"User-Agent": "MeinKahanHoon-hackathon"}, timeout=20)
    r.raise_for_status()
    found = [(metres(lat, lon, float(p["lat"]), float(p["lon"])), p["display_name"], p["lat"], p["lon"])
             for p in r.json()]
    return min(found) if found else None

@st.cache_data(ttl=600)
def road_route(lat, lon, plat, plon):
    r = requests.get(f"https://router.project-osrm.org/route/v1/driving/{lon},{lat};{plon},{plat}",
                     params={"overview": "full", "geometries": "geojson"},
                     headers={"User-Agent": "MeinKahanHoon-hackathon"}, timeout=20)
    r.raise_for_status()
    best = r.json()["routes"][0]
    return best["distance"] / 1000, math.ceil(best["duration"] / 60), best["geometry"]["coordinates"]

def show_route(lat, lon, plat, plon):
    try:
        km, mins, line = road_route(round(lat, 4), round(lon, 4), plat, plon)
    except Exception:
        st.info("سڑک کا راستہ ابھی دستیاب نہیں۔ نیچے والا بٹن استعمال کریں۔")
        return
    st.markdown(f"**سڑک کا فاصلہ:** {km:.1f} کلومیٹر")
    st.markdown(f"**گاڑی سے اندازاً وقت:** {mins} منٹ")
    st.map({"lat": [p[1] for p in line], "lon": [p[0] for p in line]}, size=15)
    st.caption("وقت میں موجودہ ٹریفک شامل نہیں۔ راستے کی حفاظت کی جانچ نہیں کی گئی۔")

def destination(lat, lon):
    st.subheader("آپ کو کہاں جانا ہے؟")
    name = st.text_input("جگہ کا نام لکھیں", placeholder="Saddar Peshawar")
    if not name:
        return
    try:
        found = find_place(name, round(lat, 4), round(lon, 4))
    except Exception:
        found = None
    if not found:
        st.warning("یہ جگہ نہیں ملی۔ نام کے ساتھ شہر بھی لکھیں۔")
        return
    d, full, plat, plon = found
    st.markdown(f"**{full}**")
    st.markdown(f"سیدھا فاصلہ: تقریباً {d / 1000:.1f} کلومیٹر")
    show_route(lat, lon, plat, plon)
    st.link_button("لائیو ٹریفک والا راستہ دیکھیں",
                   f"https://www.google.com/maps/dir/?api=1&origin={lat},{lon}&destination={plat},{plon}")

def describe(places):
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
    prompt = ("سادہ اردو میں دو تین جملوں میں بتائیں کہ یہ شخص کن نشانیوں کے قریب ہے۔ "
              "صرف دی گئی جگہیں اور فاصلے استعمال کریں، راستہ یا سمت خود سے نہ بنائیں۔ "
              f"(distance in metres, name, type): {places}")
    return client.models.generate_content(model=MODEL, contents=prompt).text

def main():
    st.set_page_config(page_title="میں کہاں ہوں", page_icon="📍")
    st.markdown("<style>.stMarkdown,h1,h3{direction:rtl;text-align:right}</style>", unsafe_allow_html=True)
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
    st.link_button("واٹس ایپ پر بھیجیں", "https://wa.me/?text=" + quote("میں یہاں ہوں: " + link))
    destination(lat, lon)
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
