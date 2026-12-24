"""Unit tests for extracting underlying Python types from type annotations."""

from typing import Annotated, Literal, Optional

import pytest
from pydantic import Field, confloat

from gov_uk_dashboards.lib.testing_functions.data_test_helper_functions import (
    extract_main_type,
)


@pytest.mark.parametrize(
    "annotation, expected_type",
    [
        (str, str),
        (int, int),
        (float, float),
        (bool, bool),
        (Optional[str], str),
        (Optional[int], int),
        (Literal["England", "Wales"], str),
        (Literal[3, 101], int),
        (Literal[True, False], bool),
        (Literal["England", None], str),
        (Literal[3, 101, None], int),
        (Optional[Literal[3, 101]], int),
        (confloat(ge=0), float),
        (Optional[confloat(ge=0)], float),
        (Annotated[float, Field(ge=0)], float),
        (Optional[Annotated[float, Field(ge=0)]], float),
    ],
)
def test_extract_main_type(annotation, expected_type):
    """Ensure the underlying Python type is correctly extracted."""
    assert extract_main_type(annotation) is expected_type


def test_extract_main_type_with_mixed_literal_types():
    """Ensure mixed literal types cannot produce an ambiguous schema."""
    with pytest.raises(ValueError):
        extract_main_type(Literal[1, "England"])
