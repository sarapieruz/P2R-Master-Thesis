"""
EBA Stress Test loader: extract P2R and CET1 depletion across vintages.

This module reads the EBA stress test TRA_OTH.csv files (vintages 2021, 2023, 2025)
and extracts:
- P2R at stress test starting point (the real SREP P2R, scenario 1)
- CET1 fully loaded ratio across all (period, scenario) combinations,
  used to compute the maximum CET1 depletion under adverse scenario.

The item codes follow the EBA year-prefix pattern (e.g., 213784, 2337084, 2537084
for total P2R across the three vintages). The mapping is hard-coded here because
the stress test data dictionaries are smaller and not as standardized as the
Transparency Exercise SDD.
"""

import pandas as pd
from pathlib import Path


# ============================================================
# CONFIGURATION
# ============================================================

# For each stress test vintage:
#   - start_period: end-of-year reference for the SREP P2R applicable in vintage+0 (e.g. ST2021 → P2R 2021)
#   - p2r_item: total P2R (CET1 + AT1 + T2)
#   - cet1_fl_item: CET1 ratio fully loaded
#   - adverse_periods: 3-year projection periods under adverse scenario
STRESS_TEST_CONFIG = {
    '2021': {
        'start_period':       202012,
        'p2r_item':            213784,
        'cet1_fl_item':        213109,
        'adverse_periods':    [202112, 202212, 202312],
    },
    '2023': {
        'start_period':       202212,
        'p2r_item':           2337084,
        'cet1_fl_item':       2331009,
        'adverse_periods':    [202312, 202412, 202512],
    },
    '2025': {
        'start_period':       202412,
        'p2r_item':           2537084,
        'cet1_fl_item':       2531009,
        'adverse_periods':    [202512, 202612, 202712],
    },
}


# ============================================================
# CORE FUNCTIONS
# ============================================================

def load_stress_test_tra_oth(vintage: str, file_path: Path) -> pd.DataFrame:
    """Load a TRA_OTH.csv stress test file with consistent type handling."""
    df = pd.read_csv(file_path, encoding='latin-1', low_memory=False)
    df['Amount'] = pd.to_numeric(df['Amount'], errors='coerce')
    return df


def extract_p2r(df: pd.DataFrame, vintage: str) -> pd.DataFrame:
    """
    Extract the real P2R (scenario 1, starting period) from a stress test file.

    Banks with P2R = 0 are excluded as they are non-SSM (Polish, Swedish banks
    reported in EBA stress tests but supervised by their national authorities).

    Returns columns: LEI_Code, Bank_name, Country_code, p2r_<year>, source
    """
    cfg = STRESS_TEST_CONFIG[vintage]
    p2r_year = int(vintage)  # P2R from ST<X> is applicable in year X (e.g. ST2021 → P2R 2021)

    p2r_rows = df[
        (df['Item'] == cfg['p2r_item']) &
        (df['Scenario'] == 1) &
        (df['Period'] == cfg['start_period'])
    ].copy()

    # Filter to SSM banks only (non-zero P2R)
    p2r_clean = p2r_rows[p2r_rows['Amount'] > 0][
        ['LEI_Code', 'Bank_name', 'Country_code', 'Amount']
    ].copy()
    p2r_clean = p2r_clean.rename(columns={'Amount': f'p2r_{p2r_year}'})
    p2r_clean['source'] = f'ST{vintage}'

    return p2r_clean


def extract_cet1_depletion(df: pd.DataFrame, vintage: str) -> pd.DataFrame:
    """
    Compute maximum CET1 depletion under adverse scenario.

    Depletion = CET1_ratio (starting point, scenario 1)
              - min(CET1_ratio over adverse periods, scenario 3)

    This is the standard SREP/EBA metric used as input for the P2G bucketing
    and qualitatively for the P2R risk governance component.

    Returns columns: LEI_Code, Bank_name, Country_code, cet1_start_<year>,
                     cet1_min_adverse, cet1_depletion, stress_test_vintage
    """
    cfg = STRESS_TEST_CONFIG[vintage]
    start_year = cfg['start_period'] // 100  # 202012 → 2020

    cet1_rows = df[df['Item'] == cfg['cet1_fl_item']].copy()

    cet1_pivot = cet1_rows.pivot_table(
        index='LEI_Code',
        columns=['Period', 'Scenario'],
        values='Amount'
    )

    cet1_start = cet1_pivot[(cfg['start_period'], 1)]
    adverse_cols = [(p, 3) for p in cfg['adverse_periods']]
    cet1_min_adverse = cet1_pivot[adverse_cols].min(axis=1)

    depletion = pd.DataFrame({
        'LEI_Code': cet1_pivot.index,
        f'cet1_start_{start_year}': cet1_start.values,
        'cet1_min_adverse': cet1_min_adverse.values,
        'cet1_depletion': (cet1_start - cet1_min_adverse).values,
        'stress_test_vintage': int(vintage),
    })

    # Add bank name and country from the raw data
    depletion = depletion.merge(
        cet1_rows[['LEI_Code', 'Bank_name', 'Country_code']].drop_duplicates(),
        on='LEI_Code'
    )

    return depletion


def process_stress_test(vintage: str, file_path: Path):
    """
    Convenience wrapper: load + extract P2R + extract depletion in one call.

    Returns (p2r_df, depletion_df).
    """
    df = load_stress_test_tra_oth(vintage, file_path)
    p2r = extract_p2r(df, vintage)
    depletion = extract_cet1_depletion(df, vintage)
    return p2r, depletion
