import json
from types import SimpleNamespace

import httpx
import pytest
from groq import RateLimitError

from specs_assistant.answer import AnswerError, cited_numbers, unverified_terms, write_answer
from specs_assistant.parse import Chunk
from specs_assistant.store import Passage

CHUNK = Chunk("38.331", "18.0.0", "5.3.7.6", "T311 expiry", "", 0, "Upon T311 expiry, go to RRC_IDLE.")
PASSAGES = [Passage(CHUNK, 1.0)]


UNCITED = "The phone does something that nobody can check here.\nIt goes idle [1]."


def reply(answer, covered=True):
    return json.dumps({"covered": covered, "answer": answer})


class FakeGroq:
    def __init__(self, *replies):
        self.replies, self.requests = list(replies), []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **request):
        self.requests.append(request)
        content = self.replies.pop(0)
        if isinstance(content, Exception):
            raise content
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
            usage=SimpleNamespace(total_tokens=10),
        )


def test_good_answer_passes():
    result = write_answer(FakeGroq(reply("It goes idle after T311 [1].")), "q", PASSAGES)
    assert (result.covered, result.cited, result.unverified) == (True, [1], [])


@pytest.mark.parametrize(
    "bad", [reply("No citation."), reply("Made up [7]."), reply(UNCITED), reply(""), "{"]
)
def test_bad_answer_is_sent_back_once(bad):
    client = FakeGroq(bad, reply("Fixed [1]."))
    result = write_answer(client, "q", PASSAGES)
    assert (result.text, result.tokens) == ("Fixed [1].", 20)
    assert "Rejected" in client.requests[1]["messages"][-1]["content"]


def test_never_returns_an_answer_that_fails_the_check():
    with pytest.raises(AnswerError):
        write_answer(FakeGroq(reply("Bad [9]."), reply("Bad [9].")), "q", PASSAGES)


def test_refusal_and_no_passages():
    assert not write_answer(FakeGroq(reply("", covered=False)), "q", PASSAGES).covered
    assert not write_answer(FakeGroq(), "q", []).covered


def test_rate_limit_switches_model():
    request = httpx.Request("POST", "https://example.test")
    limited = RateLimitError("limit", response=httpx.Response(429, request=request), body=None)
    client = FakeGroq(limited, reply("Fine [1]."))
    assert write_answer(client, "q", PASSAGES, ("big", "small")).model == "small"


def test_invented_timers_and_clauses_are_flagged():
    assert unverified_terms("T311 then T399, see 5.3.7.6 and 5.3.9.9 [1]", PASSAGES) == ["5.3.9.9", "T399"]


def test_citation_formats():
    assert cited_numbers("a [1][3], b [2, 4]") == [1, 2, 3, 4]
