import pandas as pd
import re

excel_path = r"F:\Production Dashboard\Sept 2025.xlsx"
df = pd.read_excel(excel_path, header=1)

print("Unique TYPES OF FITTING (first 20):")
print(df['TYPES OF FITTING'].dropna().unique()[:20])

print("\nUnique PPS NO (first 20):")
print(df['PPS NO'].dropna().unique()[:20])

print("\nUnique PART CODE (first 20):")
print(df['PART CODE'].dropna().unique()[:20])
