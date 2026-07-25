import os
import re
import datetime as dt
import openpyxl
from sqlalchemy.orm import Session
from database import SessionLocal, Base, engine
from models import Record, User

def excel_serial_to_date(serial_val):
    if serial_val is None:
        return None
    try:
        val = float(serial_val)
        base_date = dt.date(1899, 12, 30)
        return base_date + dt.timedelta(days=int(val))
    except (ValueError, TypeError):
        return None

def parse_date(date_val):
    if date_val is None:
        return None
    if isinstance(date_val, dt.datetime):
        return date_val.date()
    if isinstance(date_val, dt.date):
        return date_val
    parsed = excel_serial_to_date(date_val)
    if parsed:
        return parsed
    try:
        val_str = str(date_val).strip().split()[0]
        return dt.datetime.strptime(val_str, "%Y-%m-%d").date()
    except ValueError:
        try:
            val_str = str(date_val).strip().split()[0]
            return dt.datetime.strptime(val_str, "%d-%m-%Y").date()
        except ValueError:
            return None

from services.normalization import normalize_fitting_type, normalize_part_code, normalize_operation_type

def clean_fitting_type(val):
    return normalize_fitting_type(val)

def clean_part_code(val):
    return normalize_part_code(val)

def clean_pps_number(val):
    if val is None:
        return ""
    s = str(val).strip()
    if s.endswith('.0'):
        s = s[:-2]
    # Remove leading 'pps' (case insensitive) and optional separator
    match = re.match(r'^pps[^a-zA-Z0-9]*(.*)$', s, re.IGNORECASE)
    if match:
        s = match.group(1).strip()
    return s

from typing import Any

def to_float(val: Any, default: Any = 0.0) -> Any:
    if val is None or str(val).strip() == "" or str(val).lower() == "nan":
        return default
    try:
        return max(0.0, float(str(val).strip()))
    except (ValueError, TypeError):
        return default

def to_int(val: Any, default: Any = 0) -> Any:
    if val is None or str(val).strip() == "" or str(val).lower() == "nan":
        return default
    try:
        return max(0, int(float(str(val).strip())))
    except (ValueError, TypeError):
        return default

def import_records_from_excel(db: Session, filepath: str, uploaded_file_id: int = None) -> dict:
    if not os.path.exists(filepath):
        return {"error": f"File not found at: {filepath}"}
        
    try:
        wb = openpyxl.load_workbook(filepath, data_only=True)
        sheet = wb.active
        if "Sheet2" in wb.sheetnames:
            sheet = wb["Sheet2"]
            
        imported = 0
        skipped = 0
        validation_failures = 0
        
        imported_keys = set()
        records_to_insert = []
        
        max_row = sheet.max_row
        
        # Read from row 3 onwards (Row 1 has sums/metadata, Row 2 has column headers)
        for r_idx in range(3, max_row + 1):
            date_cell = sheet.cell(row=r_idx, column=1).value
            shift_cell = sheet.cell(row=r_idx, column=2).value
            fitting_cell = sheet.cell(row=r_idx, column=3).value
            pps_cell = sheet.cell(row=r_idx, column=4).value
            part_cell = sheet.cell(row=r_idx, column=5).value
            od01_cell = sheet.cell(row=r_idx, column=6).value
            od02_cell = sheet.cell(row=r_idx, column=7).value
            noms_cell = sheet.cell(row=r_idx, column=8).value
            prod_qty_cell = sheet.cell(row=r_idx, column=9).value
            ok_qty_cell = sheet.cell(row=r_idx, column=10).value
            rej_qty_cell = sheet.cell(row=r_idx, column=11).value
            grit_cell = sheet.cell(row=r_idx, column=12).value
            machine_cell = sheet.cell(row=r_idx, column=13).value
            operator_cell = sheet.cell(row=r_idx, column=14).value
            remarks_cell = sheet.cell(row=r_idx, column=15).value
            rate_cell = sheet.cell(row=r_idx, column=16).value
            loads_cell = sheet.cell(row=r_idx, column=18).value
            extra_rate_cell = sheet.cell(row=r_idx, column=22).value
            
            # Row skipping check: if essential details are completely empty, skip
            if date_cell is None and fitting_cell is None and pps_cell is None and part_cell is None:
                skipped += 1
                continue
                
            # Validation check
            parsed_date = parse_date(date_cell)
            fitting_type = clean_fitting_type(fitting_cell)
            part_code = clean_part_code(part_cell)
            pps_no = clean_pps_number(pps_cell)
            
            if not parsed_date or not fitting_type or not pps_no or not part_code:
                validation_failures += 1
                continue
                
            shift = to_int(shift_cell, 1)
            od_01 = to_float(od01_cell, None)
            od_02 = to_float(od02_cell, None)
            noms = str(noms_cell).strip() if noms_cell is not None else None
            produce_qty = to_int(prod_qty_cell)
            ok_qty = to_int(ok_qty_cell)
            rej_qty = to_int(rej_qty_cell)
            grit = str(grit_cell).strip() if grit_cell is not None else None
            machine_method = str(machine_cell).strip() if machine_cell is not None else None
            operator_name = str(operator_cell).strip() if operator_cell is not None else None
            remarks = str(remarks_cell).strip() if remarks_cell is not None else None
            
            operation_type = normalize_operation_type(machine_method)
            
            rate = to_float(rate_cell)
            no_of_loads = to_float(loads_cell)
            extra_rate = to_float(extra_rate_cell, None)
            
            # Calculations
            amount = produce_qty * rate
            load_amount = no_of_loads * 62.5
            total_amount = amount + load_amount
            
            # Duplicate skipping logic has been removed as per user request
                
            record_obj = Record(
                date=parsed_date,
                shift=shift,
                fitting_type=fitting_type,
                pps_no=pps_no,
                part_code=part_code,
                od_01=od_01,
                od_02=od_02,
                noms=noms,
                produce_qty=produce_qty,
                ok_qty=ok_qty,
                rej_qty=rej_qty,
                grit=grit,
                machine_method=machine_method,
                operator_name=operator_name,
                remarks=remarks,
                operation_type=operation_type,
                rate=rate,
                amount=amount,
                no_of_loads=no_of_loads,
                load_amount=load_amount,
                total_amount=total_amount,
                extra_rate=extra_rate,
                uploaded_file_id=uploaded_file_id
            )
            records_to_insert.append(record_obj)
            imported += 1
            
        if records_to_insert:
            db.bulk_save_objects(records_to_insert)
            db.commit()
            
        return {
            "imported": imported,
            "skipped": skipped,
            "validation_failures": validation_failures
        }
    except Exception as e:
        db.rollback()
        raise e

def import_dpr_records_from_excel(db: Session, filepath: str, uploaded_file_id: int = None) -> dict:
    from models import DPRRecord
    if not os.path.exists(filepath):
        return {"error": f"File not found at: {filepath}"}
        
    try:
        wb = openpyxl.load_workbook(filepath, data_only=True)
        sheet = wb.active
            
        imported = 0
        skipped = 0
        validation_failures = 0
        
        imported_keys = set()
        records_to_insert = []
        
        max_row = sheet.max_row
        
        # Read from row 3 onwards (Row 1 has sums/metadata, Row 2 has column headers)
        for r_idx in range(3, max_row + 1):
            date_cell = sheet.cell(row=r_idx, column=1).value
            shift_cell = sheet.cell(row=r_idx, column=2).value
            fitting_cell = sheet.cell(row=r_idx, column=3).value
            part_cell = sheet.cell(row=r_idx, column=4).value
            od01_cell = sheet.cell(row=r_idx, column=6).value
            od02_cell = sheet.cell(row=r_idx, column=7).value
            noms_cell = sheet.cell(row=r_idx, column=8).value
            prod_qty_cell = sheet.cell(row=r_idx, column=9).value
            ok_qty_cell = sheet.cell(row=r_idx, column=10).value
            rej_qty_cell = sheet.cell(row=r_idx, column=11).value
            grit_cell = sheet.cell(row=r_idx, column=12).value
            resource_cell = sheet.cell(row=r_idx, column=13).value
            process_cell = sheet.cell(row=r_idx, column=14).value
            operator_cell = sheet.cell(row=r_idx, column=15).value
            eff_cell = sheet.cell(row=r_idx, column=16).value
            remarks_cell = sheet.cell(row=r_idx, column=17).value
            new_pc_rate_cell = sheet.cell(row=r_idx, column=18).value
            total_new_pc_rate_cell = sheet.cell(row=r_idx, column=19).value
            safety_ppe_cell = sheet.cell(row=r_idx, column=20).value
            total_safety_ppe_cell = sheet.cell(row=r_idx, column=21).value
            power_cut_cell = sheet.cell(row=r_idx, column=22).value
            other_work_cell = sheet.cell(row=r_idx, column=23).value
            
            # Row skipping check: if essential details are completely empty, skip
            if date_cell is None and fitting_cell is None and part_cell is None:
                skipped += 1
                continue
                
            # Validation check
            parsed_date = parse_date(date_cell)
            fitting_type = clean_fitting_type(fitting_cell)
            part_code = clean_part_code(part_cell)
            
            if not parsed_date or not fitting_type or not part_code:
                validation_failures += 1
                continue
                
            shift = to_int(shift_cell, 1)
            od_01 = to_float(od01_cell, None)
            od_02 = to_float(od02_cell, None)
            noms = str(noms_cell).strip() if noms_cell is not None else None
            produce_qty = to_int(prod_qty_cell)
            ok_qty = to_int(ok_qty_cell)
            rej_qty = to_int(rej_qty_cell)
            grit = str(grit_cell).strip() if grit_cell is not None else None
            resource_code = str(resource_cell).strip() if resource_cell is not None else None
            process_name = str(process_cell).strip() if process_cell is not None else None
            operator_name = str(operator_cell).strip() if operator_cell is not None else None
            efficiency = to_float(eff_cell, None)
            remarks = str(remarks_cell).strip() if remarks_cell is not None else None
            
            # Combine or select process for operation type
            op_str = process_name if process_name else (resource_code if resource_code else operator_name)
            operation_type = normalize_operation_type(op_str)
            
            new_pc_rate = to_float(new_pc_rate_cell)
            total_new_pc_rate = to_float(total_new_pc_rate_cell)
            safety_ppe_cost_pc = to_float(safety_ppe_cell)
            total_safety_ppe_cost_deduction = to_float(total_safety_ppe_cell)
            power_cut = to_float(power_cut_cell)
            other_work = to_float(other_work_cell)
            
            # Duplicate skipping logic has been removed as per user request
            record_obj = DPRRecord(
                date=parsed_date,
                shift=shift,
                fitting_type=fitting_type,
                part_code=part_code,
                od_01=od_01,
                od_02=od_02,
                noms=noms,
                produce_qty=produce_qty,
                ok_qty=ok_qty,
                rej_qty=rej_qty,
                grit=grit,
                resource_code=resource_code,
                process_name=process_name,
                operator_name=operator_name,
                efficiency=efficiency,
                remarks=remarks,
                operation_type=operation_type,
                new_pc_rate=new_pc_rate,
                total_new_pc_rate=total_new_pc_rate,
                safety_ppe_cost_pc=safety_ppe_cost_pc,
                total_safety_ppe_cost_deduction=total_safety_ppe_cost_deduction,
                power_cut=power_cut,
                other_work=other_work,
                uploaded_file_id=uploaded_file_id
            )
            records_to_insert.append(record_obj)
            imported += 1
            
        if records_to_insert:
            db.bulk_save_objects(records_to_insert)
            db.commit()
            
        return {
            "imported": imported,
            "skipped": skipped,
            "validation_failures": validation_failures
        }
    except Exception as e:
        db.rollback()
        raise e
