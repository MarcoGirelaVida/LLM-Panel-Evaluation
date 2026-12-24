"""Download the raw data into data/raw/ and check that every file is the published one.

    pixi run data

Preference Dissection is gated: accept the terms on its Hugging Face page, create a read-only token
and put it into the environment variable HF_TOKEN. Without a token, the script takes an open copy of
the same file. The checksum proves that both are identical, byte by byte.
"""

from __future__ import annotations

import hashlib
import os
import urllib.request
from pathlib import Path

RAW = Path(__file__).parents[1] / "data" / "raw"
HUB = "https://huggingface.co/datasets"
PD_FILE = "resolve/main/data/train-00000-of-00001-ef26d1478acef50b.parquet"
OFFICIAL = f"{HUB}/GAIR/preference-dissection/{PD_FILE}"
OPEN_COPY = f"{HUB}/Preference-Dissection/preference-dissection/{PD_FILE}"
MTBENCH = f"{HUB}/lmsys/mt_bench_human_judgments/resolve/main/data"
MULTIPREF = f"{HUB}/allenai/multipref/resolve/main"  # licence ODC-BY, for the second study

# File name, address and SHA-256 checksum as published by Hugging Face.
FILES = {
    "preference_dissection.parquet": (
        OFFICIAL if os.environ.get("HF_TOKEN") else OPEN_COPY,
        "8ab619a21ab33f7f2bc59450ad9fbdbfeef161bba995a17a1004a18cab7dca70",
    ),
    "mtbench_human.parquet": (
        f"{MTBENCH}/human-00000-of-00001-25f4910818759289.parquet",
        "4877bc46a40929f4082c3c79593700fb897b1d6c7f4c473032694a01322f5769",
    ),
    "mtbench_gpt4_pair.parquet": (
        f"{MTBENCH}/gpt4_pair-00000-of-00001-c0b431264a82ddc0.parquet",
        "57068327ffb5f8fddb15fedbbfe40b26fe862da2326331e5cf64a42320a00e71",
    ),
    "multipref.parquet": (
        f"{MULTIPREF}/data/train-00000-of-00001.parquet",
        "14dfd204e4e25e426a49904e738e1edd5269bc5fcd5fc3b2b9344864c3569d87",
    ),
    "multipref_gpt4.parquet": (
        f"{MULTIPREF}/gpt4_overall_binarized/train-00000-of-00001.parquet",
        "ac88d93bff37b9a59b89c1c45702375f762f2d8b7a03f60bb8aea1ad7322e221",
    ),
}


def download(url: str) -> bytes:
    request = urllib.request.Request(url)
    if url == OFFICIAL:  # the token only goes to the gated file
        request.add_unredirected_header("Authorization", f"Bearer {os.environ['HF_TOKEN']}")
    with urllib.request.urlopen(request, timeout=300) as answer:
        content: bytes = answer.read()
    return content


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for name, (url, checksum) in FILES.items():
        path = RAW / name
        if not path.exists():
            path.write_bytes(download(url))
        found = hashlib.sha256(path.read_bytes()).hexdigest()
        if found != checksum:
            raise SystemExit(f"{name} is not the published file: checksum {found}")
        print(f"{name}: ok")


if __name__ == "__main__":
    main()
