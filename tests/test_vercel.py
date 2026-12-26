from __future__ import annotations

from dataclasses import replace

from fastapi.testclient import TestClient

from backend.main import create_app


def test_vercel_frontend_serving_and_api_routes(offline_settings, tmp_path):
    dist = tmp_path / "dist"
    assets = dist / "assets"
    assets.mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><div id='root'>AapdaDrill</div>", encoding="utf-8")
    (assets / "app.js").write_text("console.log('aapdadrill')", encoding="utf-8")

    settings = replace(offline_settings, is_vercel=True, frontend_dist=dist)
    app = create_app(settings)
    with TestClient(app) as client:
        root = client.get("/")
        assert root.status_code == 200
        assert "AapdaDrill" in root.text

        spa = client.get("/some/client/route", headers={"Accept": "text/html"})
        assert spa.status_code == 200
        assert "AapdaDrill" in spa.text

        asset = client.get("/assets/app.js")
        assert asset.status_code == 200
        assert "aapdadrill" in asset.text

        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        drills = client.get("/api/drills")
        assert drills.status_code == 200
        assert len(drills.json()["drills"]) == 3
