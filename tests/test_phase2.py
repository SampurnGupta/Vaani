"""Phase 2 tests: /ui gallery, 4-state shell, self-hosted assets, zero third-party URLs."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

STATIC_DIR = Path(__file__).resolve().parents[1] / "app" / "static"


def test_ui_gallery_serves_all_components() -> None:
    client = TestClient(app)
    res = client.get("/ui")
    assert res.status_code == 200
    for marker in (
        "Step 1: Voice Input",
        "Step 2: Patient Phone",
        "Step 3: Voice Commands",
        "Step 4: Pre-visit Brief",
        "Step 5: Doctor Review",
        "Step 6: Patient Schedule",
        "ui_tour.js",
    ):
        assert marker in res.text


def test_homepage_and_console_routes() -> None:
    client = TestClient(app)

    home = client.get("/")
    assert home.status_code == 200
    for marker in ("For Doctors", "For Patients", "Doctor Login / Sign up", "Start Consultation", "Demo mode", "Interactive Demo"):
        assert marker in home.text

    console = client.get("/console")
    assert console.status_code == 200
    for panel_id in ("panel-start", "panel-consult", "panel-review", "panel-sent", "history-view", 'href="/"'):
        assert panel_id in console.text


def test_self_hosted_fonts_and_icons_served() -> None:
    client = TestClient(app)
    for asset in (
        "/static/fonts/inter-400.woff2",
        "/static/fonts/newsreader-400.woff2",
        "/static/fonts/noto-devanagari-400.woff2",
        "/static/icons/sprite.svg",
        "/static/css/tokens.css",
        "/static/css/base.css",
        "/static/css/components.css",
    ):
        res = client.get(asset)
        assert res.status_code == 200, f"Missing static asset: {asset}"


def test_zero_third_party_urls_in_static_assets() -> None:
    external_re = re.compile(r"https?://(?!localhost\b)", re.IGNORECASE)
    for path in STATIC_DIR.rglob("*"):
        if path.suffix in (".html", ".css", ".js"):
            content = path.read_text(encoding="utf-8")
            assert not external_re.search(content), f"External URL found in {path}"
