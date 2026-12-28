from __future__ import annotations

from backend import db, feedback


def test_regional_parity_rows_cover_eleven_languages():
    rows = feedback.regional_parity_rows()
    assert len(rows) == 11
    assert sum(1 for row in rows if row["suspense_available"]) == 4
    gaps = {row["language_code"] for row in rows if not row["suspense_available"]}
    assert gaps == {"gu-IN", "mr-IN", "te-IN", "kn-IN", "pa-IN", "ml-IN", "od-IN"}


def test_generate_beta_feedback_md_sections_and_no_secrets(offline_settings):
    db.init_db(offline_settings.db_path)
    conn = db.connect(offline_settings.db_path)
    try:
        md = feedback.generate_beta_feedback_md(conn, offline_settings)
    finally:
        conn.close()
    assert "Beta Feedback for Team Sarvam" in md
    assert "`[COUGH]` Multi-Take Yield" in md
    assert "Raw `<shout>` Clipping Headroom Matrix" in md
    assert "Regional Suspense Parity" in md
    assert "Sarvam's latest TTS model" in md
    assert "What we fixed" in md
    assert "docs/BETA_SHIELD.md" in md
    assert "11-Language Panic Matrix" in md
    assert "Untagged Control" in md
    assert "Dictate Panic Self-Correction Benchmark" in md
    assert "Visual Contrast & Adversarial Poster Verify Gate" in md
    assert "Live Telemetry, Rate Limits & Vercel Data-URL Finding" in md
    assert "Failure Modes, Latency Distribution & Cost Estimate" in md
    assert "Recommendations to Team Sarvam" in md
    assert "20261228_580d1da0-cb07-4b48-923b-1e42779f3f94" in md
    assert "20261228_841b99b3-cef1-4e7f-9805-db66b3945e07" in md
    assert "20261228_2eb8dc88-747e-4e09-ac34-84f838245912" in md
    assert "20261228_d3a04219-cc3e-455d-bba4-101ffaf28523" in md
    if offline_settings.sarvam_tts_model:
        assert offline_settings.sarvam_tts_model not in md
    if offline_settings.sarvam_preview_docs_host:
        assert offline_settings.sarvam_preview_docs_host not in md
