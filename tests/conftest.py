import io
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def make_air_data(n_hours=72, current="2026-11-28T09:00", start_day=28):
    """Fake Open-Meteo payload: hourly PM2.5 from 00:00 on day 28."""
    times, vals = [], []
    for h in range(n_hours):
        day, hour = start_day + h // 24, h % 24
        times.append(f"2026-11-{day:02d}T{hour:02d}:00")
        vals.append(20.0 + (h % 24))  # lowest at 00:00, highest at 23:00
    return {"current": {"time": current, "pm2_5": 35.3, "us_aqi": 84},
            "hourly": {"time": times, "pm2_5": vals}}


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def fake_opener_factory(payload_by_url_part, calls=None):
    """Return an urlopen replacement that serves JSON by URL substring, or raises."""
    def opener(req, timeout=None):
        url = req if isinstance(req, str) else req.full_url
        if calls is not None:
            calls.append(url)
        for part, payload in payload_by_url_part.items():
            if part in url:
                if isinstance(payload, Exception):
                    raise payload
                return FakeResponse(json.dumps(payload).encode())
        raise OSError("no fake for " + url)
    return opener


@pytest.fixture
def air_data():
    return make_air_data()
