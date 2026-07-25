import re

def normalize_part_code(val: str) -> str:
    """Trim spaces, convert to uppercase, remove duplicate spaces."""
    if not val:
        return ""
    val = str(val).upper()
    return " ".join(val.split())

def normalize_fitting_type(val: str) -> str:
    """Trim spaces, convert to uppercase, normalize spelling."""
    if not val:
        return ""
    val = str(val).upper()
    return " ".join(val.split())

def normalize_operation_type(val: str) -> str:
    """
    Trim spaces, convert to uppercase, replace multiple spaces with single space,
    replace hyphens and underscores with spaces.
    """
    if not val:
        return ""
    val = str(val).upper()
    val = val.replace("-", " ").replace("_", " ")
    return " ".join(val.split())

def generate_business_key(part_code: str, fitting_type: str, od_01: float, od_02: float, operation_type: str) -> str:
    """
    Generates a Business Key for rate matching and profit intelligence.
    Format: Part Code|Fitting Type|OD1|OD2|Operation Type
    """
    part = normalize_part_code(part_code)
    fitting = normalize_fitting_type(fitting_type)
    
    # Format ODs, avoid trailing zeros if integer
    od1_str = ""
    if od_01 is not None and od_01 > 0:
        od1_str = str(int(od_01)) if od_01.is_integer() else str(od_01)
        
    od2_str = ""
    if od_02 is not None and od_02 > 0:
        od2_str = str(int(od_02)) if od_02.is_integer() else str(od_02)
        
    op = normalize_operation_type(operation_type)
    
    return f"{part}|{fitting}|{od1_str}|{od2_str}|{op}"
