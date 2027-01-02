import pandas as pd


def column_exists(df: pd.DataFrame, col: str) -> bool:
    """Check the column name exists in the DataFrame.

    Args:
        df: Pandas DataFrame.
        col: Column name.

    Returns:
        True if exists, False if not exists.

    Raises:
        ValueError: The requested column is missing.
    """
    if col and (col not in df.columns):
        raise ValueError(f"Column '{col}' not found in the DataFrame")
    else:
        return True


def fixup_columns(cols: list[str | int]) -> list[str]:
    """Replace index location column to name with `col` prefix.

    Args:
        cols: List of original columns

    Returns:
        List of column names
    """
    out_cols = []
    for col in cols:
        if isinstance(col, int):
            out_cols.append(f"col{col:d}")
        else:
            out_cols.append(col)
    return out_cols
