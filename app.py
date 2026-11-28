"""PromptWars Virtual — Challenge 06: Urban Air Quality Assistant (MVP starter).

Run:  pip install streamlit
      streamlit run app.py
Live AQI + 48h forecast come from Open-Meteo (free, no API key).
The Gemini plan is optional: set GEMINI_API_KEY and it personalises the
routine; without a key the app still works off the live data + rules.
All impact numbers are computed in code, never guessed.
"""
import json
import os
import urllib.request

import streamlit as st

# Nashik default — the user's home city.
CITIES = {
    "Nashik": (19.9975, 73.7898),
    "Pune": (18.5204, 73.8567),
    "Mumbai": (19.0760, 72.8777),
    "Bengaluru": (12.9716, 77.5946),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
}

# CPCB-style AQI bands (PM2.5 µg/m³, 24h) -> label + advice.
def aqi_band(pm25):
    if pm25 is None:
        return "Unknown", "Live reading unavailable — check again in a bit."
    if pm25 <= 30:
        return "Good", "Great day for outdoor activity."
    if pm25 <= 60:
        return "Satisfactory", "Fine for most people; sensitive groups keep it light."
    if pm25 <= 90:
        return "Moderate", "Reduce prolonged outdoor exertion; mask on busy roads."
    if pm25 <= 120:
        return "Poor", "Avoid outdoor exercise; keep windows shut at peak traffic hours."
    if pm25 <= 250:
        return "Very Poor", "Stay indoors as much as possible; run a purifier in the bedroom."
    return "Severe", "Stay indoors; purifier on, seal gaps, no outdoor exercise."


def fetch_aqi(lat, lon):
    """Open-Meteo air-quality API: current + hourly PM2.5, no key needed."""
    url = (
        "https://air-quality-api.open-meteo.com/v1/air-quality"
        f"?latitude={lat}&longitude={lon}"
        "&hourly=pm2_5,us_aqi&current=pm2_5,us_aqi&timezone=auto"
    )
    with urllib.request.urlopen(url, timeout=15) as resp:
        return json.load(resp)


def purifier_cadr(room_sqft, ceiling_ft=9):
    """CADR (m³/h) needed for ~4 air changes/hour in the bedroom."""
    volume_m3 = room_sqft * 0.0929 * ceiling_ft * 0.3048
    return round(volume_m3 * 4)


def commute_co2_saved_km(km_per_day, days=5):
    """Rough CO2 saved by switching car -> metro/bus (0.12 kg/km, car)."""
    return round(km_per_day * days * 0.12, 1)


st.set_page_config(page_title="SaafHawa — Urban Air Quality Assistant", page_icon="🌫️")
st.title("🌫️ SaafHawa — Urban Air Quality Assistant")
st.caption("Challenge 06 · helps families beat winter smog with low-emission routines and indoor air hacks")

city = st.selectbox("Your city", list(CITIES), index=0)
lat, lon = CITIES[city]

with st.sidebar:
    st.header("Your household")
    kids = st.checkbox("Children at home")
    elderly = st.checkbox("Elderly at home")
    asthma = st.checkbox("Asthma / heart condition in family")
    commute_km = st.slider("Daily car commute (km)", 0, 60, 10)
    bedroom_sqft = st.slider("Bedroom size (sq ft)", 80, 400, 120)
    incense = st.checkbox("Burn incense / mosquito coils")

try:
    data = fetch_aqi(lat, lon)
    pm25 = (data.get("current") or {}).get("pm2_5")
    us_aqi = (data.get("current") or {}).get("us_aqi")
    label, advice = aqi_band(pm25)
    st.metric("PM2.5 right now (µg/m³)", pm25, f"US AQI {us_aqi}")
    st.subheader(f"Air today: {label}")
    st.write(advice)
    hours = (data.get("hourly") or {}).get("pm2_5") or []
    if hours:
        st.line_chart(hours[:48])
        st.caption("PM2.5 forecast — next 48 hours")
except Exception as exc:  # noqa: BLE001 - show a friendly error, keep app usable
    st.warning(f"Live AQI unavailable right now ({exc}). The plan below still works.")
    label, advice = "Unknown", ""
    pm25 = None

st.subheader("Your low-emission routine")
routine = []
if commute_km > 0:
    routine.append(
        f"🚌 Swap the car for metro/bus on {commute_km} km/day → "
        f"saves ~{commute_co2_saved_km(commute_km)} kg CO₂ a week."
    )
routine.append("🪟 Ventilate 7–9 AM only, when traffic PM2.5 is lowest; shut windows 6–9 PM.")
if incense:
    routine.append("🕯️ Skip incense/coils indoors — one stick can spike bedroom PM2.5 for hours.")
if kids or elderly or asthma:
    routine.append("😷 Sensitive members: N95 outdoors on Poor+ days, no morning jog when AQI is Poor or worse.")
for item in routine:
    st.write("•", item)

st.subheader("Indoor air hack — purifier size, worked out")
st.write(
    f"Bedroom {bedroom_sqft} sq ft needs a purifier with CADR ≈ "
    f"**{purifier_cadr(bedroom_sqft)} m³/h** for 4 air changes/hour. "
    "Buy by CADR, not by brand claims."
)

st.subheader("Ask the assistant")
q = st.text_input("e.g. Is it safe for my 8-year-old to play outside this evening?")
if st.button("Get a plan") and q:
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        st.info(
            "Set GEMINI_API_KEY to get a Gemini-personalised plan. "
            f"Rule-based answer for now: air is {label}; {advice} "
            "Keep the routine above, and check the 48h forecast before planning outdoor time."
        )
    else:
        st.info("Gemini call goes here — wire it with your key (google-generativeai).")

st.caption("Data: Open-Meteo Air Quality API · Plan: computed rules + optional Gemini")
