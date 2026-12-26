"""Written before trying search changes, to check choices made on search_questions.py.

They overturned the first choice (meaning-only search), so they have since influenced
the design and no longer count as unseen.
"""

HELDOUT = [
    (
        "What does the phone do when it gets a handover command from the network?",
        ["38.331 5.3.5.5.2", "38.331 5.3.5.3", "38.300 9.2.3"],
    ),
    (
        "When does a phone go from connected to inactive state?",
        ["38.331 5.3.8", "38.300 9.2.2", "23.502 4.8.1.1"],
    ),
    (
        "What does the phone do when the network rejects its RRC setup request?",
        ["38.331 5.3.3.5", "38.331 5.3.15"],
    ),
    (
        "How does a phone resume a suspended RRC connection?",
        ["38.331 5.3.13", "38.300 9.2.2.4", "23.502 4.8.2.2"],
    ),
    ("What is measurement event A4?", ["38.331 5.5.4.5"]),
    ("What does the phone do when it receives a paging message?", ["38.331 5.3.2"]),
    ("How does the phone tell the network what features it supports?", ["38.331 5.6.1", "23.501 5.4.4"]),
    ("How is integrity protection and ciphering switched on over the radio?", ["38.331 5.3.4"]),
    ("How are secondary cells switched on and off?", ["38.321 5.9", "38.300 10.6"]),
    ("How is uplink data shared out between logical channels?", ["38.321 5.4.3", "38.300 10.5"]),
    ("What is a configured grant?", ["38.321 5.8.2", "38.300 10.3"]),
    (
        "How does a phone rank cells on a different frequency with higher priority?",
        ["38.304 5.2.4.5", "38.304 5.2.4.1"],
    ),
    (
        "What is an access category and how is a barred attempt handled?",
        ["38.331 5.3.14", "24.501 4.5", "38.300 7.4"],
    ),
    ("How is uplink shared channel transmit power calculated?", ["38.213 7.1"]),
    ("How does the phone find which control channel candidates to monitor?", ["38.213 10.1"]),
    ("What does the SMF do?", ["23.501 6.2.2"]),
    ("What is edge computing support in the 5G core?", ["23.501 5.13"]),
    (
        "How does a phone register for only network slices it is allowed to use?",
        ["23.501 5.15.5", "24.501 4.6.2", "23.501 5.15.4"],
    ),
    ("How is a PDU session released?", ["23.502 4.3.4", "24.501 6.4.3", "24.501 6.3.3"]),
    ("What is a 5G-GUTI?", ["23.501 5.9.4", "24.501 5.3.3"]),
]
