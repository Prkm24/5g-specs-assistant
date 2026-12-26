"""Streamlit page for the 5G specs assistant."""

import logging

import streamlit as st
from groq import APIError, RateLimitError

from specs_assistant import answer, store

QUESTIONS_PER_VISIT = 15  # the Groq plan is shared by every visitor
EXAMPLES = [
    "What happens when a phone loses connection during a handover?",
    "What is measurement event A3?",
    "What are the three SSC modes?",
]
SPECS = {
    "23.501": "System architecture",
    "23.502": "System procedures",
    "24.501": "Phone to core signalling (NAS)",
    "38.213": "Physical layer control",
    "38.300": "Radio overview",
    "38.304": "Idle and inactive mode",
    "38.321": "MAC protocol",
    "38.331": "Radio resource control (RRC)",
}

st.set_page_config(page_title="5G specs assistant", page_icon="📡")


@st.cache_resource(show_spinner="Loading the search index...")
def connections():
    return store.connect(), answer.create_client()


@st.cache_data(ttl=86400, max_entries=500, show_spinner=False)
def cached_answer(question):
    return answer.answer_question(*connections(), question)


def spec_url(spec):
    return f"https://www.3gpp.org/dynareport/{spec.replace('.', '')}.htm"


def show_passage(number, passage):
    chunk = passage.chunk
    with st.expander(f"[{number}] TS {chunk.spec}, clause {chunk.clause}: {chunk.title}"):
        if chunk.path:
            st.caption(chunk.path)
        st.text(chunk.text)
        st.markdown(
            f"[TS {chunk.spec} on 3gpp.org]({spec_url(chunk.spec)}) (indexed version {chunk.version})"
        )


def show_result(result):
    if not result.covered:
        st.warning("The specs loaded here don't seem to answer that, so I won't guess. Closest clauses:")
        for number, passage in enumerate(result.passages[:3], 1):
            show_passage(number, passage)
        return
    st.markdown(result.text)
    if result.unverified:
        st.warning(f"Check these yourself, they aren't in the cited clauses: {', '.join(result.unverified)}")
    st.subheader("Sources")
    for number in result.cited:
        show_passage(number, result.passages[number - 1])


def ask(question):
    if st.session_state.asked >= QUESTIONS_PER_VISIT:
        st.info("You've reached the question limit for this visit.")
        return
    st.session_state.asked += 1
    try:
        with st.spinner("Searching the specs..."):
            result = cached_answer(question)
    except ValueError as error:
        st.info(str(error))
    except RateLimitError:
        st.error("The free AI quota is used up for now. Please try again later.")
    except answer.AnswerError:
        st.error("I couldn't write an answer with valid citations. Try rewording the question.")
    except (APIError, RuntimeError):
        logging.exception("Answer failed")
        st.error("Something went wrong while answering. Please try again.")
    else:
        show_result(result)


st.session_state.setdefault("asked", 0)
st.title("5G specs assistant")
st.write("Ask a 5G question. The answer comes from the 3GPP standards and links to the exact clauses.")

with st.sidebar:
    st.subheader("What it covers")
    st.write("Eight Release 18 specifications:")
    st.markdown("\n".join(f"- [TS {spec}]({spec_url(spec)}): {name}" for spec, name in SPECS.items()))
    st.caption("Not affiliated with 3GPP. AI can misread a clause, so check the source before relying on it.")


def use_example(example):
    st.session_state.question = example


for example in EXAMPLES:
    st.button(example, on_click=use_example, args=(example,))
with st.form("ask", border=False):
    typed = st.text_input("Your question", key="question", max_chars=answer.MAX_QUESTION_CHARS)
    st.form_submit_button("Ask", type="primary")
if typed.strip():
    ask(typed.strip())
