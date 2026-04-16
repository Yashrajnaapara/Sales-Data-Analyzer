import io
import pandas as pd
from fpdf import FPDF
from datetime import datetime

def sanitize_dataframe(df):
    """
    Prevent CSV/Formula Injection by prepending a single quote to strings starting with =, +, -, @
    """
    sanitized_df = df.copy()
    # Apply only to object/string columns
    object_cols = sanitized_df.select_dtypes(include=['object', 'string']).columns
    for col in object_cols:
        sanitized_df[col] = sanitized_df[col].apply(
            lambda x: f"'{x}" if isinstance(x, str) and str(x).lstrip().startswith(('=', '+', '-', '@')) else x
        )
    return sanitized_df

def generate_report(df):
    """
    Generate an Excel report in memory and return it as bytes for download.
    Does NOT write to disk (avoids permission errors on cloud/read-only systems).

    Returns:
        bytes: Excel file content
    """
    safe_df = sanitize_dataframe(df)
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        safe_df.to_excel(writer, sheet_name='Raw Data', index=False)

        # Add a summary sheet if numeric columns exist
        numeric_cols = df.select_dtypes(include='number').columns
        if len(numeric_cols) > 0:
            summary = safe_df[numeric_cols].describe()
            summary.to_excel(writer, sheet_name='Summary Statistics')

    output.seek(0)
    return output.getvalue()


def generate_pdf_report(df):
    """
    Generates a basic PDF report summarizing the dataset.
    Returns bytes representing the PDF.
    """
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("helvetica", "B", 16)
    
    # Title
    pdf.cell(0, 10, "Mini BI Engine - Summary Report", ln=True, align='C')
    pdf.ln(10)
    
    # Metadata
    pdf.set_font("helvetica", "", 12)
    pdf.cell(0, 10, f"Date Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ln=True)
    pdf.cell(0, 10, f"Total Records: {len(df):,}", ln=True)
    pdf.cell(0, 10, f"Total Columns: {len(df.columns)}", ln=True)
    pdf.ln(5)
    
    # Numeric Summary
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 10, "Numeric Data Summary", ln=True)
    pdf.set_font("helvetica", "", 10)
    
    numeric_cols = df.select_dtypes(include='number').columns
    if len(numeric_cols) > 0:
        desc = df[numeric_cols].describe()
        all_cols = list(desc.columns)
        chunk_size = 4
        
        for i in range(0, len(all_cols), chunk_size):
            chunk_cols = all_cols[i:i + chunk_size]
            headers = ["Metric"] + chunk_cols
            
            pdf.set_font("helvetica", "B", 10)
            col_width = pdf.epw / len(headers)
            for h in headers:
                pdf.cell(col_width, 10, str(h)[:15], border=1, align='C')
            pdf.ln()
            
            pdf.set_font("helvetica", "", 10)
            for idx in desc.index:
                pdf.cell(col_width, 10, str(idx), border=1)
                for col in chunk_cols:
                    val = desc.loc[idx, col]
                    pdf.cell(col_width, 10, f"{val:.2f}", border=1, align='R')
                pdf.ln()
            
            pdf.ln(5)

    # Returns a bytearray in fpdf2
    return bytes(pdf.output())
