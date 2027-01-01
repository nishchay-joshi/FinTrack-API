from decimal import Decimal
from typing import Annotated

from fastapi import Path
from pydantic import AfterValidator, Field, StringConstraints

# Largest value a PostgreSQL INTEGER column can hold.
MAX_ID = 2_147_483_647

DbId = Annotated[int, Field(ge=1, le=MAX_ID)]
PathId = Annotated[int, Path(ge=1, le=MAX_ID)]

# Exact amounts with at most two decimal places, matching the amount column.
Money = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2, allow_inf_nan=False)]


def _blank_to_none(value: str | None) -> str | None:
    return value or None


# PostgreSQL text columns cannot store NUL characters.
_NO_NUL = r"^[^\x00]*$"

Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=50, pattern=_NO_NUL),
]


def _optional_text(max_length: int):
    return Annotated[
        Annotated[
            str,
            StringConstraints(strip_whitespace=True, max_length=max_length, pattern=_NO_NUL),
        ] | None,
        AfterValidator(_blank_to_none),
    ]


Description = _optional_text(100)
Note = _optional_text(50)
