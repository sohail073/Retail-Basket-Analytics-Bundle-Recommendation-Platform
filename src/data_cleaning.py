# =============================================================================
# data_cleaning.py — Data Foundation
# Extracted from Section 1 of bundle_engine_v2.ipynb
#
# Input  : raw CSV path
# Output : df_clean (cleaned DataFrame with Transaction_ID, revenue, year_month)
# =============================================================================

import pandas as pd

from config import DATA_PATH


def load_and_clean(path: str = DATA_PATH) -> pd.DataFrame:
    """
    Load raw retail CSV and return a clean transaction-level DataFrame.

    Transformations applied (no logic changed from notebook):
    - Rename 'Description' → 'Product'
    - Strip & uppercase product names
    - Drop rows with missing Product
    - Remove cancelled / negative quantity rows
    - Parse InvoiceDate to datetime
    - Create Transaction_ID (InvoiceNo if present, else CustomerID_InvoiceDate)
    - Create revenue = Quantity * UnitPrice
    - Create year_month period column

    Parameters
    ----------
    path : str
        Path to the raw CSV file. Defaults to DATA_PATH from config.

    Returns
    -------
    pd.DataFrame
        Cleaned DataFrame — stored as df_clean in the notebook.
    """
    # Load data
    df = pd.read_csv(path)

    # Standardize column names
    df = df.rename(columns={"Description": "Product"})

    # Clean product names
    df["Product"] = df["Product"].str.strip().str.upper()

    # Remove missing products
    df = df[df["Product"].notna()]

    # Remove cancelled / negative quantity transactions
    df = df[df["Quantity"] > 0]

    # Convert date
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

    # Create Transaction_ID
    # If InvoiceNo exists, use it; otherwise build from CustomerID + InvoiceDate
    if "InvoiceNo" in df.columns:
        df["Transaction_ID"] = df["InvoiceNo"]
    else:
        df["Transaction_ID"] = (
            df["CustomerID"].astype(str) + "_" +
            df["InvoiceDate"].astype(str)
        )

    # Create revenue column
    df["revenue"] = df["Quantity"] * df["UnitPrice"]

    # Create year_month
    df["year_month"] = df["InvoiceDate"].dt.to_period("M")
    
    df = df[~df["Product"].isin(["DOTCOM POSTAGE", "PARTY BUNTING"])]

    df_clean = df.copy()

    return df_clean
