"""Download the TeleQnA benchmark (MIT licence) into data/teleqna.json.

Its authors password-protect the file, with a published password, so the questions
don't leak into model training data. For the same reason, don't commit the questions.
"""

import json
from io import BytesIO
from pathlib import Path

import httpx
import pyzipper

URL = "https://raw.githubusercontent.com/netop-team/TeleQnA/HEAD/TeleQnA.zip"
PASSWORD = b"teleqnadataset"
TARGET = Path(__file__).resolve().parent.parent / "data" / "teleqna.json"


def main():
    data = httpx.get(URL, timeout=120, follow_redirects=True).raise_for_status().content
    with pyzipper.AESZipFile(BytesIO(data)) as archive:
        questions = json.loads(archive.read("TeleQnA.txt", pwd=PASSWORD))
    TARGET.parent.mkdir(exist_ok=True)
    TARGET.write_text(json.dumps(questions, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(questions)} questions saved to {TARGET}")


if __name__ == "__main__":
    main()
