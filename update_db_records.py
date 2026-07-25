import os
from database import SessionLocal
from models import Record, DPRRecord
from services.normalization import normalize_operation_type

def update_records():
    db = SessionLocal()
    try:
        records = db.query(Record).all()
        for r in records:
            r.operation_type = normalize_operation_type(r.machine_method)
            
        dpr_records = db.query(DPRRecord).all()
        for d in dpr_records:
            op_str = d.process_name if d.process_name else (d.resource_code if d.resource_code else d.operator_name)
            d.operation_type = normalize_operation_type(op_str)
            
        db.commit()
        print(f"Updated {len(records)} Records and {len(dpr_records)} DPRRecords with operation_type.")
    except Exception as e:
        print("Error:", e)
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    update_records()
