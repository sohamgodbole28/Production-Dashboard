from fastapi import APIRouter, Request, Depends, Form, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from models_new import RateValidationMismatch
from sqlalchemy import desc

router = APIRouter(prefix="/rate-validation", tags=["Rate Validation"])
templates = Jinja2Templates(directory="templates")

def get_current_username(request: Request):
    return request.session.get("username")

@router.get("/", response_class=HTMLResponse)
def rate_validation_dashboard(request: Request, db: Session = Depends(get_db), 
                              status_filter: str = Query(None),
                              show_resolved: bool = Query(False)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse("/login", status_code=303)
        
    query = db.query(RateValidationMismatch)
    
    if not show_resolved:
        query = query.filter(RateValidationMismatch.is_resolved == False)
        
    if status_filter in ["Warning", "Critical"]:
        query = query.filter(RateValidationMismatch.validation_status == status_filter)
        
    mismatches = query.order_by(desc(RateValidationMismatch.created_at)).all()
    
    return templates.TemplateResponse(request=request, name="rate_validation_dashboard.html", 
                                     context={"request": request, 
                                              "mismatches": mismatches,
                                              "status_filter": status_filter,
                                              "show_resolved": show_resolved})

@router.post("/resolve/{mismatch_id}")
def resolve_mismatch(request: Request, mismatch_id: int, db: Session = Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse("/login", status_code=303)
        
    mismatch = db.query(RateValidationMismatch).filter(RateValidationMismatch.id == mismatch_id).first()
    if mismatch:
        mismatch.is_resolved = True
        db.commit()
        
    return RedirectResponse("/rate-validation", status_code=303)
