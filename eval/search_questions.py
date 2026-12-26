"""Plain-language questions labelled with the clauses that answer them.

Written from the table of contents before the first search was run. A label also
accepts its sub-clauses: "38.321 5.7" matches 5.7.1 but not 5.70.
"""

QUESTIONS = [
    ("What does the phone do if a handover does not finish in time?", ["38.331 5.3.5.8.3"]),
    ("How does a phone decide that its radio link has failed?", ["38.331 5.3.10.3", "38.300 9.2.7"]),
    ("What happens when T311 runs out?", ["38.331 5.3.7.6"]),
    ("What happens if the network never answers an RRC setup request and T300 expires?", ["38.331 5.3.3.7"]),
    ("How does a phone recover its connection after losing it?", ["38.331 5.3.7", "38.300 9.2.3.3"]),
    (
        "Which measurement event fires when a neighbour cell becomes better than the current one by an offset?",
        ["38.331 5.5.4.4"],
    ),
    ("What is measurement event A2?", ["38.331 5.5.4.3"]),
    ("When is event A5 triggered?", ["38.331 5.5.4.6"]),
    ("How are measurement gaps set up?", ["38.331 5.5.2.9"]),
    ("What should a phone do when it cannot read essential system information?", ["38.331 5.2.2.5"]),
    (
        "How can a phone ask for system information that is not being broadcast?",
        ["38.331 5.2.2.3.3", "38.331 5.2.2.3.4", "38.300 7.3"],
    ),
    ("What does a phone do after T302 stops and access barring is lifted?", ["38.331 5.3.14.4"]),
    (
        "How does a phone save battery by not listening to the control channel all the time?",
        ["38.321 5.7", "38.300 11"],
    ),
    ("How does a phone ask the base station for uplink resources?", ["38.321 5.4.4", "38.300 10.3"]),
    ("How does the phone tell the network how much data it has waiting to send?", ["38.321 5.4.5"]),
    ("What triggers a power headroom report?", ["38.321 5.4.6"]),
    ("How does a phone pick a random access preamble?", ["38.321 5.1.2"]),
    ("What happens when no random access response is received?", ["38.321 5.1.4"]),
    ("How is contention resolved during random access?", ["38.321 5.1.5", "38.213 8.4", "38.300 9.2.6"]),
    ("How does a phone detect and recover from beam failure?", ["38.321 5.17", "38.300 9.2.8", "38.213 6"]),
    ("How is uplink timing kept aligned?", ["38.321 5.2", "38.300 9.2.9", "38.213 4.2"]),
    ("What are the conditions for a cell to be suitable to camp on by signal level?", ["38.304 5.2.3.2"]),
    ("How are neighbouring cells on the same frequency ranked in idle mode?", ["38.304 5.2.4.6"]),
    ("How does a phone work out which paging occasion to monitor?", ["38.304 7.1"]),
    ("How do cell reselection rules change for a fast-moving phone?", ["38.304 5.2.4.3", "38.304 5.2.4.7.1"]),
    (
        "How many bandwidth parts can be configured and how does a phone use them?",
        ["38.213 12", "38.300 7.8", "38.300 6.10", "38.321 5.15"],
    ),
    (
        "How does a phone keep both source and target connections during handover?",
        ["38.213 15", "38.300 9.2.3.2", "23.502 4.9.1.3.3a"],
    ),
    ("What is a conditional handover?", ["38.300 9.2.3.4", "38.331 5.3.5.13"]),
    ("What does RRC_INACTIVE mean for the core network?", ["23.501 5.3.3.2.5", "38.300 9.2.2"]),
    ("What are the three session and service continuity modes?", ["23.501 5.6.9"]),
    ("Which 5QI value is used for conversational voice?", ["23.501 5.7.4"]),
    ("What is a 5QI?", ["23.501 5.7.2.1"]),
    ("How does reflective QoS work?", ["23.501 5.7.5"]),
    ("What makes up an S-NSSAI?", ["23.501 5.15.2"]),
    ("What does the AMF do?", ["23.501 6.2.1"]),
    ("What is the job of the UPF?", ["23.501 6.2.3"]),
    ("What are the steps for a phone to register with the 5G core?", ["23.502 4.2.2.2"]),
    ("How is a PDU session created when the phone requests it?", ["23.502 4.3.2.2", "24.501 6.4.1"]),
    (
        "How does a phone move from idle to connected to send data to the core?",
        ["23.502 4.2.3.2", "24.501 5.6.1"],
    ),
    (
        "What does the phone do if network authentication fails its check?",
        ["24.501 5.4.1.3.6", "24.501 5.4.1.3.7", "24.501 5.4.1.2"],
    ),
]


def matches(spec, clause, labels):
    return any(
        spec == s and (clause == c or clause.startswith(c + "."))
        for s, c in (label.split(" ") for label in labels)
    )
