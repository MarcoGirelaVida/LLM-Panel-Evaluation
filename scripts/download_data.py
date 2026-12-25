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

# The scores of eight judges on LMArena duels, for the seventh study. Kargi & Salinas, CC BY 4.0.
SOFT_ELO = f"{HUB}/kbora/SoftElo/resolve/4608e45a522d3f569061ff462d7e4ee934c77d7f/data"
# fmt: off
SOFT_ELO_FILES = {
    "lmarena100k/annotations_deepseek_v3_2.parquet":
        "9fb56e15cf9ce9f46618ccd3ec0e9996e28b66f90e836de851fdc8e330f61f0a",
    "lmarena100k/annotations_gemma4_26b_a4b.parquet":
        "aa1b365251c87e46b4cddcefefef777dc68a79fbae26042d0d8e0170fcab5ca2",
    "lmarena100k/annotations_gemma4_e4b.parquet":
        "b9b78bcc21d5d19ff9fa0077daeb3fa232f903e5566c385700c343262aa94f63",
    "lmarena100k/annotations_gpt_oss_120b.parquet":
        "e4600db092a5233fae2f3521b5789a436b4fe2b57ecedad7e07649cd7f438ee8",
    "lmarena100k/annotations_gpt_oss_20b.parquet":
        "7c5ad1252d6c9094182c4bb019865850521556b7dc6a7e651a7ef008bd6b586c",
    "lmarena100k/annotations_llama_3_3_70b.parquet":
        "202443c13d334a8c0543c631f48e14fce9c1267c0c9d0cf6dc64e4f1f3d08a7b",
    "lmarena100k/annotations_qwen3_32b.parquet":
        "f29d9cfca318362f88365af00f9f33c3129937da09ea84d17b89dfab8afed64e",
    "lmarena100k/annotations_qwen3_5_27b.parquet":
        "c6cd9db2e96346a622dba6c76c3cb659508eaa7a8e0d2b14369871a12f0cdcf5",
    "lmarena140k/annotations_deepseek_v3_2.parquet":
        "4eb0d8bf0d0aae683269899fa25bbc426ef6f2d11b9087ddc958e3fc03a0ea75",
    "lmarena140k/annotations_gemma4_26b_a4b.parquet":
        "725671295e2bfaa6044501edf50058b8d2681e3bdbe5b32dddd4906614886206",
    "lmarena140k/annotations_gemma4_e4b.parquet":
        "c7323c73d0f7c90a5889ca49fe57a976f6edd956dcee5c35b8dbfc14535914ad",
    "lmarena140k/annotations_gpt_oss_120b.parquet":
        "95c9176fa0a7fa3d849d47f4d6cb5d83781473d106304ef4da3b6b1d29eac26e",
    "lmarena140k/annotations_gpt_oss_20b.parquet":
        "cf99ac34ab84e31ff59733dfe28d5694192d7526edf33901671a65b81a0d6b1d",
    "lmarena140k/annotations_llama_3_3_70b.parquet":
        "6a1469e22326a70b2bea9824f0a671c71dc443719bc5e0f213d8565ce6c711f8",
    "lmarena140k/annotations_qwen3_5_27b.parquet":
        "73725726c38422ccb004d7c5a680513ab8437e0aaa0f0280b1e4ffdc21fcf53d",
}
# fmt: on
FILES |= {
    f"softelo/{name.replace('/', '__')}": (f"{SOFT_ELO}/{name}", checksum)
    for name, checksum in SOFT_ELO_FILES.items()
}


def download(url: str) -> bytes:
    request = urllib.request.Request(url)
    if url == OFFICIAL:  # the token only goes to the gated file
        request.add_unredirected_header("Authorization", f"Bearer {os.environ['HF_TOKEN']}")
    with urllib.request.urlopen(request, timeout=300) as answer:
        content: bytes = answer.read()
    return content


def main() -> None:
    for name, (url, checksum) in FILES.items():
        path = RAW / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_bytes(download(url))
        found = hashlib.sha256(path.read_bytes()).hexdigest()
        if found != checksum:
            raise SystemExit(f"{name} is not the published file: checksum {found}")
        print(f"{name}: ok")


if __name__ == "__main__":
    main()
