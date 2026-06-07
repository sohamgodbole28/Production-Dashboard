import pandas as pd
import json

def analyze_excel(file_path):
    print(f"--- Analyzing {file_path} ---")
    try:
        # Load the excel file, check all sheet names
        xl = pd.ExcelFile(file_path)
        print("Sheet names:", xl.sheet_names)
        
        for sheet in xl.sheet_names:
            print(f"\nSheet: {sheet}")
            df = pd.read_excel(file_path, sheet_name=sheet, nrows=5)
            print("Columns:")
            for col in df.columns:
                print(f"  - {col}")
            print("\nFirst 3 rows:")
            print(df.head(3).to_string())
            print("="*40)
    except Exception as e:
        print(f"Error reading {file_path}: {e}")

analyze_excel('May 2026.xlsx')
analyze_excel('Book1.xlsx')
