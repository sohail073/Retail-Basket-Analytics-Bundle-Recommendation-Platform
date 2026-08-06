import pandas as pd
import streamlit as st
from pathlib import Path
from typing import Tuple, Optional
import io

class DataValidationError(Exception):
    """Custom exception for data validation errors."""
    pass


MIN_BASKET_SIZE = 2

def load_file_to_dataframe(uploaded_file) -> pd.DataFrame:
    """
    Load uploaded file (CSV or XLSX) into a pandas DataFrame.

    Parameters
    ----------
    uploaded_file : streamlit.UploadedFile
        The uploaded file from Streamlit

    Returns
    -------
    pd.DataFrame
        Loaded dataframe
    """
    file_extension = Path(uploaded_file.name).suffix.lower()

    try:
        if file_extension == '.csv':
            # Try different encodings
            for encoding in ['utf-8', 'latin1', 'cp1252']:
                try:
                    content = uploaded_file.getvalue().decode(encoding)
                    df = pd.read_csv(io.StringIO(content))
                    break
                except UnicodeDecodeError:
                    continue
            else:
                raise DataValidationError("Unable to decode CSV file. Please ensure it's properly encoded.")

        elif file_extension in ['.xlsx', '.xls']:
            df = pd.read_excel(uploaded_file)
        else:
            raise DataValidationError("Unsupported file format. Please upload CSV or Excel files.")

        return df

    except Exception as e:
        raise DataValidationError(f"Error loading file: {str(e)}")

def validate_columns(df: pd.DataFrame) -> Tuple[bool, list]:
    """
    Validate that required columns are present in the dataframe.

    Parameters
    ----------
    df : pd.DataFrame
        Input dataframe

    Returns
    -------
    Tuple[bool, list]
        (is_valid, missing_columns)
    """
    required_columns = ['Description', 'Quantity', 'UnitPrice', 'InvoiceDate']
    optional_columns = ['InvoiceNo', 'CustomerID']

    df_columns = [col.strip() for col in df.columns] # Go through each column name one by one and remove extra spaces
    df.columns = df_columns  # Update column names

    missing_required = [col for col in required_columns if col not in df_columns]

    return len(missing_required) == 0, missing_required

def validate_data_types(df: pd.DataFrame) -> Tuple[bool, dict]:
    """
    Validate and attempt to fix data types for required columns.

    Parameters
    ----------
    df : pd.DataFrame
        Input dataframe

    Returns
    -------
    Tuple[bool, dict]
        (is_valid, issues_dict)
    """
    issues = {}

    # Validate Quantity
    try:
        df['Quantity'] = pd.to_numeric(df['Quantity'], errors='coerce')
        if df['Quantity'].isna().any():
            issues['Quantity'] = "Some values could not be converted to numbers"
        df['Quantity'] = df['Quantity'].astype(int, errors='ignore')
    except Exception as e:
        issues['Quantity'] = f"Error converting Quantity: {str(e)}"

    # Validate UnitPrice
    try:
        df['UnitPrice'] = pd.to_numeric(df['UnitPrice'], errors='coerce')
        if df['UnitPrice'].isna().any():
            issues['UnitPrice'] = "Some values could not be converted to numbers"
    except Exception as e:
        issues['UnitPrice'] = f"Error converting UnitPrice: {str(e)}"

    # Validate InvoiceDate
    try:
        df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'], errors='coerce')
        if df['InvoiceDate'].isna().any():
            issues['InvoiceDate'] = "Some dates could not be parsed"
    except Exception as e:
        issues['InvoiceDate'] = f"Error converting InvoiceDate: {str(e)}"

    # Optional columns
    if 'InvoiceNo' in df.columns:
        df['InvoiceNo'] = df['InvoiceNo'].astype(str)
    if 'CustomerID' in df.columns:
        try:
            df['CustomerID'] = pd.to_numeric(df['CustomerID'], errors='coerce')
        except:
            df['CustomerID'] = df['CustomerID'].astype(str)

    return len(issues) == 0, issues

def validate_data_quality(df: pd.DataFrame) -> Tuple[bool, dict]:
    """
    Perform basic data quality checks.

    Parameters
    ----------
    df : pd.DataFrame
        Input dataframe

    Returns
    -------
    Tuple[bool, dict]
        (is_valid, warnings_dict)
    """
    warnings = {}

    # Check for missing values in required columns
    required_columns = ['Description', 'Quantity', 'UnitPrice', 'InvoiceDate']
    for col in required_columns:
        missing_count = df[col].isna().sum()
        if missing_count > 0:
            warnings[col] = f"{missing_count} missing values"

    # Check for negative quantities
    if (df['Quantity'] < 0).any():
        warnings['Quantity'] = "Negative quantities found (will be filtered out)"

    # Check for zero or negative prices
    if (df['UnitPrice'] <= 0).any():
        warnings['UnitPrice'] = "Zero or negative prices found"

    # Check data size
    if len(df) < 100:
        warnings['data_size'] = "Dataset is very small (< 100 transactions)"

    return len(warnings) == 0, warnings


def filter_min_basket_size(df: pd.DataFrame, min_basket_size: int = MIN_BASKET_SIZE) -> Tuple[pd.DataFrame, int]:
    """
    Filter out transactions that have fewer than min_basket_size distinct products.

    Returns
    -------
    Tuple[pd.DataFrame, int]
        (filtered_df, removed_row_count)
    """
    if min_basket_size <= 1:
        return df, 0

    txn_source_col = None
    if "InvoiceNo" in df.columns:
        txn_source_col = "InvoiceNo"
    elif "CustomerID" in df.columns:
        txn_source_col = "CustomerID"

    if txn_source_col is None:
        return df, 0

    temp_df = df.copy()
    if txn_source_col == "InvoiceNo":
        temp_df["_txn_id"] = temp_df["InvoiceNo"].astype(str)
    else:
        temp_df["_txn_id"] = (
            temp_df["CustomerID"].astype(str) + "_" +
            temp_df["InvoiceDate"].astype(str)
        )

    txn_product_counts = temp_df.groupby("_txn_id")["Description"].nunique()
    valid_txns = txn_product_counts[txn_product_counts >= min_basket_size].index

    before_rows = len(temp_df)
    temp_df = temp_df[temp_df["_txn_id"].isin(valid_txns)].drop(columns=["_txn_id"])
    removed_rows = before_rows - len(temp_df)

    return temp_df, removed_rows

def validate_and_load_data(uploaded_file) -> Tuple[pd.DataFrame, dict]:
    """
    Complete validation and loading pipeline for uploaded data.

    Parameters
    ----------
    uploaded_file : streamlit.UploadedFile
        The uploaded file

    Returns
    -------
    Tuple[pd.DataFrame, dict]
        (validated_df, validation_info)
    """
    validation_info = {
        'errors': [],
        'warnings': [],
        'success': False
    }

    try:
        # Load file
        df = load_file_to_dataframe(uploaded_file)

        # Validate columns
        columns_valid, missing_cols = validate_columns(df)
        if not columns_valid:
            validation_info['errors'].append(f"Missing required columns: {', '.join(missing_cols)}")
            raise DataValidationError(f"Missing required columns: {', '.join(missing_cols)}")

        # Validate data types
        types_valid, type_issues = validate_data_types(df)
        if not types_valid:
            for col, issue in type_issues.items():
                validation_info['errors'].append(f"{col}: {issue}")

        # Data quality checks
        quality_valid, quality_warnings = validate_data_quality(df)
        if quality_warnings:
            validation_info['warnings'].extend([f"{k}: {v}" for k, v in quality_warnings.items()])

        # Filter low-size baskets at upload time.
        df, removed_rows = filter_min_basket_size(df, MIN_BASKET_SIZE)
        if removed_rows > 0:
            validation_info['warnings'].append(
                f"Filtered {removed_rows} rows from transactions with fewer than {MIN_BASKET_SIZE} products"
            )

        validation_info['success'] = True
        return df, validation_info

    except DataValidationError as e:
        validation_info['errors'].append(str(e))
        raise
    except Exception as e:
        validation_info['errors'].append(f"Unexpected error: {str(e)}")
        raise DataValidationError(f"Unexpected error: {str(e)}")

def get_required_columns_info() -> str:
    """
    Get formatted information about required columns for user display.

    Returns
    -------
    str
        Formatted markdown string with column requirements
    """
    return """
    **Required Columns:**
    - `Description` - Product name/description (text)
    - `Quantity` - Number of items purchased (numbers only, positive)
    - `UnitPrice` - Price per unit item (numbers only, positive)
    - `InvoiceDate` - Date/time of transaction (must be parseable as date)

    **Optional Columns:**
    - `InvoiceNo` - Invoice or transaction number (text/numbers)
    - `CustomerID` - Customer identifier (text/numbers)

    **File Formats Supported:**
    - CSV (preferred for best performance)
    - Excel (.xlsx, .xls) - will be converted to CSV internally

    **Important Notes:**
    - All required columns must be present
    - Data types will be automatically corrected where possible
    - Invalid data (negative quantities, missing dates) will be filtered out
    - Dataset should have at least 100 transactions for meaningful analysis
    """

def load_demo_data() -> pd.DataFrame:
    """
    Load demo data from the default path.

    Returns
    -------
    pd.DataFrame
        Demo transaction data
    """
    # Use correct demo data folder path
    demo_path = Path(__file__).parent.parent / "app" / "demo_data" / "online_retail.csv"
    
    if not demo_path.exists():
        # Fallback to local src if demo_data folder doesn't exist (legacy)
        alt_path = Path(__file__).parent.parent / "src" / "online_retail.csv"
        if alt_path.exists():
            demo_path = alt_path
        else:
            raise DataValidationError("Demo data file not found. Please upload your own data.")

    try:
        df = pd.read_csv(demo_path)
        # Basic validation
        required_cols = ['Description', 'Quantity', 'UnitPrice', 'InvoiceDate']
        if not all(col in df.columns for col in required_cols):
            raise DataValidationError("Demo data is missing required columns.")
        return df
    except Exception as e:
        raise DataValidationError(f"Error loading demo data: {str(e)}")
