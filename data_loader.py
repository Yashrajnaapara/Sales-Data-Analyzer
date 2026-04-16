import pandas as pd


def read_csv_with_encoding(file_path_or_buffer, encodings=None):
    """
    Try to read CSV file with multiple encodings to handle various file formats.

    Args:
        file_path_or_buffer: File path or buffer object from Streamlit file uploader
        encodings: List of encodings to try. Defaults to common encodings.

    Returns:
        DataFrame if successful, raises exception if all encodings fail
    """
    if encodings is None:
        encodings = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252', 'windows-1252', 'utf-16', 'ascii']

    last_error = None

    for encoding in encodings:
        try:
            # Reset file buffer position if it's a BytesIO object
            if hasattr(file_path_or_buffer, 'seek'):
                file_path_or_buffer.seek(0)

            df = pd.read_csv(file_path_or_buffer, encoding=encoding)
            return df

        except (UnicodeDecodeError, UnicodeError) as e:
            last_error = e
            continue
        except Exception as e:
            last_error = e
            continue

    raise ValueError(
        f"Could not read CSV file with any of the tried encodings: {encodings}. "
        f"Last error: {last_error}. Please ensure the file is a valid CSV."
    )


def load_data(file_path):
    df = read_csv_with_encoding(file_path)

    date_found = False

    # Extended keyword list for date column detection (removed ambiguous keywords like 'sale', 'week', 'order')
    date_keywords = ["date", "time", "timestamp", "dt", "period"]

    # Only attempt to parse object (string) columns as dates.
    # Parsing purely numeric columns like Weekly_Sales (float) or Year (int) 
    # blindly into dates converts them to 1970 Unix epochs, causing severe false positives.
    object_cols = df.select_dtypes(include=['object', 'string']).columns

    for col in object_cols:
        col_lower = col.lower()
        if any(kw in col_lower for kw in date_keywords):
            try:
                try:
                    parsed = pd.to_datetime(df[col], errors="coerce", format="mixed")
                except ValueError:
                    parsed = pd.to_datetime(df[col], errors="coerce", format=None)

                valid_count = parsed.notnull().sum()
                # Only accept if >50% of values parsed successfully (avoid false positives on numeric IDs)
                if valid_count > len(df) * 0.5:
                    df[col] = parsed
                    print(f"Detected Date Column: {col}")

                    if "Year" not in df.columns:
                        df["Year"] = df[col].dt.year
                    if "Month" not in df.columns:
                        df["Month"] = df[col].dt.month
                    if "Day" not in df.columns:
                        df["Day"] = df[col].dt.day
                    if "DayOfWeek" not in df.columns:
                        df["DayOfWeek"] = df[col].dt.day_name()

                    date_found = True
                    break
            except Exception:
                continue

    # Fallback: try every object column that wasn't already tried
    if not date_found:
        for col in object_cols:
            # Skip columns already matched by keyword
            col_lower = col.lower()
            if any(kw in col_lower for kw in date_keywords):
                continue
            try:
                try:
                    parsed = pd.to_datetime(df[col], errors="coerce", format="mixed")
                except ValueError:
                    parsed = pd.to_datetime(df[col], errors="coerce", format=None)

                valid_count = parsed.notnull().sum()
                if valid_count > len(df) * 0.8:   # stricter threshold for non-obvious columns
                    df[col] = parsed
                    print(f"Auto-detected Date Column: {col}")

                    if "Year" not in df.columns:
                        df["Year"] = df[col].dt.year
                    if "Month" not in df.columns:
                        df["Month"] = df[col].dt.month
                    if "Day" not in df.columns:
                        df["Day"] = df[col].dt.day

                    date_found = True
                    break
            except Exception:
                continue

    if not date_found:
        print("No date column detected.")

    return df