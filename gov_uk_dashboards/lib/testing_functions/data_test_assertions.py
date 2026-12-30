"""Data test assertions for use in testing data."""

import csv
import warnings
from datetime import date, datetime
from pathlib import Path
from typing import Annotated, Type

import polars as pl
from pydantic import BaseModel, ValidationError, StringConstraints

from gov_uk_dashboards.lib.testing_functions.data_test_helper_functions import (
    extract_main_type,
)

PYDANTIC_TO_POLARS = {
    str: pl.Utf8,
    int: pl.Int64,
    float: pl.Float64,
    bool: pl.Boolean,
    date: pl.Date,
    datetime: pl.Datetime,
}

NonEmptyString = Annotated[
    str,
    StringConstraints(min_length=1, pattern=r"\S"),
]


def _read_dataframe(absolute_filepath: str) -> pl.DataFrame:
    """Read a supported data file into a Polars DataFrame."""
    suffix = Path(absolute_filepath).suffix.lower()

    if suffix == ".csv":
        return pl.read_csv(
            absolute_filepath,
            infer_schema_length=10_000,
        )

    if suffix == ".parquet":
        return pl.read_parquet(absolute_filepath)

    raise ValueError(f"Unsupported file format: {suffix}")


def columns_are_valid(
    absolute_filepath: str,
    desired_column_names: list[str],
):
    """Check that the file contains the expected column names."""
    suffix = Path(absolute_filepath).suffix.lower()

    if suffix == ".csv":
        with open(
            absolute_filepath,
            newline="",
            encoding="utf-8-sig",
        ) as file:
            actual_column_names = csv.DictReader(file).fieldnames

    elif suffix == ".parquet":
        actual_column_names = list(pl.read_parquet_schema(absolute_filepath).keys())

    else:
        raise ValueError(f"Unsupported file format: {suffix}")

    assert sorted(actual_column_names) == sorted(desired_column_names), (
        f"columns_are_valid test failed for "
        f"{Path(absolute_filepath).name}\n"
        f"Actual:   {actual_column_names}\n"
        f"Expected: {desired_column_names}"
    )


def contains_no_duplicate_rows(absolute_filepath: str):
    """Check that the file contains no duplicate rows."""
    df = _read_dataframe(absolute_filepath)

    num_duplicate_rows = df.is_duplicated().sum()

    assert num_duplicate_rows == 0, (
        f"contains_no_duplicate_rows test failed for "
        f"{Path(absolute_filepath).name}: "
        f"{num_duplicate_rows} duplicate rows found"
    )


def df_has_correct_column_types(
    absolute_filepath: str,
    schema: Type[BaseModel],
) -> None:
    """Assert that column types match those defined by a Pydantic schema.

    Column order is ignored. CSV types are inferred, whereas
    Parquet types are read from the stored schema.
    """
    expected_schema = {
        field: PYDANTIC_TO_POLARS[extract_main_type(annotation)]
        for field, annotation in schema.__annotations__.items()
    }

    df = _read_dataframe(absolute_filepath)

    actual_schema = dict(df.schema)

    assert actual_schema == expected_schema, (
        f"The DataFrame schema does not match the expected schema "
        f"for {Path(absolute_filepath).name}.\n"
        f"Actual:   {actual_schema}\n"
        f"Expected: {expected_schema}"
    )


def df_has_valid_schema(
    absolute_filepath: str,
    schema: Type[BaseModel],
):
    """Validate a data file against a Pydantic model schema.

    If the schema has a from_polars method, perform column-level
    validation. Otherwise, validate each row individually.
    """
    df = _read_dataframe(absolute_filepath)

    if hasattr(schema, "from_polars"):
        try:
            schema.from_polars(df)
        except ValidationError as e:
            print(e)
            raise
    else:
        valid_rows = True

        for row in df.iter_rows(named=True):
            try:
                schema(**row)
            except ValidationError as e:
                valid_rows = False
                print(e)
                break

        assert valid_rows


# Deprecated functions retained for backwards compatibility.


def csv_columns_are_valid(
    csv_absolute_filepath: str,
    desired_column_names: list[str],
):
    """Deprecated. Use columns_are_valid instead."""
    warnings.warn(
        "csv_columns_are_valid is deprecated. Use columns_are_valid instead.",
        DeprecationWarning,
        stacklevel=2,
    )
    columns_are_valid(csv_absolute_filepath, desired_column_names)


def cvs_contains_no_duplicate_rows(csv_absolute_filepath: str):
    """Deprecated. Use contains_no_duplicate_rows instead."""
    warnings.warn(
        "cvs_contains_no_duplicate_rows is deprecated. "
        "Use contains_no_duplicate_rows instead.",
        DeprecationWarning,
        stacklevel=2,
    )
    contains_no_duplicate_rows(csv_absolute_filepath)


def inferred_df_has_correct_column_types(
    csv_absolute_filepath: str,
    schema: Type[BaseModel],
) -> None:
    """Deprecated. Use df_has_correct_column_types instead."""
    warnings.warn(
        "inferred_df_has_correct_column_types is deprecated. "
        "Use df_has_correct_column_types instead.",
        DeprecationWarning,
        stacklevel=2,
    )
    df_has_correct_column_types(csv_absolute_filepath, schema)
