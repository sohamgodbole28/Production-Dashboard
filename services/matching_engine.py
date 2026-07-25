from sqlalchemy.orm import Session
from models_new import SellingRateMaster, ProductionRateMaster

def _find_match(query_base, od_01, od_02, operation_type, fitting_type, RateModel):
    """Internal helper to apply Priority 1-5 logic on a given RateModel query base."""
    # Priority 1: Part Code + OD1 + OD2 + Operation Type
    if od_01 is not None and od_02 is not None and operation_type:
        p1_query = query_base.filter(
            RateModel.od_01 == od_01, 
            RateModel.od_02 == od_02, 
            RateModel.operation_type == operation_type
        )
        match = p1_query.order_by(RateModel.effective_date.desc()).first()
        if match:
            return match, "High"

    # Priority 2: Part Code + OD1 + OD2
    if od_01 is not None and od_02 is not None:
        p2_query = query_base.filter(
            RateModel.od_01 == od_01, 
            RateModel.od_02 == od_02
        )
        match = p2_query.order_by(RateModel.effective_date.desc()).first()
        if match:
            return match, "Medium"

    # Priority 3: Part Code + Fitting Type
    if fitting_type:
        p3_query = query_base.filter(RateModel.fitting_type == fitting_type)
        match = p3_query.order_by(RateModel.effective_date.desc()).first()
        if match:
            return match, "Medium"

    # Priority 4: Part Code only
    match = query_base.order_by(RateModel.effective_date.desc()).first()
    if match:
        return match, "Low"
        
    return None, "None"

def find_best_selling_rate_match(db: Session, record_data: dict) -> tuple[SellingRateMaster | None, str]:
    part_code = record_data.get("part_code")
    if not part_code:
        return None, "None"
        
    part_code = part_code.strip().upper()
    query = db.query(SellingRateMaster).filter(
        SellingRateMaster.status == "Active", 
        SellingRateMaster.part_code == part_code
    )
    
    return _find_match(
        query, 
        record_data.get("od_01"), 
        record_data.get("od_02"), 
        record_data.get("operation_type"), 
        record_data.get("fitting_type"), 
        SellingRateMaster
    )

def find_best_production_rate_match(db: Session, record_data: dict) -> tuple[ProductionRateMaster | None, str]:
    part_code = record_data.get("part_code")
    if not part_code:
        return None, "None"
        
    part_code = part_code.strip().upper()
    query = db.query(ProductionRateMaster).filter(
        ProductionRateMaster.status == "Active", 
        ProductionRateMaster.part_code == part_code
    )
    
    return _find_match(
        query, 
        record_data.get("od_01"), 
        record_data.get("od_02"), 
        record_data.get("operation_type"), 
        record_data.get("fitting_type"), 
        ProductionRateMaster
    )
