from fastapi import APIRouter, Request, Depends, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
from models_new import CompanySheetRecord

router = APIRouter(prefix="/profit-intelligence", tags=["Profit Intelligence"])
templates = Jinja2Templates(directory="templates")

def get_current_username(request: Request):
    return request.session.get("username")

@router.get("/", response_class=HTMLResponse)
def profit_intelligence_dashboard(request: Request, db: Session = Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse("/login", status_code=303)
        
    records = db.query(CompanySheetRecord).all()
    
    analysis_results = []
    total_revenue_all = 0
    total_cost_all = 0
    total_profit_all = 0
    
    for r in records:
        part = r.part_code
        fitting = r.fitting_type
        od1 = r.od_01
        od2 = r.od_02
        op_type = r.operation_type
        qty = float(r.quantity or 0)
        
        selling_rate = float(r.selling_rate or 0)
        prod_rate = float(r.production_rate or 0)
        
        profit_per_piece = selling_rate - prod_rate
        total_revenue = qty * selling_rate
        total_cost = qty * prod_rate
        total_profit = qty * profit_per_piece
        
        total_revenue_all += total_revenue
        total_cost_all += total_cost
        total_profit_all += total_profit
        
        analysis_results.append({
            "part_code": part,
            "fitting_type": fitting,
            "od_01": od1,
            "od_02": od2,
            "operation_type": op_type,
            "quantity": qty,
            "selling_rate": selling_rate,
            "production_rate": prod_rate,
            "profit_per_piece": profit_per_piece,
            "total_revenue": total_revenue,
            "total_cost": total_cost,
            "total_profit": total_profit,
            "selling_match_confidence": r.selling_match_confidence,
            "production_match_confidence": r.production_match_confidence,
            "source_file": r.source_file
        })
        
    # Sort by total profit descending
    analysis_results.sort(key=lambda x: x["total_profit"], reverse=True)
    
    return templates.TemplateResponse(request=request, name="profit_intelligence.html", 
                                     context={
                                         "request": request, 
                                         "results": analysis_results,
                                         "total_revenue": total_revenue_all,
                                         "total_cost": total_cost_all,
                                         "total_profit": total_profit_all
                                     })
