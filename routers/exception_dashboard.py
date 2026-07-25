from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import desc
from database import get_db
from models_new import CompanySheetRecord, RateValidationMismatch, ManualReviewTask

router = APIRouter(prefix="/exception-dashboard", tags=["Exceptions"])
templates = Jinja2Templates(directory="templates")

def get_current_username(request: Request):
    return request.session.get("username")

@router.get("/", response_class=HTMLResponse)
def exception_dashboard(request: Request, db: Session = Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse("/login", status_code=303)
        
    # 1. Missing Rates (Company sheet uploads that failed to match)
    missing_rates = db.query(ManualReviewTask).filter(
        ManualReviewTask.issue_type == "No Match Found",
        ManualReviewTask.is_resolved == False
    ).order_by(desc(ManualReviewTask.created_at)).limit(50).all()
    
    # 2. Critical Validation Mismatches
    critical_mismatches = db.query(RateValidationMismatch).filter(
        RateValidationMismatch.validation_status == "Critical",
        RateValidationMismatch.is_resolved == False
    ).order_by(desc(RateValidationMismatch.created_at)).limit(50).all()
    
    # Load related company records for missing rates
    missing_data = []
    for task in missing_rates:
        record = db.query(CompanySheetRecord).filter(CompanySheetRecord.id == task.company_sheet_record_id).first()
        if record:
            missing_data.append({"task": task, "record": record})
            
    return templates.TemplateResponse(request=request, name="exception_dashboard.html", 
                                     context={
                                         "request": request, 
                                         "missing_data": missing_data,
                                         "critical_mismatches": critical_mismatches
                                     })

@router.post("/clear-all")
def clear_all_exceptions(request: Request, db: Session = Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse("/login", status_code=303)
        
    db.query(RateValidationMismatch).delete()
    db.query(ManualReviewTask).delete()
    db.commit()
    return RedirectResponse("/exception-dashboard", status_code=303)
