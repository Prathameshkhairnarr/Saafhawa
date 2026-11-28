# SaafHawa — Urban Air Quality Assistant

A small Streamlit app for PromptWars Virtual, Challenge 06 (Urban Air Quality Assistant). It helps families plan around winter smog.

## What it does
- Shows **live PM2.5 and US AQI** for the chosen city (Nashik by default) and a **48-hour PM2.5 forecast**, from the free Open-Meteo Air Quality API (no API key needed).
- Gives a plain-language air band and advice, based on the live PM2.5 reading.
- Builds a low-emission routine from your household inputs (commute, children/elderly, asthma, incense).
- Answers your questions with **Google Gemini**, grounded in the live data.
- Works out the purifier CADR your bedroom needs (about 4 air changes per hour) and the rough CO₂ saved by swapping a car commute for metro/bus.

## What is live vs computed
- **Live data:** current PM2.5, US AQI and the hourly forecast from Open-Meteo.
- **Computed in code:** the air band, routine tips, purifier CADR and CO₂ estimate (simple, transparent formulas in `app.py`).
- **Gen AI (Google Gemini):** the "Ask SaafHawa" box sends your question together with the live reading, the 48-hour forecast summary and your household profile to the Gemini API, and shows Gemini's grounded answer (in English, Hindi or Hinglish). If no key is set or Gemini doesn't respond, it falls back to the rule-based answer.

## Gemini key
Add `GEMINI_API_KEY` in Streamlit Cloud → app → Settings → Secrets (or as an environment variable locally). No extra Python package is needed; the app calls the Gemini REST API directly.

## Run locally
```
pip install -r requirements.txt
streamlit run app.py
```
