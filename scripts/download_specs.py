"""Download the newest Release 18 version of each spec from 3gpp.org into data/raw."""

import re
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

import httpx

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
ARCHIVE = "https://www.3gpp.org/ftp/Specs/archive"
RELEASE_LETTER = "i"  # 3GPP file names use one letter per release: h=17, i=18, j=19
SPECS = {
    "23.501": "5G system architecture",
    "23.502": "5G system procedures",
    "24.501": "Phone to core network signalling (NAS)",
    "38.213": "Physical layer control procedures",
    "38.300": "5G radio overall description",
    "38.304": "Idle and inactive mode procedures",
    "38.321": "MAC protocol",
    "38.331": "Radio resource control (RRC)",
}


def newest(names):
    """Versions are base 36, so 'if0' (18.15.0) is newer than 'ia0' (18.10.0)."""
    return max(names, key=lambda name: int(name, 36))


def download(spec):
    folder = f"{ARCHIVE}/{spec.split('.')[0]}_series/{spec}/"
    prefix = spec.replace(".", "")
    with httpx.Client(timeout=120, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as http:
        listing = http.get(folder).raise_for_status().text
        versions = set(re.findall(rf"{prefix}-({RELEASE_LETTER}[0-9a-z]{{2}})\.zip", listing))
        if not versions:
            raise RuntimeError(f"No Release 18 version of {spec} found")
        code = newest(versions)
        version = ".".join(str(int(c, 36)) for c in code)
        target = RAW / f"{spec}_v{version}"
        if target.exists():
            return f"{spec} v{version}: already downloaded"
        data = http.get(f"{folder}{prefix}-{code}.zip").raise_for_status().content

    with zipfile.ZipFile(BytesIO(data)) as archive:
        documents = [n for n in archive.namelist() if n.lower().endswith(".docx")]
        if not documents:
            raise RuntimeError(f"No .docx in {spec} {code}: {archive.namelist()}")
        target.mkdir(parents=True)
        for name in documents:
            (target / Path(name).name).write_bytes(archive.read(name))
    return f"{spec} v{version}: {len(documents)} file(s)"


def main():
    failed = False
    with ThreadPoolExecutor(4) as pool:
        jobs = {spec: pool.submit(download, spec) for spec in SPECS}
        for spec, job in jobs.items():
            try:
                print(job.result())
            except Exception as error:
                failed = True
                print(f"{spec}: FAILED: {error}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
