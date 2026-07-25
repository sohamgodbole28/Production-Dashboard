from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from models_new import ManualReviewTask, CompanySheetRecord, SellingRateMaster, ProductionRateMaster
from sqlalchemy import desc
from datetime import datetime

router = APIRouter(prefix="/manual-review", tags=["Manual Review"])
templates = Jinja2Templates(directory="templates")

def get_current_username(request: Request):
    return request.session.get("username")

@router.get("/", response_class=HTMLResponse)
def manual_review_queue(request: Request, db: Session = Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse("/login", status_code=303)
        
    tasks = db.query(ManualReviewTask).filter(ManualReviewTask.is_resolved == False).order_by(desc(ManualReviewTask.created_at)).all()
    
    task_data = []
    for t in tasks:
        cs_record = db.query(CompanySheetRecord).filter(CompanySheetRecord.id == t.company_sheet_record_id).first()
        cand_selling = db.query(SellingRateMaster).filter(SellingRateMaster.id == t.candidate_selling_rate_id).first() if t.candidate_selling_rate_id else None
        cand_production = db.query(ProductionRateMaster).filter(ProductionRateMaster.id == t.candidate_production_rate_id).first() if t.candidate_production_rate_id else None
        
        task_data.append({
            "task": t,
            "record": cs_record,
            "cand_selling": cand_selling,
            "cand_production": cand_production
        })
        
    return templates.TemplateResponse(request=request, name="manual_review_queue.html", 
                                     context={"request": request, "task_data": task_data})

@router.post("/approve/{task_id}")
def approve_match(request: Request, task_id: int, db: Session = Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse("/login", status_code=303)
        
    task = db.query(ManualReviewTask).filter(ManualReviewTask.id == task_id).first()
    if task and not task.is_resolved:
        task.is_resolved = True
        task.resolved_by = username
        task.resolution_action = "Approved Suggested Match"
        task.resolved_at = datetime.now()
        
        # Update Company Sheet Record
        if task.company_sheet_record_id:
            cs_record = db.query(CompanySheetRecord).filter(CompanySheetRecord.id == task.company_sheet_record_id).first()
            if cs_record:
                if task.candidate_selling_rate_id:
                    cand_s = db.query(SellingRateMaster).filter(SellingRateMaster.id == task.candidate_selling_rate_id).first()
                    if cand_s:
                        cs_record.selling_rate = cand_s.selling_rate
                        cs_record.selling_match_confidence = "Manual Approval"
                        
                if task.candidate_production_rate_id:
                    cand_p = db.query(ProductionRateMaster).filter(ProductionRateMaster.id == task.candidate_production_rate_id).first()
                    if cand_p:
                        cs_record.production_rate = cand_p.production_rate
                        cs_record.production_match_confidence = "Manual Approval"
                        
        db.commit()
        
    return RedirectResponse("/manual-review", status_code=303)

@router.post("/clear-all")
def clear_all_manual_review(request: Request, db: Session = Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse("/login", status_code=303)
        
    db.query(ManualReviewTask).delete()
    db.commit()
    return RedirectResponse("/manual-review", status_code=303)
