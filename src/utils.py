import re

import pandas as pd


def extract_python_code(text):
    """
    Extracts Python code blocks from text that are encapsulated in triple backticks
    with ```python``` identifier or other Python code markers.

    Parameters
    ----------
    text : str
        The input text containing Python code blocks

    Returns
    -------
    str or None
        Extracted Python code if found, otherwise None
    """
    python_code_match = re.search(r"```python(.*?)```", text, re.DOTALL)
    if python_code_match:
        return python_code_match.group(1).strip()
    python_code_match = re.search(r"python(.*?)'", text, re.DOTALL)
    if python_code_match:
        return python_code_match.group(1).strip()
    return None


def normalize_column(col):
    """
    Normalizes column names by converting to lowercase, replacing non-alphanumeric
    characters with underscores, and removing leading/trailing underscores.

    Parameters
    ----------
    col : str or Any
        Column name to normalize (will be converted to string if not already)

    Returns
    -------
    str
        Normalized column name
    """
    if not isinstance(col, str):
        col = str(col) if col is not None else ""
    col = col.strip()  # .lower()
    col = re.sub(r"[^\w]+", "_", col, flags=re.UNICODE)
    col = re.sub(r"_{2,}", "_", col)
    return col.strip("_")


def format_previous_context(previous_attempts: list[dict[str, str]]) -> str:
    """
    Format previous failed attempts into a context string for debugging and learning.

    Parameters
    ----------
    previous_attempts : list[dict[str, str]]
        List of dictionaries containing previous code attempts and their errors

    Returns
    -------
    str
        Formatted string containing previous failures and their errors
    """
    if not previous_attempts:
        return ""

    context = "\n=== PREVIOUS FAILED ATTEMPTS (start) ===\n"
    context += (
        "Learn from these previous failures to avoid repeating the same mistakes:\n\n"
    )

    for i, attempt in enumerate(previous_attempts, 1):
        context += f"Failed Attempt #{i}:\n"
        context += f"Code:\n```python\n{attempt['function']}\n```"
        context += f"\n\nError: {attempt['error']}\n\n"

    context += "=== END PREVIOUS ATTEMPTS ===\n\n"
    return context


def describe_dataframe(df, df_name, sample_rows=5):
    """
    Generate a structured summary of a DataFrame with detailed statistical analysis.

    Args:
        df (pd.DataFrame): Input DataFrame.
        df_name (str): Name of input DataFrame.
        sample_rows (int): Number of head values to include.

    Returns:
        str: Combined summary in markdown format.
    """
    summary = []

    for col in df.columns:
        col_data = df[col]
        data_type = str(col_data.dtype)
        missing = col_data.isnull().sum()
        missing_pct = round((missing / len(df)) * 100, 2)
        duplicated = col_data[col_data.duplicated()].nunique()
        unique = col_data.nunique(dropna=False)

        col_summary = {
            "column": col,
            "data_type": data_type,
            "missing_values": int(missing),
            "missing_%": float(missing_pct),
            "duplicated_values": int(duplicated),
            "unique_values": int(unique),
        }

        # only show value counts for columns with less than 6 unique values
        if unique < 6:
            value_counts = col_data.value_counts(dropna=False).head(sample_rows)
            top_values = {}
            for k, v in value_counts.items():
                key = "" if pd.isna(k) else convert_numpy_types(k)
                value = convert_numpy_types(v)
                top_values[key] = value

            col_summary["value_counts_if_few_uniques"] = str(top_values)
        else:
            col_summary["value_counts_if_few_uniques"] = ""

        summary.append(col_summary)

    summary_df = pd.DataFrame(summary)
    summary_df = summary_df.fillna("")

    sample_df = df.head(sample_rows)
    sample_df_for_display = sample_df.copy()

    for col in sample_df_for_display.columns:
        if pd.api.types.is_categorical_dtype(sample_df_for_display[col]):
            sample_df_for_display[col] = sample_df_for_display[col].astype(str)
        elif pd.api.types.is_bool_dtype(sample_df_for_display[col]):
            sample_df_for_display[col] = sample_df_for_display[col].astype(str)

    sample_df_for_display = sample_df_for_display.fillna("NA")

    return (
        f"Data Statistical Summary for `{df_name}`\n\n"
        + summary_df.to_markdown(index=False)
        + "\n\n\n"
        + f"`{df_name}.head({sample_rows})`\n\n"
        + sample_df_for_display.to_markdown(index=False)
        + "\n"
    )


def convert_numpy_types(obj):
    """
    Convert numpy data types to Python native types for JSON serialization.
    Also handles pandas Timestamp objects by converting them to strings.

    Parameters
    ----------
    obj : any
        Object that might be a numpy data type or pandas Timestamp

    Returns
    -------
    any
        Python native type equivalent
    """
    if obj is pd.NaT or obj is None or pd.isna(obj):
        return None
    if isinstance(obj, pd.Timestamp):
        return str(obj)
    if hasattr(obj, "dtype"):
        if pd.api.types.is_integer_dtype(obj):
            return int(obj)
        elif pd.api.types.is_float_dtype(obj):
            return float(obj)
        elif pd.api.types.is_bool_dtype(obj):
            return bool(obj)
    if hasattr(obj, "item"):
        return obj.item()
    return str(obj) if not isinstance(obj, (str, int, float, bool)) else obj


def safe_result_conversion(result):
    """
    Safely converts pandas DataFrame results to string representation for display
    to prevent PyArrow serialization issues in Streamlit.

    Parameters
    ----------
    result : any
        Result that might be a pandas DataFrame

    Returns
    -------
    any
        The original result if not a DataFrame, or a string representation if DataFrame
    """
    if isinstance(result, pd.DataFrame):
        return result.to_string()

    return result
