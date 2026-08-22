"""Fingerprint-aware helpers for cached ArviZ inference data."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Iterable

import arviz as az
import pandas as pd


CACHE_SCHEMA_VERSION = "2026-08-21-v2"


def dataframe_fingerprint(
    frame: pd.DataFrame,
    columns: Iterable[str],
    formula: str,
) -> str:
    """Hash the ordered model data and specification used to fit a trace."""
    model_data = frame.loc[:, list(columns)].reset_index(drop=True)
    row_hashes = pd.util.hash_pandas_object(model_data, index=True).values
    digest = hashlib.sha256()
    digest.update(CACHE_SCHEMA_VERSION.encode())
    digest.update(formula.encode())
    digest.update(row_hashes.tobytes())
    return digest.hexdigest()


def load_trace_if_current(path: Path, fingerprint: str):
    """Return a cached trace only when its stored fingerprint matches."""
    if not path.exists():
        return None
    inference = az.from_netcdf(path)
    stored = inference.posterior.attrs.get("data_fingerprint")
    if stored == fingerprint:
        print(f"Loaded current cached trace: {path}")
        return inference
    print(f"Ignoring stale cached trace: {path}")
    return None


def save_trace(inference, path: Path, fingerprint: str, formula: str) -> None:
    """Store a trace with the data/specification fingerprint used to fit it."""
    inference.posterior.attrs["data_fingerprint"] = fingerprint
    inference.posterior.attrs["model_formula"] = formula
    inference.posterior.attrs["cache_schema_version"] = CACHE_SCHEMA_VERSION
    inference.to_netcdf(path)
    print(f"Fitted trace saved: {path}")
