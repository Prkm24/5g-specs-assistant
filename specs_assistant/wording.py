"""Add the specs' own words to questions asked in everyday language.

A fixed list, not an AI rewrite: in tests a small model invented timer names, which
sent the search to the wrong clauses.
"""

import re

TERMS = [
    (r"\b(phones?|handsets?|mobiles?|devices?)\b", "UE"),
    (r"\b(base stations?|(cell )?towers?)\b", "gNB"),
    (r"\b(runs? out|times? out|expires?)\b", "expiry"),
    (
        r"\bhandover\b.*\b(fail\w*|not finish|not complete|too long|los\w+|drops?)\b"
        r"|\b(fail\w*|los\w+|drops?|dropped)\b.*\bhandover\b",
        "T304 expiry reconfiguration with sync failure RRC connection re-establishment",
    ),
    (r"\b(los\w+|drops?|dropped)\b.*\b(connection|signal|link|call)\b", "radio link failure"),
    (
        r"\b(recovers?|reconnects?|get back)\b.*\bconnection\b|\breconnects?\b",
        "RRC connection re-establishment",
    ),
    (r"\bbattery\b", "power saving discontinuous reception DRX"),
    (r"\bdata\b.*\bwaiting\b", "buffer status report BSR"),
    (r"\buplink resources?\b", "scheduling request SR"),
    (r"\bidle\b", "RRC_IDLE"),
    (r"\binactive\b", "RRC_INACTIVE"),
    (r"\bnetwork slices?\b", "S-NSSAI NSSAI"),
    (r"\bcore( network)?\b", "5GC AMF"),
    (r"\bcamp(s|ed|ing)?\b", "cell selection criterion S"),
]


def add_spec_terms(question):
    """'What if T311 runs out?' -> 'What if T311 runs out? (expiry)'"""
    found = [term for pattern, term in TERMS if re.search(pattern, question, re.IGNORECASE)]
    return f"{question} ({'; '.join(found)})" if found else question
