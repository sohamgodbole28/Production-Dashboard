import sys
import os
import json

# Add the project root to sys.path if not there
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal
from import_excel import import_records_from_excel, import_dpr_records_from_excel

def bulk_import():
    db = SessionLocal()
    try:
        # Import May 2026.xlsx as standard
        print("Importing May 2026.xlsx...")
        may_stats = import_records_from_excel(db, "May 2026.xlsx")
        print("May 2026 results:", json.dumps(may_stats, indent=2))
        
        # Import Book1.xlsx as DPR
        print("\nImporting Book1.xlsx...")
        dpr_stats = import_dpr_records_from_excel(db, "Book1.xlsx")
        print("Book1 results:", json.dumps(dpr_stats, indent=2))
        
        print("\nAll imports completed!")
    except Exception as e:
        print(f"Error during import: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    bulk_import()
