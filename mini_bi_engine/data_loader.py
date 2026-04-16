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
            print(f"Successfully read CSV with encoding: {encoding}")
            return df
        
        except (UnicodeDecodeError, UnicodeError) as e:
            last_error = e
            continue
        except Exception as e:
            last_error = e
            continue
    
    # If all encodings fail, raise an informative error
    raise ValueError(
        f"Could not read CSV file with any of the tried encodings: {encodings}. "
        f"Last error: {last_error}. Please ensure the file is a valid CSV."
    )

def load_data(file_path):
    df = read_csv_with_encoding(file_path)

    #attempt automatic date dection
    date_found = False

    for col in df.columns:
        if "date" in col.lower() or "time" in col.lower() or "timestamp" in col.lower():
            try:
                parsed = pd.to_datetime(df[col], errors="coerce", infer_datetime_format=True, utc=False)
                if parsed.notnull().sum() > 0:
                    df[col] = parsed
                    print(f"Detected Date Column: {col}")

                    # Create standard time period columns only if not already present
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