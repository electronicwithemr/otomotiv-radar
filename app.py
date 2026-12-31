import os
import json
import feedparser
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="Otomotiv & Tech Radar", page_icon="🚗", layout="wide")

RSS_FEEDS = {
    "Motor1 TR": "https://tr.motor1.com/rss/news/all/",
    "InsideEVs": "https://insideevs.com/rss/news/all/",
    "Electrek": "https://electrek.co/feed/",
    "IEEE Spectrum (Transport)": "https://spectrum.ieee.org/feeds/topic/transportation.rss",
    "Ars Technica (Cars)": "https://feeds.arstechnica.com/arstechnica/cars",
    "SAE Mobilus / Automotive Eng": "https://www.sae.org/rss/news",
}

def get_api_key():
    try:
        return st.secrets["GEMINI_API_KEY"]
    except Exception:
        return os.getenv("GEMINI_API_KEY", "")

def fetch_rss_articles(limit_per_feed=8):
    articles = []
    for source, url in RSS_FEEDS.items():
        feed = feedparser.parse(url)
        for entry in feed.entries[:limit_per_feed]:
            articles.append({
                "source": source,
                "title": entry.get("title", ""),
                "link": entry.get("link", ""),
                "summary": entry.get("summary", "")[:300]
            })
    return articles

def filter_with_ai(articles, api_key):
    client = genai.Client(api_key=api_key)
    
    prompt = f"""
    Sen bir otomotiv ve elektronik mühendisliği içerik üreticisinin haber asistanısın.
    Aşağıdaki haber listesinden SADECE şu konseptlere uyanları seç:
    1. 'Yeni Teknoloji': Batarya, otonom sürüş, sensörler (LiDAR/radar), elektrikli araç mimarisi, yazılım, motor/donanım inovasyonları.
    2. 'Güncel Gündem': Türkiye otomotiv pazarını etkileyen yeni modeller, fiyat/ÖTV gelişmeleri, küresel büyük lansmanlar ve tartışma yaratacak haberler.

    Trafik kazaları, magazin, basit kampanya/kredi duyuruları veya sıradan haberleri ELE.
    Sadece en iyi 3'ü değil, konsepte uyan TÜM haberleri tut.

    Yanıtı SADECE geçerli bir JSON listesi olarak döndür. Her eleman şu formatta olsun:
    {{
        "title": "Haberin Türkçe başlığı",
        "category": "Yeni Teknoloji" veya "Güncel Gündem",
        "source": "Kaynak adı",
        "summary": "1-2 cümlelik net Türkçe özet",
        "hook": "60 saniyelik Reels/Shorts için 1 cümlelik merak uyandıran giriş (kanca)",
        "link": "Orijinal link"
    }}

    Haber Listesi:
    {json.dumps(articles, ensure_ascii=False)}
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        )
    )
    return json.loads(response.text)

# --- ARAYÜZ ---
st.title("🚗 Otomotiv & Yeni Teknoloji Radarı")
st.caption("Konseptine uyan güncel haberleri filtreler ve video kancası önerir.")

default_key = get_api_key()

with st.sidebar:
    st.header("Ayarlar")
    if default_key:
        st.success("API Key bağlı ✅")
        api_key = default_key
    else:
        api_key = st.text_input("Gemini API Key", type="password")
        
    selected_category = st.multiselect(
        "Kategori Filtresi",
        ["Yeni Teknoloji", "Güncel Gündem"],
        default=["Yeni Teknoloji", "Güncel Gündem"]
    )

fetch_btn = st.button("🔄 Haberleri Çek ve Filtrele", type="primary", use_container_width=True)

if fetch_btn:
    if not api_key:
        st.error("API anahtarı bulunamadı. Lütfen Secrets ayarını kontrol et.")
    else:
        with st.spinner("RSS kaynakları taranıyor ve AI tarafından filtreleniyor..."):
            raw_articles = fetch_rss_articles()
            try:
                filtered = filter_with_ai(raw_articles, api_key)
                st.session_state["news"] = filtered
            except Exception as e:
                st.error(f"Bir hata oluştu: {e}")

if "news" in st.session_state:
    news_list = [n for n in st.session_state["news"] if n["category"] in selected_category]
    st.write(f"Toplam *{len(news_list)}* uygun haber bulundu.")
    
    for item in news_list:
        with st.container(border=True):
            st.markdown(f"*[{item['category']}]* — {item['source']}")
            st.subheader(item["title"])
            st.write(item["summary"])
            st.info(f"🎬 *Video Kancası:* {item['hook']}")
            st.markdown(f"[Orijinal Habere Git]({item['link']})")
else:
    st.info("Yukarıdaki *'Haberleri Çek ve Filtrele'* butonuna basarak güncel haberleri getirebilirsin.")
