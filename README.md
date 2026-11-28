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
- **Computed in code:** the air band, routine tips, purifier CADR and CO₂ estimate (simple, transparent formulas in `saafhawa_core.py`).
- **Gen AI (Google Gemini):** the "Ask SaafHawa" box sends your question together with the live reading, the 48-hour forecast summary and your household profile to the Gemini API, and shows Gemini's grounded answer (in English, Hindi or Hinglish). If no key is set or Gemini doesn't respond, it falls back to the rule-based answer.

## Gemini key
Add `GEMINI_API_KEY` in Streamlit Cloud → app → Settings → Secrets (or as an environment variable locally). No extra Python package is needed; the app calls the Gemini REST API directly.

## Run locally
```
pip install -r requirements.txt
streamlit run app.py
```

## Project structure
- `app.py` — Streamlit UI only.
- `saafhawa_core.py` — all logic (air bands, CADR, CO₂, forecast slicing, routine, rule-based answer, Gemini prompt and call), with no Streamlit imports so it can be unit-tested.
- `tests/` — pytest suite.

## Tests
```
pip install -r requirements-dev.txt
pytest
```
69 tests, no network needed (Open-Meteo and Gemini are mocked):
- `tests/test_core.py` — band boundaries and bad input (None, NaN, negative, text), WCAG contrast of every band colour, CADR and CO₂ formulas, 48-hour forecast slicing and missing values, routine rules, question cleaning and length cap, grounded prompt contents, HTML escaping of model output, Gemini model fallback, key sent only in a header and never leaked in errors.
- `tests/test_app.py` — Streamlit `AppTest` end-to-end: page renders, rule-based answer without a key, Gemini answer with a key, empty-question hint, city switch and sidebar inputs, labelled inputs, forecast table.

## Accessibility
- Gauge and forecast chart have `role="img"` with descriptive `aria-label`s, plus text alternatives: a screen-reader summary of the live reading, a forecast caption and a "View the 48-hour forecast as a table" expander.
- Respects `prefers-reduced-motion`: all animations, floating blobs and particles switch off.
- Text and band colours meet WCAG AA contrast (≥ 4.5:1, checked in tests).
- Visible keyboard focus outlines; decorative emoji and background shapes are hidden from screen readers; the routine is a real list; answers are announced via an `aria-live` region.
- The question box has a visible label and a 500-character limit.

## Security
- The Gemini key is read from Streamlit secrets / env var, sent only in the `x-goog-api-key` header, and never shown in errors.
- Model output is HTML-escaped before rendering; the question is trimmed and length-capped; the prompt tells Gemini to use only the supplied data.
