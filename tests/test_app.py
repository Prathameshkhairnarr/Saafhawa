"""End-to-end UI tests with Streamlit's AppTest (network mocked, no real calls)."""
import os
import urllib.request

import pytest
from streamlit.testing.v1 import AppTest

from conftest import fake_opener_factory, make_air_data

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


@pytest.fixture(autouse=True)
def mock_network(monkeypatch):
    import streamlit as st
    st.cache_data.clear()
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    payloads = {"air-quality-api": make_air_data(),
                "generativelanguage": {"candidates": [{"content": {"parts": [{"text": "Gemini says: play before 9 PM."}]}}]}}
    opener = fake_opener_factory(payloads)
    import saafhawa_core
    monkeypatch.setattr(saafhawa_core.urllib.request, "urlopen", opener)
    monkeypatch.setattr(saafhawa_core.fetch_aqi, "__defaults__", (opener, 15))
    monkeypatch.setattr(saafhawa_core.ask_gemini, "__defaults__", (opener, None, 25))
    yield


def run():
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    assert not at.exception
    return at


def all_markdown(at):
    return " ".join(m.value for m in at.markdown)


def test_app_renders_live_reading_and_routine():
    at = run()
    text = all_markdown(at)
    assert "Satisfactory" in text and "35.3" in text           # screen-reader summary of the gauge
    assert "Your low-emission routine" in text
    assert "122 m³/h" in text and "6.0 kg" in text              # CADR + CO2 defaults
    assert "Gemini key not set" in text


def test_forecast_has_text_alternative_and_table():
    at = run()
    assert any("lowest" in c.value for c in at.caption)
    assert len(at.table) == 1


def test_ask_without_key_gives_rule_based_answer():
    at = run()
    at.text_input[0].input("Can my kids play outside this evening?").run()
    at.button[0].click().run()
    text = all_markdown(at)
    assert "Rule-based answer" in text and "Air is Satisfactory" in text


def test_empty_question_shows_hint():
    at = run()
    at.button[0].click().run()
    assert any("Type a question first" in i.value for i in at.info)


def test_ask_with_key_uses_gemini(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    at = run()
    at.text_input[0].input("Can my kids play outside this evening?").run()
    at.button[0].click().run()
    text = all_markdown(at)
    assert "Gemini says: play before 9 PM." in text
    assert "Answered by Google Gemini (gemini-2.5-flash)" in text


def test_city_switch_and_sidebar_inputs():
    at = run()
    at.selectbox[0].select("Delhi").run()
    at.sidebar.checkbox[0].check().run()
    at.sidebar.slider[1].set_value(240).run()
    assert not at.exception
    assert "245 m³/h" in all_markdown(at)


def test_inputs_have_labels():
    at = run()
    assert at.text_input[0].label.startswith("Your question")
    assert all(cb.label for cb in at.sidebar.checkbox)
    assert all(s.label for s in at.sidebar.slider)
