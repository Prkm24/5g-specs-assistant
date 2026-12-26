"""Run the real page with fake connections, so no key or network is needed."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from specs_assistant import answer, store
from specs_assistant.parse import Chunk

APP = str(Path(__file__).resolve().parent.parent / "app.py")
PASSAGE = store.Passage(
    Chunk("38.331", "18.0.0", "5.3.7.6", "T311 expiry", "Procedures", 0, "Go to RRC_IDLE."), 1.0
)


@pytest.fixture
def page(monkeypatch):
    import streamlit as st

    st.cache_data.clear()
    st.cache_resource.clear()
    monkeypatch.setattr(store, "connect", lambda: None)
    monkeypatch.setattr(answer, "create_client", lambda: None)

    def run(result, question="What happens?"):
        def fake(*_):
            if isinstance(result, Exception):
                raise result
            return result

        monkeypatch.setattr(answer, "answer_question", fake)
        app = AppTest.from_file(APP, default_timeout=30).run()
        app.text_input[0].set_value(question)
        return app.button[-1].click().run()

    return run


def test_answer_shows_text_source_and_warning(page):
    app = page(answer.Answer(True, "It goes idle [1].", [PASSAGE], [1], ["T399"]))
    assert not app.exception
    assert any("It goes idle" in m.value for m in app.markdown)
    assert "clause 5.3.7.6" in app.expander[0].label
    assert "T399" in app.warning[0].value


def test_refusal_says_so(page):
    app = page(answer.Answer(False, "", [PASSAGE]))
    assert not app.exception
    assert "won't guess" in app.warning[0].value


def test_failed_citation_check_shows_no_answer(page):
    app = page(answer.AnswerError("bad"))
    assert not app.exception
    assert app.error and not app.expander


def test_example_button_asks_its_question(page):
    app = page(answer.Answer(True, "Fine [1].", [PASSAGE], [1]))
    app.button[0].click().run()
    assert not app.exception
    assert app.text_input[0].value == app.button[0].label
