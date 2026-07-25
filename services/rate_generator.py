from sqlalchemy.orm import Session
from models import Record, DPRRecord
from models_new import SellingRateMaster, ProductionRateMaster, CompanySheetRecord, ManualReviewTask
from collections import defaultdict

def generate_selling_rate_master(db: Session):
    """
    Generates Selling Rate Master exclusively from Production Records.
    Groups by Part Code, OD1, OD2, Operation Type, Fitting Type.
    """
    selling_records = db.query(Record).order_by(Record.date.asc()).all()
    
    # Grouping key: (part_code, od_01, od_02, operation_type, fitting_type)
    groups = defaultdict(lambda: {
        "selling_rate": 0.0,
        "effective_date": None,
        "source_record_id": None
    })
    
    for r in selling_records:
        part_code = (r.part_code or "").strip().upper()
        if not part_code:
            continue
            
        od_01 = float(r.od_01) if r.od_01 else 0.0
        od_02 = float(r.od_02) if r.od_02 else 0.0
        operation_type = (r.operation_type or "").strip().upper()
        fitting_type = (r.fitting_type or "").strip().upper()
        
        key = (part_code, od_01, od_02, operation_type, fitting_type)
        
        if r.rate is not None and r.rate > 0:
            groups[key]["selling_rate"] = r.rate
            groups[key]["source_record_id"] = r.id
            
        if groups[key]["effective_date"] is None or (r.date and r.date > groups[key]["effective_date"]):
            groups[key]["effective_date"] = r.date

    # Clear existing SellingRateMaster
    db.query(ManualReviewTask).update({"candidate_selling_rate_id": None})
    db.query(SellingRateMaster).delete()
    
    new_rates = []
    for key, data in groups.items():
        part_code, od_01, od_02, operation_type, fitting_type = key
        
        if data["selling_rate"] <= 0:
            continue
            
        rate = SellingRateMaster(
            part_code=part_code,
            fitting_type=fitting_type if fitting_type else None,
            od_01=od_01 if od_01 > 0 else None,
            od_02=od_02 if od_02 > 0 else None,
            operation_type=operation_type if operation_type else None,
            selling_rate=data["selling_rate"],
            effective_date=data["effective_date"],
            source_record_id=data["source_record_id"],
            status="Active"
        )
        new_rates.append(rate)
        
    if new_rates:
        db.bulk_save_objects(new_rates)
        
    db.commit()

def generate_production_rate_master(db: Session):
    """
    Generates Production Rate Master exclusively from DPR Records.
    Groups by Part Code, OD1, OD2, Operation Type, Fitting Type.
    """
    dpr_records = db.query(DPRRecord).order_by(DPRRecord.date.asc()).all()
    
    groups = defaultdict(lambda: {
        "production_rate": 0.0,
        "ppe_cost": 0.0,
        "effective_date": None,
        "source_record_id": None
    })
    
    for d in dpr_records:
        part_code = (d.part_code or "").strip().upper()
        if not part_code:
            continue
            
        od_01 = float(d.od_01) if d.od_01 else 0.0
        od_02 = float(d.od_02) if d.od_02 else 0.0
        operation_type = (d.operation_type or "").strip().upper()
        fitting_type = (d.fitting_type or "").strip().upper()
        
        key = (part_code, od_01, od_02, operation_type, fitting_type)
        
        if d.new_pc_rate is not None and d.new_pc_rate > 0:
            groups[key]["production_rate"] = d.new_pc_rate
            groups[key]["ppe_cost"] = d.safety_ppe_cost_pc if d.safety_ppe_cost_pc else 0.0
            groups[key]["source_record_id"] = d.id
            
        if groups[key]["effective_date"] is None or (d.date and d.date > groups[key]["effective_date"]):
            groups[key]["effective_date"] = d.date

    # Clear existing ProductionRateMaster
    db.query(ManualReviewTask).update({"candidate_production_rate_id": None})
    db.query(ProductionRateMaster).delete()
    
    new_rates = []
    for key, data in groups.items():
        part_code, od_01, od_02, operation_type, fitting_type = key
        
        if data["production_rate"] <= 0:
            continue
            
        rate = ProductionRateMaster(
            part_code=part_code,
            fitting_type=fitting_type if fitting_type else None,
            od_01=od_01 if od_01 > 0 else None,
            od_02=od_02 if od_02 > 0 else None,
            operation_type=operation_type if operation_type else None,
            production_rate=data["production_rate"],
            ppe_cost=data["ppe_cost"],
            effective_date=data["effective_date"],
            source_record_id=data["source_record_id"],
            status="Active"
        )
        new_rates.append(rate)
        
    if new_rates:
        db.bulk_save_objects(new_rates)
        
    db.commit()

def generate_rate_intelligence(db: Session):
    """Entry point to regenerate both."""
    generate_selling_rate_master(db)
    generate_production_rate_master(db)
