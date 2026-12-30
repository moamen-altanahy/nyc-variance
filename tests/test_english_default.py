"""English is what the page opens with; Arabic is one switch away and nothing was removed.

The three pages were written in Arabic first. These tests hold the contract the owner asked for: a
client opening any of them reads English, the Arabic is still there behind a switch, and the English
page carries no stray Arabic except the switch that offers it.
"""
from __future__ import annotations

import re

from app import i18n, powerbi_ui, ui

ARABIC = re.compile(r"[\u0600-\u06FF]")


def _visible_text(html: str) -> str:
    body = re.sub(r"<(script|style).*?</\1>", "", html, flags=re.S)
    body = re.sub(r'<div class="card ar" hidden>.*?</div>', "", body, flags=re.S)
    return re.sub(r"<[^>]+>", " ", body)


def test_the_report_page_opens_in_english():
    page = i18n.localize(ui.PAGE, "en")
    assert '<html lang="en" dir="ltr">' in page
    assert "Variance analysis" in page
    assert "?lang=ar" in page, "the Arabic switch must be offered"


def test_the_report_page_keeps_its_arabic():
    page = i18n.localize(ui.PAGE, "ar")
    assert '<html lang="ar" dir="rtl">' in page
    assert "تحليل الانحراف" in page


def test_the_english_page_carries_no_stray_arabic():
    for source in (ui.PAGE, powerbi_ui.PAGE):
        text = _visible_text(i18n.localize(source, "en"))
        # The only Arabic left is the switch's own label, which must be readable to an Arabic reader.
        assert ARABIC.findall(text) == list("العربية"), ARABIC.findall(text)


def test_the_power_bi_page_hides_the_arabic_write_up_but_keeps_it():
    page = i18n.localize(powerbi_ui.PAGE, "en")
    assert '<div class="card ar" hidden>' in page
    assert "The steps that rebuild it" in page
    arabic = i18n.localize(powerbi_ui.PAGE, "ar")
    assert '<div class="card ar" hidden>' not in arabic
    assert "خطوات إعادة البناء" in arabic


def test_a_fragment_inside_a_sentence_is_never_swapped():
    """Replacing "the files" inside an Arabic sentence would leave the sentence in two languages."""
    html = '<p>الملفات أعلاه هي البيانات النظيفة.</p>'
    assert i18n.localize(html, "en").count("The files") == 0


def test_the_dashboard_opens_in_english_and_keeps_the_switch():
    """The dashboard was rebuilt in English by another pass; this holds that it stays that way."""
    from app.dashboard_ui import PAGE as DASH

    assert 'var LANG = "en";' in DASH
    assert 'id="lang-ar"' in DASH and 'id="lang-en"' in DASH
    assert '"en"' in DASH and '"ar"' in DASH
