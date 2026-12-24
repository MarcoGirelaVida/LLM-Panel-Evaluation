"""Made-up tables that look like the real files. Real rows are never committed."""

import numpy as np
import pandas as pd
import pytest

from judgecommittee.simulate import World, as_file_table, make_votes
from judgecommittee.votes import Votes


@pytest.fixture
def rng() -> np.random.Generator:
    return np.random.default_rng(32)


@pytest.fixture
def votes(rng: np.random.Generator) -> Votes:
    return make_votes(World(), 2000, rng)


@pytest.fixture
def table(votes: Votes) -> pd.DataFrame:
    return as_file_table(votes)
