"""
EBA Transparency loader: extract bank-level variables across vintages.

This module reads the EBA Transparency Exercise CSV files (tr_oth, tr_cre)
across multiple vintages (2020-2025) and harmonizes them into a long panel
with consistent variable names.

The mapping of item codes across vintages is built from the SDD.xlsx of the
most recent vintage (2025), which contains historical item codes for all
previous exercises.
"""

import pandas as pd
from pathlib import Path
from typing import Optional


# ============================================================
# CONFIGURATION
# ============================================================

# Key variables: name -> item code in the 2025 vintage
# The mapping to other vintages is derived dynamically from the SDD
KEY_VARIABLES_2025 = {
    'cet1_ratio_fl':       2520146,   # CET1 ratio fully loaded
    'cet1_ratio_tr':       2520140,   # CET1 ratio transitional
    'total_capital_ratio': 2520142,   # Total capital ratio
    'rwa':                 2520138,   # Total Risk Exposure Amount
    'leverage_ratio_fl':   2520906,   # Leverage ratio fully phased-in
    'profit_loss':         2520335,   # Profit/loss for the year
    'operating_income':    2520316,   # Total operating income net
    'total_assets':        2521010,   # Total assets
    'total_equity':        2521216,   # Total equity
    'impairments':         2520324,   # Loan loss provisions flow
}

VINTAGES = ['2019', '2020', '2021', '2022', '2023', '2024', '2025']


# ============================================================
# CORE FUNCTIONS
# ============================================================

def build_item_mapping(sdd_path: Path) -> dict:
    """
    Build the {vintage: {variable_name: item_code}} mapping from the SDD file.
    
    Parameters
    ----------
    sdd_path : Path
        Path to the SDD.xlsx of the 2025 vintage (it contains historical codes
        for all previous exercises).
    
    Returns
    -------
    dict
        Nested dict: vintage_str -> {variable_name: item_code_int}
    """
    sdd = pd.read_excel(sdd_path, sheet_name='SDD', header=1)
    
    # Filter only the rows of items we care about
    sdd_filtered = sdd[sdd['Item'].isin(KEY_VARIABLES_2025.values())].copy()
    
    # Reverse mapping: item_code_2025 -> variable_name
    item_to_var = {v: k for k, v in KEY_VARIABLES_2025.items()}
    
    mapping = {}
    for vintage in VINTAGES:
        # Column with the right vintage in the SDD
        if vintage == '2025':
            col = 'Item'
        elif vintage == '2020':
            col = 'Item_TR_2020A'  # Autumn version
        else:
            col = f'Item_TR_{vintage}'
        
        if col not in sdd_filtered.columns:
            print(f"WARNING: column {col} not found in SDD")
            continue
        
        vintage_dict = {}
        for _, row in sdd_filtered.iterrows():
            var_name = item_to_var[row['Item']]
            item_code = row[col]
            if pd.notna(item_code):
                vintage_dict[var_name] = int(item_code)
        
        mapping[vintage] = vintage_dict
    
    return mapping


def load_tr_oth_vintage(
    vintage: str,
    data_root: Path,
    item_mapping: dict
) -> pd.DataFrame:
    """
    Load tr_oth.csv of a single vintage, filter only the variables of interest,
    and return a long dataframe with harmonized variable names.
    
    Parameters
    ----------
    vintage : str
        '2020', '2021', ..., '2025'
    data_root : Path
        Path to the data/raw/Covariate_bank-level/ folder
    item_mapping : dict
        Vintage-specific mapping from build_item_mapping()
    
    Returns
    -------
    pd.DataFrame with columns: LEI_Code, NSA, Period, variable, value
    """
    file_path = data_root / f"{vintage}_exercise" / "tr_oth.csv"
    
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    if vintage not in item_mapping:
        raise KeyError(f"No mapping for vintage {vintage}")
    
    vintage_items = item_mapping[vintage]
    
    # Reverse: item_code -> variable_name
    code_to_var = {v: k for k, v in vintage_items.items()}
    items_to_keep = list(code_to_var.keys())
    
    # Read tr_oth - only essential columns
    df = pd.read_csv(file_path, encoding='latin-1', low_memory=False)
    
    # Filter only key items
    df = df[df['Item'].isin(items_to_keep)].copy()
    
    # Convert Amount to numeric
    # Handle US-style thousands separators (e.g. "16,549.5380") used in 2019 vintage
    if df['Amount'].dtype != 'float64' and df['Amount'].dtype != 'int64':
        df['Amount'] = df['Amount'].astype(str).str.replace(',', '', regex=False)
    df['Amount'] = pd.to_numeric(df['Amount'], errors='coerce')
    
    # Map item codes to variable names
    df['variable'] = df['Item'].map(code_to_var)
    
    # Add vintage column for traceability
    df['vintage'] = vintage
    
    # Keep only the essential columns
    df = df[['LEI_Code', 'NSA', 'Period', 'variable', 'Amount', 'vintage']].copy()
    df = df.rename(columns={'Amount': 'value'})
    
    return df


def load_all_tr_oth(data_root: Path, item_mapping: dict) -> pd.DataFrame:
    """
    Load and concatenate tr_oth from all available vintages.
    
    Returns a long dataframe with columns: LEI_Code, NSA, Period, variable, value, vintage
    """
    dfs = []
    for vintage in VINTAGES:
        try:
            df_v = load_tr_oth_vintage(vintage, data_root, item_mapping)
            print(f"[{vintage}] Loaded {len(df_v):,} rows, "
                  f"{df_v['LEI_Code'].nunique()} banks, "
                  f"periods: {sorted(df_v['Period'].unique())}")
            dfs.append(df_v)
        except (FileNotFoundError, KeyError) as e:
            print(f"[{vintage}] SKIPPED: {e}")
    
    return pd.concat(dfs, ignore_index=True)

# ============================================================
# NPL EXTRACTION FROM tr_cre
# ============================================================

# Item codes for "Gross carrying amount on Loans and advances" by vintage
# (built from the SDD mapping - we'll get them dynamically)
NPL_ITEM_2025 = 2520603


def get_npl_item_for_vintage(vintage: str, sdd_path: Path) -> int:
    """
    Find the item code for 'Gross carrying amount on Loans and advances'
    in the given vintage, using the SDD mapping.
    """
    sdd = pd.read_excel(sdd_path, sheet_name='SDD', header=1)
    
    # Find the row corresponding to NPL_ITEM_2025
    npl_row = sdd[sdd['Item'] == NPL_ITEM_2025]
    
    if npl_row.empty:
        raise ValueError(f"NPL item {NPL_ITEM_2025} not found in SDD")
    
    if vintage == '2025':
        col = 'Item'
    elif vintage == '2020':
        col = 'Item_TR_2020A'
    else:
        col = f'Item_TR_{vintage}'
    
    item_code = npl_row[col].iloc[0]
    
    if pd.isna(item_code):
        raise ValueError(f"No mapping for vintage {vintage}")
    
    return int(item_code)


def load_tr_cre_npl_vintage(
    vintage: str,
    data_root: Path,
    sdd_path: Path
) -> pd.DataFrame:
    """
    Load tr_cre.csv of a vintage, extract NPL data on Loans and Advances,
    and aggregate at bank-period level.
    
    Returns
    -------
    pd.DataFrame with columns: LEI_Code, NSA, Period, loans_total, loans_npl, npl_ratio
    """
    file_path = data_root / f"{vintage}_exercise" / "tr_cre.csv"
    
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    npl_item = get_npl_item_for_vintage(vintage, sdd_path)
    
    # Read only essential columns + filter Item and Status during load
    # We use chunksize for memory efficiency on large files (tr_cre can be 100+ MB)
    chunks = []
    for chunk in pd.read_csv(
        file_path,
        encoding='latin-1',
        usecols=['LEI_Code', 'NSA', 'Period', 'Item', 'Status', 'Amount'],
        chunksize=200_000
    ):
        # Filter only the NPL item and the two Status values we need
        chunk = chunk[(chunk['Item'] == npl_item) & (chunk['Status'].isin([0, 2]))]
        if len(chunk) > 0:
            chunks.append(chunk)
    
    df = pd.concat(chunks, ignore_index=True)
    if df['Amount'].dtype != 'float64' and df['Amount'].dtype != 'int64':
        df['Amount'] = df['Amount'].astype(str).str.replace(',', '', regex=False)
    df['Amount'] = pd.to_numeric(df['Amount'], errors='coerce')
    
    # Aggregate at (LEI, Period, Status) level summing across all other dimensions
    # We sum because the data is broken down by Exposure, Country, etc. dimensions
    df_agg = df.groupby(['LEI_Code', 'NSA', 'Period', 'Status'], as_index=False)['Amount'].sum()
    
    # Pivot: from long Status to wide
    df_wide = df_agg.pivot_table(
        index=['LEI_Code', 'NSA', 'Period'],
        columns='Status',
        values='Amount'
    ).reset_index()
    
    df_wide.columns.name = None
    df_wide = df_wide.rename(columns={0: 'loans_total', 2: 'loans_npl'})
    
    # NPL ratio
    df_wide['npl_ratio'] = df_wide['loans_npl'] / df_wide['loans_total']
    
    df_wide['vintage'] = vintage
    
    return df_wide


def load_all_tr_cre_npl(data_root: Path, sdd_path: Path) -> pd.DataFrame:
    """
    Load and concatenate NPL data from all available vintages.
    """
    dfs = []
    for vintage in VINTAGES:
        try:
            df_v = load_tr_cre_npl_vintage(vintage, data_root, sdd_path)
            print(f"[{vintage}] Loaded NPL: {len(df_v)} bank-period obs, "
                  f"{df_v['LEI_Code'].nunique()} banks, "
                  f"periods: {sorted(df_v['Period'].unique())}")
            dfs.append(df_v)
        except (FileNotFoundError, KeyError, ValueError) as e:
            print(f"[{vintage}] SKIPPED: {e}")
    
    return pd.concat(dfs, ignore_index=True)