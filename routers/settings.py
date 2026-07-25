from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import get_db
from models_new import SystemSettings

router = APIRouter(prefix="/settings", tags=["Settings"])
templates = Jinja2Templates(directory="templates")

def get_current_username(request: Request):
    return request.session.get("username")

def get_setting(db: Session, key: str, default: str) -> str:
    setting = db.query(SystemSettings).filter(SystemSettings.key == key).first()
    if setting:
        return setting.value
    return default

@router.get("/", response_class=HTMLResponse)
def settings_dashboard(request: Request, db: Session = Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse("/login", status_code=303)
        
    critical_tolerance = get_setting(db, "critical_tolerance", "5.0")
    warning_tolerance = get_setting(db, "warning_tolerance", "0.0")
    
    return templates.TemplateResponse(request=request, name="settings.html", 
                                     context={
                                         "request": request, 
                                         "critical_tolerance": critical_tolerance,
                                         "warning_tolerance": warning_tolerance
                                     })

@router.post("/")
def save_settings(request: Request, db: Session = Depends(get_db),
                  critical_tolerance: str = Form("5.0"),
                  warning_tolerance: str = Form("0.0")):
    username = get_current_username(request)
    if not username:
        return RedirectResponse("/login", status_code=303)
        
    def update_setting(key: str, value: str, desc: str):
        setting = db.query(SystemSettings).filter(SystemSettings.key == key).first()
        if setting:
            setting.value = value
        else:
            new_setting = SystemSettings(key=key, value=value, description=desc)
            db.add(new_setting)
            
    update_setting("critical_tolerance", critical_tolerance, "Tolerance % for Critical Validation Mismatch")
    update_setting("warning_tolerance", warning_tolerance, "Tolerance % for Warning Validation Mismatch")
    
    db.commit()
    
    return RedirectResponse("/settings?success=1", status_code=303)
