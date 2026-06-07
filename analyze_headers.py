import openpyxl

def print_headers(filepath, sheet_name=None):
    print(f"--- Headers for {filepath} ---")
    wb = openpyxl.load_workbook(filepath, data_only=True)
    if sheet_name:
        sheet = wb[sheet_name]
    else:
        sheet = wb.active
        
    for i in range(1, sheet.max_column + 1):
        # We assume headers are on row 1 or row 2. Let's check row 1 and 2.
        val1 = sheet.cell(row=1, column=i).value
        val2 = sheet.cell(row=2, column=i).value
        col_letter = openpyxl.utils.get_column_letter(i)
        print(f"Col {col_letter} (Index {i}): Row1='{val1}', Row2='{val2}'")

print_headers('May 2026.xlsx')
print_headers('Book1.xlsx')
