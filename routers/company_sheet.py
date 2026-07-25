from fastapi import APIRouter, Request, Depends, Form, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from models_new import CompanySheetRecord, ManualReviewTask, RateValidationMismatch
from services.matching_engine import find_best_selling_rate_match, find_best_production_rate_match
from services.normalization import normalize_operation_type
import pandas as pd
import hashlib
import os

router = APIRouter(prefix="/upload-company-sheet", tags=["Company Sheet"])
templates = Jinja2Templates(directory="templates")

def get_current_username(request: Request):
    return request.session.get("username")

@router.get("/", response_class=HTMLResponse)
def upload_sheet_get(request: Request):
    username = get_current_username(request)
    if not username:
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request=request, name="company_sheet_upload.html", context={"request": request})

@router.post("/", response_class=HTMLResponse)
async def upload_sheet_post(request: Request, file: UploadFile = File(...), db: Session = Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse("/login", status_code=303)
        
    if not file.filename.endswith(('.xlsx', '.xls')):
        return templates.TemplateResponse(request=request, name="company_sheet_upload.html", context={"request": request, "error": "Invalid file type. Please upload an Excel file."})
        
    temp_path = os.path.join("uploads", file.filename)
    try:
        import shutil
        with open(temp_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
            
        df = pd.read_excel(temp_path, header=None)
        
        header_row_idx = 0
        expected_cols = ['part code', 'part_code']
        for i in range(min(10, len(df))):
            row_vals = [str(v).strip().lower() for v in df.iloc[i].values if pd.notna(v)]
            if any(col in row_vals for col in expected_cols):
                header_row_idx = i
                break
                
        if len(df) > header_row_idx:
            raw_cols = [str(c).strip().lower().replace(" ", "_") for c in df.iloc[header_row_idx].values]
            seen = {}
            new_cols = []
            for c in raw_cols:
                if c in seen:
                    seen[c] += 1
                    new_cols.append(f"{c}_{seen[c]}")
                else:
                    seen[c] = 0
                    new_cols.append(c)
            df.columns = new_cols
            df = df.iloc[header_row_idx + 1:].reset_index(drop=True)
        else:
            raw_cols = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
            seen = {}
            new_cols = []
            for c in raw_cols:
                if c in seen:
                    seen[c] += 1
                    new_cols.append(f"{c}_{seen[c]}")
                else:
                    seen[c] = 0
                    new_cols.append(c)
            df.columns = new_cols
        
        rows_processed = 0
        rows_mapped = 0
        rows_missing = 0
        rows_review = 0
        
        for index, row in df.iterrows():
            date_val = row.get("date") if pd.notna(row.get("date")) else None
            if pd.notna(date_val) and isinstance(date_val, str):
                try: date_val = pd.to_datetime(date_val).date()
                except: date_val = None
            elif pd.notna(date_val) and hasattr(date_val, "date"):
                date_val = date_val.date()
                
            pps_no = str(row.get("pps_number", row.get("pps_no", ""))).strip()
            part_code = str(row.get("part_code", "")).strip()
            fitting_type = str(row.get("fitting_type", row.get("types_of_fitting", ""))).strip()
            
            try: od_01 = float(row.get("od1", row.get("od_01", row.get("od-01", 0))))
            except: od_01 = None
            
            try: od_02 = float(row.get("od2", row.get("od_02", row.get("od-02", 0))))
            except: od_02 = None
            
            try: quantity = int(row.get("quantity", row.get("qty", row.get("produce_qty", row.get("ok_qty", 0)))))
            except: quantity = 0
            
            machine_method = str(row.get("machine_method", row.get("machine/method", ""))).strip()
            if machine_method and machine_method.lower() == "nan": machine_method = None
            elif not machine_method: machine_method = None

            process_name = str(row.get("process_name", row.get("process", ""))).strip()
            if process_name and process_name.lower() == "nan": process_name = None
            elif not process_name: process_name = None
            
            op_str = process_name if process_name else machine_method
            operation_type = normalize_operation_type(op_str)
            
            record_data = {
                "pps_no": pps_no if pps_no and pps_no.lower() != "nan" else None,
                "part_code": part_code if part_code and part_code.lower() != "nan" else None,
                "fitting_type": fitting_type if fitting_type and fitting_type.lower() != "nan" else None,
                "od_01": od_01,
                "od_02": od_02,
                "operation_type": operation_type
            }
            
            # Match both selling and production rates independently
            selling_rate_record, selling_conf = find_best_selling_rate_match(db, record_data)
            production_rate_record, prod_conf = find_best_production_rate_match(db, record_data)
            
            cs_record = CompanySheetRecord(
                date=date_val,
                pps_no=record_data["pps_no"],
                part_code=record_data["part_code"],
                fitting_type=record_data["fitting_type"],
                od_01=od_01,
                od_02=od_02,
                operation_type=operation_type,
                quantity=quantity,
                selling_rate=selling_rate_record.selling_rate if selling_rate_record else None,
                production_rate=production_rate_record.production_rate if production_rate_record else None,
                selling_match_confidence=selling_conf,
                production_match_confidence=prod_conf,
                source_file=file.filename
            )
            db.add(cs_record)
            db.flush()
            
            # Rate Validation ONLY if client uploaded their own rates
            uploaded_selling_rate = row.get("selling_rate", row.get("rate", None))
            if pd.notna(uploaded_selling_rate):
                try: uploaded_selling_rate = float(uploaded_selling_rate)
                except: uploaded_selling_rate = None
            else:
                uploaded_selling_rate = None
                
            uploaded_production_rate = row.get("production_rate", None)
            if pd.notna(uploaded_production_rate):
                try: uploaded_production_rate = float(uploaded_production_rate)
                except: uploaded_production_rate = None
            else:
                uploaded_production_rate = None
                
            if uploaded_selling_rate is not None and selling_rate_record and selling_conf in ["High", "Medium"]:
                expected_rate = selling_rate_record.selling_rate
                if expected_rate != uploaded_selling_rate:
                    difference = uploaded_selling_rate - expected_rate
                    diff_pct = abs(difference / expected_rate * 100) if expected_rate != 0 else 100.0
                    
                    status = "Critical" if diff_pct > 5.0 else ("Warning" if diff_pct > 0.0 else "Valid")
                    
                    if status != "Valid":
                        mismatch = RateValidationMismatch(
                            date=date_val, pps_no=record_data["pps_no"], part_code=record_data["part_code"],
                            operation_type=operation_type, expected_rate=expected_rate, uploaded_rate=uploaded_selling_rate,
                            difference=difference, difference_percentage=diff_pct, validation_status=status, source_file=file.filename
                        )
                        db.add(mismatch)

            rows_processed += 1
            
            if selling_conf in ["High", "Medium"] and prod_conf in ["High", "Medium"]:
                rows_mapped += 1
            else:
                if selling_conf not in ["High", "Medium"] or prod_conf not in ["High", "Medium"]:
                    issue = "Low Confidence Match" if (selling_conf == "Low" or prod_conf == "Low") else "No Match Found"
                    rows_review += 1 if (selling_conf != "None" or prod_conf != "None") else 0
                    rows_missing += 1 if (selling_conf == "None" and prod_conf == "None") else 0
                    
                    review_task = ManualReviewTask(
                        company_sheet_record_id=cs_record.id,
                        candidate_selling_rate_id=selling_rate_record.id if selling_rate_record else None,
                        candidate_production_rate_id=production_rate_record.id if production_rate_record else None,
                        selling_confidence_score=selling_conf,
                        production_confidence_score=prod_conf,
                        issue_type=issue
                    )
                    db.add(review_task)
                
        db.commit()
        
        stats = {
            "processed": rows_processed,
            "mapped": rows_mapped,
            "missing": rows_missing,
            "review": rows_review
        }
        
        if os.path.exists(temp_path):
            os.remove(temp_path)
            
        return templates.TemplateResponse(request=request, name="company_sheet_upload.html", context={"request": request, "stats": stats})
        
    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return templates.TemplateResponse(request=request, name="company_sheet_upload.html", context={"request": request, "error": f"Failed to process sheet: {str(e)}"})
