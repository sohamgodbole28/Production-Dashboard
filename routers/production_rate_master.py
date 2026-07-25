from fastapi import APIRouter, Request, Depends, Form, File, UploadFile, Query, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from models_new import ProductionRateMaster
from datetime import datetime

router = APIRouter(prefix="/production-rate-master", tags=["Production Rate Master"])
templates = Jinja2Templates(directory="templates")

def get_current_username(request: Request):
    return request.session.get("username")

@router.get("/", response_class=HTMLResponse)
def production_rate_master_dashboard(request: Request, db: Session = Depends(get_db),
                         part_code: str = Query(None),
                         fitting_type: str = Query(None)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse("/login", status_code=303)
        
    query = db.query(ProductionRateMaster)
    if part_code:
        query = query.filter(ProductionRateMaster.part_code.ilike(f"%{part_code}%"))
    if fitting_type:
        query = query.filter(ProductionRateMaster.fitting_type.ilike(f"%{fitting_type}%"))
        
    records = query.order_by(ProductionRateMaster.effective_date.desc()).limit(100).all()
    
    unique_types = [r[0] for r in db.query(ProductionRateMaster.fitting_type).distinct().all() if r[0]]
    
    return templates.TemplateResponse(request=request, name="production_rate_master_dashboard.html", 
                                     context={"request": request, "records": records, 
                                              "unique_types": unique_types,
                                              "part_code": part_code or "",
                                              "fitting_type": fitting_type or ""})
