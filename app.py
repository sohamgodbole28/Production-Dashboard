import os
import json
import io
import datetime as dt
import bcrypt
import pandas as pd
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Depends, Form, File, UploadFile, HTTPException, Query
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import extract
from starlette.middleware.sessions import SessionMiddleware
from database import engine, Base, SessionLocal, get_db
from models import User, Record, DPRRecord, UploadedFile
from models_new import SellingRateMaster, ProductionRateMaster, CompanySheetRecord, RateValidationMismatch, ManualReviewTask, SystemSettings
import hashlib
from import_excel import import_records_from_excel, import_dpr_records_from_excel, clean_fitting_type, clean_part_code, clean_pps_number, to_float, parse_date
from services.normalization import normalize_operation_type
STATS_FILE = 'import_stats.json'

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.username == 'admin').first()
        if not admin:
            pwd_hash = bcrypt.hashpw(b'admin123', bcrypt.gensalt()).decode('utf-8')
            admin = User(username='admin', password_hash=pwd_hash, must_change_password=True)
            db.add(admin)
            db.commit()
        record_count = db.query(Record).count()
        if record_count == 0:
            excel_path = 'F:\\Production Dashboard\\Sept 2025.xlsx'
            if os.path.exists(excel_path):
                stats = import_records_from_excel(db, excel_path)
                with open(STATS_FILE, 'w') as f:
                    json.dump(stats, f)
            else:
                local_excel = 'Sept 2025.xlsx'
                if os.path.exists(local_excel):
                    stats = import_records_from_excel(db, local_excel)
                    with open(STATS_FILE, 'w') as f:
                        json.dump(stats, f)
    except Exception as e:
        print('Error during startup seeding:', e)
    finally:
        db.close()
    yield
app = FastAPI(lifespan=lifespan)

from routers import selling_rate_master, production_rate_master, company_sheet, rate_validation, manual_review, profit_intelligence, exception_dashboard, settings
app.include_router(selling_rate_master.router)
app.include_router(production_rate_master.router)
app.include_router(company_sheet.router)
app.include_router(rate_validation.router)
app.include_router(manual_review.router)
app.include_router(profit_intelligence.router)
app.include_router(exception_dashboard.router)
app.include_router(settings.router)

os.makedirs('static', exist_ok=True)
os.makedirs('templates', exist_ok=True)
os.makedirs('uploads', exist_ok=True)
app.mount('/static', StaticFiles(directory='static'), name='static')
templates = Jinja2Templates(directory='templates')
templates.env.globals.update(max=max, min=min)

def get_current_username(request: Request):
    return request.session.get('username')

@app.middleware('http')
async def add_session_to_templates(request: Request, call_next):
    request.state.username = request.session.get('username')
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == 'admin').first()
        request.state.must_change_password = user.must_change_password if user else False
    except Exception:
        request.state.must_change_password = False
    finally:
        db.close()
    response = await call_next(request)
    return response
app.add_middleware(SessionMiddleware, secret_key='manufacturing_secret_session_key_12345', max_age=None)

@app.get('/login', response_class=HTMLResponse)
def login_get(request: Request):
    if request.session.get('username'):
        return RedirectResponse('/', status_code=303)
    return templates.TemplateResponse(request=request, name='login.html', context={'request': request, 'error': None, 'must_change_password': request.state.must_change_password})

@app.post('/login')
def login_post(request: Request, username: str=Form(...), password: str=Form(...), db: Session=Depends(get_db)):
    user = db.query(User).filter(User.username == username.strip()).first()
    if user and bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
        request.session['username'] = user.username
        return RedirectResponse('/', status_code=303)
    return templates.TemplateResponse(request=request, name='login.html', context={'request': request, 'error': 'Invalid username or password', 'must_change_password': request.state.must_change_password})

@app.get('/logout')
def logout(request: Request):
    request.session.clear()
    return RedirectResponse('/login', status_code=303)

@app.get('/', response_class=HTMLResponse)
def search_records(request: Request, fitting_types: list[str] | None = Query(None), pps_no: str | None = Query(None), part_code: str | None = Query(None), filter_month: str | None = Query(None), filter_year: str | None = Query(None), sort_by: str=Query('date'), order: str=Query('desc'), page: int=Query(1), db: Session=Depends(get_db)):
    unique_types = [r[0] for r in db.query(Record.fitting_type).distinct().all() if r[0]]
    unique_types.sort()
    query = db.query(Record)
    if fitting_types:
        clean_types = [clean_fitting_type(t) for t in fitting_types if t]
        if clean_types:
            query = query.filter(Record.fitting_type.in_(clean_types))
    if pps_no:
        query = query.filter(Record.pps_no.ilike(f'%{clean_pps_number(pps_no)}%'))
    if part_code:
        query = query.filter(Record.part_code.ilike(f'%{clean_part_code(part_code)}%'))
    f_month = int(filter_month) if filter_month and filter_month.isdigit() else None
    f_year = int(filter_year) if filter_year and filter_year.isdigit() else None
    if f_month:
        query = query.filter(extract('month', Record.date) == f_month)
    if f_year:
        query = query.filter(extract('year', Record.date) == f_year)
    col = getattr(Record, sort_by, Record.date)
    if order == 'asc':
        query = query.order_by(col.asc())
    else:
        query = query.order_by(col.desc())
    limit = 50
    offset = (page - 1) * limit
    total_records = query.count()
    records = query.offset(offset).limit(limit).all()
    total_pages = max(1, (total_records + limit - 1) // limit)
    first_run_stats = None
    if os.path.exists(STATS_FILE):
        try:
            with open(STATS_FILE, 'r') as f:
                first_run_stats = json.load(f)
            os.remove(STATS_FILE)
        except Exception:
            pass
    return templates.TemplateResponse(request=request, name='search.html', context={'request': request, 'records': records, 'unique_types': unique_types, 'fitting_types': fitting_types or [], 'pps_no': pps_no or '', 'part_code': part_code or '', 'filter_month': f_month or '', 'filter_year': f_year or '', 'sort_by': sort_by, 'order': order, 'page': page, 'total_pages': total_pages, 'total_records': total_records, 'first_run_stats': first_run_stats, 'username': request.state.username, 'must_change_password': request.state.must_change_password})

@app.get('/records/{record_id}', response_class=HTMLResponse)
def record_details(request: Request, record_id: int, db: Session=Depends(get_db)):
    record = db.query(Record).filter(Record.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail='Record not found')
    return templates.TemplateResponse(request=request, name='record_details.html', context={'request': request, 'record': record, 'username': request.state.username, 'must_change_password': request.state.must_change_password})

@app.get('/admin', response_class=HTMLResponse)
def admin_dashboard(request: Request, fitting_types: list[str] | None = Query(None), pps_no: str | None = Query(None), part_code: str | None = Query(None), filter_month: str | None = Query(None), filter_year: str | None = Query(None), sort_by: str=Query('date'), order: str=Query('desc'), page: int=Query(1), db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    unique_types = [r[0] for r in db.query(Record.fitting_type).distinct().all() if r[0]]
    unique_types.sort()
    query = db.query(Record)
    if fitting_types:
        clean_types = [clean_fitting_type(t) for t in fitting_types if t]
        if clean_types:
            query = query.filter(Record.fitting_type.in_(clean_types))
    if pps_no:
        query = query.filter(Record.pps_no.ilike(f'%{clean_pps_number(pps_no)}%'))
    if part_code:
        query = query.filter(Record.part_code.ilike(f'%{clean_part_code(part_code)}%'))
    f_month = int(filter_month) if filter_month and filter_month.isdigit() else None
    f_year = int(filter_year) if filter_year and filter_year.isdigit() else None
    if f_month:
        query = query.filter(extract('month', Record.date) == f_month)
    if f_year:
        query = query.filter(extract('year', Record.date) == f_year)
    col = getattr(Record, sort_by, Record.date)
    if order == 'asc':
        query = query.order_by(col.asc())
    else:
        query = query.order_by(col.desc())
    limit = 50
    offset = (page - 1) * limit
    total_records = query.count()
    records = query.offset(offset).limit(limit).all()
    total_pages = max(1, (total_records + limit - 1) // limit)
    return templates.TemplateResponse(request=request, name='admin.html', context={'request': request, 'records': records, 'unique_types': unique_types, 'fitting_types': fitting_types or [], 'pps_no': pps_no or '', 'part_code': part_code or '', 'filter_month': f_month or '', 'filter_year': f_year or '', 'active_filters': bool(fitting_types or pps_no or part_code or f_month or f_year), 'sort_by': sort_by, 'order': order, 'page': page, 'total_pages': total_pages, 'total_records': total_records, 'username': username, 'must_change_password': request.state.must_change_password})

@app.get('/admin/add', response_class=HTMLResponse)
def admin_add_get(request: Request, db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    unique_types = [r[0] for r in db.query(Record.fitting_type).distinct().all() if r[0]]
    unique_types.sort()
    return templates.TemplateResponse(request=request, name='admin_add.html', context={'request': request, 'username': username, 'must_change_password': request.state.must_change_password, 'duplicate_warning': False, 'form_data': {}, 'unique_types': unique_types})

@app.post('/admin/add')
def admin_add_post(request: Request, date_val: str=Form(...), shift_val: int=Form(1), fitting_val: str=Form(...), pps_val: str=Form(...), part_val: str=Form(...), od_01: str=Form(''), od_02: str=Form(''), noms: str=Form(''), produce_qty: int=Form(0), ok_qty: int=Form(0), rej_qty: int=Form(0), grit: str=Form(''), machine_method: str=Form(''), operator_name: str=Form(''), remarks: str=Form(''), rate: float=Form(0.0), no_of_loads: float=Form(0.0), extra_rate: str=Form(''), save_anyway: int=Form(0), db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    parsed_date = parse_date(date_val)
    fitting_type = clean_fitting_type(fitting_val)
    pps_no = clean_pps_number(pps_val)
    part_code = clean_part_code(part_val)
    form_data = {'date_val': date_val, 'shift_val': shift_val, 'fitting_val': fitting_val, 'pps_val': pps_val, 'part_val': part_val, 'od_01': od_01, 'od_02': od_02, 'noms': noms, 'produce_qty': produce_qty, 'ok_qty': ok_qty, 'rej_qty': rej_qty, 'grit': grit, 'machine_method': machine_method, 'operator_name': operator_name, 'remarks': remarks, 'rate': rate, 'no_of_loads': no_of_loads, 'extra_rate': extra_rate}
    if not parsed_date:
        return templates.TemplateResponse(request=request, name='admin_add.html', context={'request': request, 'username': username, 'must_change_password': request.state.must_change_password, 'error': 'Invalid date format. Use YYYY-MM-DD', 'duplicate_warning': False, 'form_data': form_data})
    if not save_anyway:
        existing_duplicate = db.query(Record).filter(Record.fitting_type == fitting_type, Record.pps_no == pps_no, Record.part_code == part_code).first()
        if existing_duplicate:
            return templates.TemplateResponse(request=request, name='admin_add.html', context={'request': request, 'username': username, 'must_change_password': request.state.must_change_password, 'duplicate_warning': True, 'form_data': form_data})
    amount = produce_qty * rate
    load_amount = no_of_loads * 62.5
    total_amount = amount + load_amount
    extra_rate_parsed = to_float(extra_rate, None)
    operation_type = normalize_operation_type(machine_method)
    new_record = Record(date=parsed_date, shift=shift_val, fitting_type=fitting_type, pps_no=pps_no, part_code=part_code, od_01=to_float(od_01, None), od_02=to_float(od_02, None), noms=noms.strip() or None, produce_qty=produce_qty, ok_qty=ok_qty, rej_qty=rej_qty, grit=grit.strip() or None, machine_method=machine_method.strip() or None, operator_name=operator_name.strip() or None, remarks=remarks.strip() or None, operation_type=operation_type, rate=rate, amount=amount, no_of_loads=no_of_loads, load_amount=load_amount, total_amount=total_amount, extra_rate=extra_rate_parsed)
    db.add(new_record)
    db.commit()
    return RedirectResponse('/admin', status_code=303)

@app.get('/admin/edit/{record_id}', response_class=HTMLResponse)
def admin_edit_get(request: Request, record_id: int, db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    record = db.query(Record).filter(Record.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail='Record not found')
    form_data = {'date_val': record.date.strftime('%Y-%m-%d'), 'shift_val': record.shift, 'fitting_val': record.fitting_type, 'pps_val': record.pps_no, 'part_val': record.part_code, 'od_01': record.od_01 or '', 'od_02': record.od_02 or '', 'noms': record.noms or '', 'produce_qty': record.produce_qty, 'ok_qty': record.ok_qty, 'rej_qty': record.rej_qty, 'grit': record.grit or '', 'machine_method': record.machine_method or '', 'operator_name': record.operator_name or '', 'remarks': record.remarks or '', 'rate': record.rate, 'no_of_loads': record.no_of_loads, 'extra_rate': record.extra_rate or ''}
    unique_types = [r[0] for r in db.query(Record.fitting_type).distinct().all() if r[0]]
    unique_types.sort()
    return templates.TemplateResponse(request=request, name='admin_edit.html', context={'request': request, 'record_id': record_id, 'username': username, 'must_change_password': request.state.must_change_password, 'duplicate_warning': False, 'form_data': form_data, 'unique_types': unique_types})

@app.post('/admin/edit/{record_id}')
def admin_edit_post(request: Request, record_id: int, date_val: str=Form(...), shift_val: int=Form(1), fitting_val: str=Form(...), pps_val: str=Form(...), part_val: str=Form(...), od_01: str=Form(''), od_02: str=Form(''), noms: str=Form(''), produce_qty: int=Form(0), ok_qty: int=Form(0), rej_qty: int=Form(0), grit: str=Form(''), machine_method: str=Form(''), operator_name: str=Form(''), remarks: str=Form(''), rate: float=Form(0.0), no_of_loads: float=Form(0.0), extra_rate: str=Form(''), save_anyway: int=Form(0), db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    record = db.query(Record).filter(Record.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail='Record not found')
    parsed_date = parse_date(date_val)
    fitting_type = clean_fitting_type(fitting_val)
    pps_no = clean_pps_number(pps_val)
    part_code = clean_part_code(part_val)
    form_data = {'date_val': date_val, 'shift_val': shift_val, 'fitting_val': fitting_val, 'pps_val': pps_val, 'part_val': part_val, 'od_01': od_01, 'od_02': od_02, 'noms': noms, 'produce_qty': produce_qty, 'ok_qty': ok_qty, 'rej_qty': rej_qty, 'grit': grit, 'machine_method': machine_method, 'operator_name': operator_name, 'remarks': remarks, 'rate': rate, 'no_of_loads': no_of_loads, 'extra_rate': extra_rate}
    if not parsed_date:
        return templates.TemplateResponse(request=request, name='admin_edit.html', context={'request': request, 'record_id': record_id, 'username': username, 'must_change_password': request.state.must_change_password, 'error': 'Invalid date format. Use YYYY-MM-DD', 'duplicate_warning': False, 'form_data': form_data})
    if not save_anyway:
        existing_duplicate = db.query(Record).filter(Record.fitting_type == fitting_type, Record.pps_no == pps_no, Record.part_code == part_code, Record.id != record_id).first()
        if existing_duplicate:
            return templates.TemplateResponse(request=request, name='admin_edit.html', context={'request': request, 'record_id': record_id, 'username': username, 'must_change_password': request.state.must_change_password, 'duplicate_warning': True, 'form_data': form_data})
    amount = produce_qty * rate
    load_amount = no_of_loads * 62.5
    total_amount = amount + load_amount
    record.date = parsed_date
    record.shift = shift_val
    record.fitting_type = fitting_type
    record.pps_no = pps_no
    record.part_code = part_code
    record.od_01 = to_float(od_01, None)
    record.od_02 = to_float(od_02, None)
    record.noms = noms.strip() or None
    record.produce_qty = produce_qty
    record.ok_qty = ok_qty
    record.rej_qty = rej_qty
    record.grit = grit.strip() or None
    record.machine_method = machine_method.strip() or None
    record.operator_name = operator_name.strip() or None
    record.remarks = remarks.strip() or None
    record.operation_type = normalize_operation_type(machine_method)
    record.rate = rate
    record.amount = amount
    record.no_of_loads = no_of_loads
    record.load_amount = load_amount
    record.total_amount = total_amount
    record.extra_rate = to_float(extra_rate, None)
    db.commit()
    return RedirectResponse('/admin', status_code=303)

def cleanup_orphaned_files(db: Session):
    try:
        from models import UploadedFile, Record, DPRRecord
        orphans = db.query(UploadedFile).filter(
            ~UploadedFile.id.in_(db.query(Record.uploaded_file_id).filter(Record.uploaded_file_id.isnot(None))),
            ~UploadedFile.id.in_(db.query(DPRRecord.uploaded_file_id).filter(DPRRecord.uploaded_file_id.isnot(None)))
        ).all()
        for orphan in orphans:
            db.delete(orphan)
        db.commit()
    except Exception as e:
        print("Error cleaning up orphaned files:", e)

@app.post('/admin/delete/{record_id}')
def admin_delete_post(request: Request, record_id: int, db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    record = db.query(Record).filter(Record.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail='Record not found')
    db.query(SellingRateMaster).filter(SellingRateMaster.source_record_id == record_id).update({"source_record_id": None})
    db.delete(record)
    db.commit()
    from services.rate_generator import generate_rate_intelligence
    generate_rate_intelligence(db)
    cleanup_orphaned_files(db)
    return RedirectResponse('/admin', status_code=303)

@app.post('/admin/delete-all')
def admin_delete_all(request: Request, fitting_types: list[str] | None = Query(None), pps_no: str | None = Query(None), part_code: str | None = Query(None), filter_month: str | None = Query(None), filter_year: str | None = Query(None), db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    query = db.query(Record)
    if fitting_types:
        clean_types = [clean_fitting_type(t) for t in fitting_types if t]
        if clean_types:
            query = query.filter(Record.fitting_type.in_(clean_types))
    if pps_no:
        query = query.filter(Record.pps_no.ilike(f'%{clean_pps_number(pps_no)}%'))
    if part_code:
        query = query.filter(Record.part_code.ilike(f'%{clean_part_code(part_code)}%'))
    f_month = int(filter_month) if filter_month and filter_month.isdigit() else None
    f_year = int(filter_year) if filter_year and filter_year.isdigit() else None
    if f_month:
        query = query.filter(extract('month', Record.date) == f_month)
    if f_year:
        query = query.filter(extract('year', Record.date) == f_year)
    record_ids = query.with_entities(Record.id)
    db.query(SellingRateMaster).filter(SellingRateMaster.source_record_id.in_(record_ids)).update({"source_record_id": None}, synchronize_session=False)
    deleted_count = query.delete(synchronize_session=False)
    db.commit()
    if os.path.exists(STATS_FILE):
        os.remove(STATS_FILE)
    from services.rate_generator import generate_rate_intelligence
    generate_rate_intelligence(db)
    cleanup_orphaned_files(db)
    return RedirectResponse('/admin?deleted_all=' + str(deleted_count), status_code=303)

@app.get('/admin/import', response_class=HTMLResponse)
def admin_import_get(request: Request):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
        
    rollback_status = request.query_params.get("rollback")
    error = request.query_params.get("error")
    
    return templates.TemplateResponse(request=request, name='import_excel.html', context={
        'request': request, 
        'username': username, 
        'must_change_password': request.state.must_change_password, 
        'stats': None, 
        'error': error,
        'rollback_status': rollback_status
    })

@app.post('/admin/import', response_class=HTMLResponse)
async def admin_import_post(request: Request, file: UploadFile=File(...), file_type: str=Form("standard"), db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    if not file.filename.endswith(('.xlsx', '.xls')):
        return templates.TemplateResponse(request=request, name='import_excel.html', context={'request': request, 'username': username, 'must_change_password': request.state.must_change_password, 'stats': None, 'error': 'Invalid file type. Please upload an Excel file (.xlsx or .xls)'})
    temp_path = os.path.join('uploads', file.filename)
    try:
        import shutil
        with open(temp_path, 'wb') as f:
            shutil.copyfileobj(file.file, f)
            
        sha256_hash = hashlib.sha256()
        with open(temp_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        file_hash = sha256_hash.hexdigest()
        
        existing_file = db.query(UploadedFile).filter(UploadedFile.file_hash == file_hash).first()
        if existing_file:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            return templates.TemplateResponse(request=request, name='import_excel.html', context={'request': request, 'username': username, 'must_change_password': request.state.must_change_password, 'stats': None, 'error': f'This exact file ({existing_file.filename}) has already been uploaded.'})

        new_upload = UploadedFile(filename=file.filename, file_hash=file_hash)
        db.add(new_upload)
        db.commit()
        
        if file_type == "dpr":
            stats = import_dpr_records_from_excel(db, temp_path, new_upload.id)
        else:
            stats = import_records_from_excel(db, temp_path, new_upload.id)
            
        stats["uploaded_file_id"] = new_upload.id
            
        from services.rate_generator import generate_rate_intelligence
        generate_rate_intelligence(db)
        
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return templates.TemplateResponse(request=request, name='import_excel.html', context={'request': request, 'username': username, 'must_change_password': request.state.must_change_password, 'stats': stats, 'error': None})
    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return templates.TemplateResponse(request=request, name='import_excel.html', context={'request': request, 'username': username, 'must_change_password': request.state.must_change_password, 'stats': None, 'error': f'Failed to import Excel: {str(e)}'})

@app.post('/admin/import/rollback/{file_id}')
def admin_import_rollback(request: Request, file_id: int, db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
        
    uploaded_file = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
    if not uploaded_file:
        return RedirectResponse('/admin/import?error=File+not+found', status_code=303)
        
    # Deleting the uploaded file will cascade delete records and dpr_records due to ON DELETE CASCADE
    # Wait, SQLAlchemy models have `ondelete="CASCADE"` configured now, but the actual tables were created without cascade.
    # Better to manually delete records to be safe.
    db.query(Record).filter(Record.uploaded_file_id == file_id).delete(synchronize_session=False)
    db.query(DPRRecord).filter(DPRRecord.uploaded_file_id == file_id).delete(synchronize_session=False)
    db.delete(uploaded_file)
    db.commit()
    
    # Regenerate Rate Intelligence
    from services.rate_generator import generate_rate_intelligence
    generate_rate_intelligence(db)
    
    return RedirectResponse('/admin/import?rollback=success', status_code=303)

@app.post('/admin/change-password')
def admin_change_password(request: Request, current_password: str=Form(...), new_password: str=Form(...), db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    user = db.query(User).filter(User.username == username).first()
    if not user or not bcrypt.checkpw(current_password.encode('utf-8'), user.password_hash.encode('utf-8')):
        return RedirectResponse('/admin?pwd_error=1', status_code=303)
    pwd_hash = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    user.password_hash = pwd_hash
    user.must_change_password = False
    db.commit()
    return RedirectResponse('/admin?pwd_success=1', status_code=303)

@app.get('/export')
def export_filtered_records(fitting_types: list[str] | None = Query(None), pps_no: str | None = Query(None), part_code: str | None = Query(None), filter_month: str | None = Query(None), filter_year: str | None = Query(None), db: Session=Depends(get_db)):
    query = db.query(Record)
    if fitting_types:
        clean_types = [clean_fitting_type(t) for t in fitting_types if t]
        if clean_types:
            query = query.filter(Record.fitting_type.in_(clean_types))
    if pps_no:
        query = query.filter(Record.pps_no.ilike(f'%{clean_pps_number(pps_no)}%'))
    if part_code:
        query = query.filter(Record.part_code.ilike(f'%{clean_part_code(part_code)}%'))
    f_month = int(filter_month) if filter_month and filter_month.isdigit() else None
    f_year = int(filter_year) if filter_year and filter_year.isdigit() else None
    if f_month:
        query = query.filter(extract('month', Record.date) == f_month)
    if f_year:
        query = query.filter(extract('year', Record.date) == f_year)
    records = query.all()
    data = []
    for r in records:
        data.append({'Date': r.date.strftime('%Y-%m-%d') if r.date else '', 'Shift': r.shift, 'Fitting Type': r.fitting_type, 'PPS Number': r.pps_no, 'Part Code': r.part_code, 'OD-01': r.od_01, 'OD-02': r.od_02, 'NOMS': r.noms, 'Produce Qty': r.produce_qty, 'Ok Qty': r.ok_qty, 'Rej Qty': r.rej_qty, 'Grit': r.grit, 'Machine/Method': r.machine_method, 'Operator Name': r.operator_name, 'Remarks': r.remarks, 'Rate': r.rate, 'Amount': r.amount, 'No of Loads': r.no_of_loads, 'Load Amount': r.load_amount, 'Total Amount': r.total_amount, 'Extra Rate': r.extra_rate})
    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Filtered Records')
    output.seek(0)
    filename = f"exported_records_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    headers = {'Content-Disposition': f'attachment; filename="{filename}"'}
    return StreamingResponse(output, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers=headers)
# ==========================================
# DPR ROUTES (For Book1 Data)
# ==========================================

@app.get('/dpr', response_class=HTMLResponse)
def search_dpr_records(request: Request, fitting_types: list[str] | None = Query(None), part_code: str | None = Query(None), operator_name: str | None = Query(None), filter_month: str | None = Query(None), filter_year: str | None = Query(None), sort_by: str=Query('date'), order: str=Query('desc'), page: int=Query(1), db: Session=Depends(get_db)):
    unique_types = [r[0] for r in db.query(DPRRecord.fitting_type).distinct().all() if r[0]]
    unique_types.sort()
    query = db.query(DPRRecord)
    if fitting_types:
        clean_types = [clean_fitting_type(t) for t in fitting_types if t]
        if clean_types:
            query = query.filter(DPRRecord.fitting_type.in_(clean_types))
    if part_code:
        query = query.filter(DPRRecord.part_code.ilike(f'%{clean_part_code(part_code)}%'))
    if operator_name:
        query = query.filter(DPRRecord.operator_name.ilike(f'%{operator_name.strip()}%'))
    f_month = int(filter_month) if filter_month and filter_month.isdigit() else None
    f_year = int(filter_year) if filter_year and filter_year.isdigit() else None
    if f_month:
        query = query.filter(extract('month', DPRRecord.date) == f_month)
    if f_year:
        query = query.filter(extract('year', DPRRecord.date) == f_year)
    col = getattr(DPRRecord, sort_by, DPRRecord.date)
    if order == 'asc':
        query = query.order_by(col.asc())
    else:
        query = query.order_by(col.desc())
    limit = 50
    offset = (page - 1) * limit
    total_records = query.count()
    records = query.offset(offset).limit(limit).all()
    total_pages = max(1, (total_records + limit - 1) // limit)
    return templates.TemplateResponse(request=request, name='dpr_search.html', context={'request': request, 'records': records, 'unique_types': unique_types, 'fitting_types': fitting_types or [], 'part_code': part_code or '', 'operator_name': operator_name or '', 'filter_month': f_month or '', 'filter_year': f_year or '', 'sort_by': sort_by, 'order': order, 'page': page, 'total_pages': total_pages, 'total_records': total_records, 'username': request.state.username, 'must_change_password': request.state.must_change_password})

@app.get('/dpr/records/{record_id}', response_class=HTMLResponse)
def dpr_record_details(request: Request, record_id: int, db: Session=Depends(get_db)):
    record = db.query(DPRRecord).filter(DPRRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail='Record not found')
    return templates.TemplateResponse(request=request, name='dpr_record_details.html', context={'request': request, 'record': record, 'username': request.state.username, 'must_change_password': request.state.must_change_password})

@app.get('/admin/dpr', response_class=HTMLResponse)
def admin_dpr_dashboard(request: Request, fitting_types: list[str] | None = Query(None), part_code: str | None = Query(None), operator_name: str | None = Query(None), filter_month: str | None = Query(None), filter_year: str | None = Query(None), sort_by: str=Query('date'), order: str=Query('desc'), page: int=Query(1), db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    unique_types = [r[0] for r in db.query(DPRRecord.fitting_type).distinct().all() if r[0]]
    unique_types.sort()
    query = db.query(DPRRecord)
    if fitting_types:
        clean_types = [clean_fitting_type(t) for t in fitting_types if t]
        if clean_types:
            query = query.filter(DPRRecord.fitting_type.in_(clean_types))
    if part_code:
        query = query.filter(DPRRecord.part_code.ilike(f'%{clean_part_code(part_code)}%'))
    if operator_name:
        query = query.filter(DPRRecord.operator_name.ilike(f'%{operator_name.strip()}%'))
    f_month = int(filter_month) if filter_month and filter_month.isdigit() else None
    f_year = int(filter_year) if filter_year and filter_year.isdigit() else None
    if f_month:
        query = query.filter(extract('month', DPRRecord.date) == f_month)
    if f_year:
        query = query.filter(extract('year', DPRRecord.date) == f_year)
    col = getattr(DPRRecord, sort_by, DPRRecord.date)
    if order == 'asc':
        query = query.order_by(col.asc())
    else:
        query = query.order_by(col.desc())
    limit = 50
    offset = (page - 1) * limit
    total_records = query.count()
    records = query.offset(offset).limit(limit).all()
    total_pages = max(1, (total_records + limit - 1) // limit)
    return templates.TemplateResponse(request=request, name='dpr_admin.html', context={'request': request, 'records': records, 'unique_types': unique_types, 'fitting_types': fitting_types or [], 'part_code': part_code or '', 'operator_name': operator_name or '', 'filter_month': f_month or '', 'filter_year': f_year or '', 'active_filters': bool(fitting_types or part_code or operator_name or f_month or f_year), 'sort_by': sort_by, 'order': order, 'page': page, 'total_pages': total_pages, 'total_records': total_records, 'username': username, 'must_change_password': request.state.must_change_password})

@app.post('/admin/dpr/delete/{record_id}')
def admin_dpr_delete_post(request: Request, record_id: int, db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    record = db.query(DPRRecord).filter(DPRRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail='Record not found')
    db.query(ProductionRateMaster).filter(ProductionRateMaster.source_record_id == record_id).update({"source_record_id": None})
    db.delete(record)
    db.commit()
    from services.rate_generator import generate_rate_intelligence
    generate_rate_intelligence(db)
    cleanup_orphaned_files(db)
    return RedirectResponse('/admin/dpr', status_code=303)

@app.post('/admin/dpr/delete-all')
def admin_dpr_delete_all(request: Request, fitting_types: list[str] | None = Query(None), part_code: str | None = Query(None), operator_name: str | None = Query(None), filter_month: str | None = Query(None), filter_year: str | None = Query(None), db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    query = db.query(DPRRecord)
    if fitting_types:
        clean_types = [clean_fitting_type(t) for t in fitting_types if t]
        if clean_types:
            query = query.filter(DPRRecord.fitting_type.in_(clean_types))
    if part_code:
        query = query.filter(DPRRecord.part_code.ilike(f'%{clean_part_code(part_code)}%'))
    if operator_name:
        query = query.filter(DPRRecord.operator_name.ilike(f'%{operator_name.strip()}%'))
    f_month = int(filter_month) if filter_month and filter_month.isdigit() else None
    f_year = int(filter_year) if filter_year and filter_year.isdigit() else None
    if f_month:
        query = query.filter(extract('month', DPRRecord.date) == f_month)
    if f_year:
        query = query.filter(extract('year', DPRRecord.date) == f_year)
    dpr_ids = query.with_entities(DPRRecord.id)
    db.query(ProductionRateMaster).filter(ProductionRateMaster.source_record_id.in_(dpr_ids)).update({"source_record_id": None}, synchronize_session=False)
    deleted_count = query.delete(synchronize_session=False)
    db.commit()
    from services.rate_generator import generate_rate_intelligence
    generate_rate_intelligence(db)
    cleanup_orphaned_files(db)
    return RedirectResponse('/admin/dpr?deleted_all=' + str(deleted_count), status_code=303)

@app.get('/dpr/export')
def export_dpr_records(fitting_types: list[str] | None = Query(None), part_code: str | None = Query(None), operator_name: str | None = Query(None), filter_month: str | None = Query(None), filter_year: str | None = Query(None), db: Session=Depends(get_db)):
    query = db.query(DPRRecord)
    if fitting_types:
        clean_types = [clean_fitting_type(t) for t in fitting_types if t]
        if clean_types:
            query = query.filter(DPRRecord.fitting_type.in_(clean_types))
    if part_code:
        query = query.filter(DPRRecord.part_code.ilike(f'%{clean_part_code(part_code)}%'))
    if operator_name:
        query = query.filter(DPRRecord.operator_name.ilike(f'%{operator_name.strip()}%'))
    f_month = int(filter_month) if filter_month and filter_month.isdigit() else None
    f_year = int(filter_year) if filter_year and filter_year.isdigit() else None
    if f_month:
        query = query.filter(extract('month', DPRRecord.date) == f_month)
    if f_year:
        query = query.filter(extract('year', DPRRecord.date) == f_year)
    records = query.all()
    data = []
    for r in records:
        data.append({'Date': r.date.strftime('%Y-%m-%d') if r.date else '', 'Shift': r.shift, 'Fitting Type': r.fitting_type, 'Part Code': r.part_code, 'OD-01': r.od_01, 'OD-02': r.od_02, 'NOMS': r.noms, 'Produce Qty': r.produce_qty, 'Ok Qty': r.ok_qty, 'Rej Qty': r.rej_qty, 'Grit': r.grit, 'Resource Code': r.resource_code, 'Process Name': r.process_name, 'Operator Name': r.operator_name, 'Efficiency': r.efficiency, 'Remarks': r.remarks, 'New PC Rate': r.new_pc_rate, 'Total New PC Rate': r.total_new_pc_rate, 'Safety PPE Cost/Pc': r.safety_ppe_cost_pc, 'Total Safety PPE Cost Deduction': r.total_safety_ppe_cost_deduction, 'Power Cut': r.power_cut, 'Other Work': r.other_work})
    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='DPR Records')
    output.seek(0)
    filename = f"exported_dpr_records_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    headers = {'Content-Disposition': f'attachment; filename="{filename}"'}
    return StreamingResponse(output, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers=headers)

@app.get('/admin/dpr/add', response_class=HTMLResponse)
def admin_dpr_add_get(request: Request, db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    unique_types = [r[0] for r in db.query(DPRRecord.fitting_type).distinct().all() if r[0]]
    unique_types.sort()
    return templates.TemplateResponse(request=request, name='dpr_admin_add.html', context={'request': request, 'username': username, 'must_change_password': request.state.must_change_password, 'duplicate_warning': False, 'form_data': {}, 'unique_types': unique_types})

@app.post('/admin/dpr/add')
def admin_dpr_add_post(request: Request, date_val: str=Form(...), shift_val: int=Form(1), fitting_val: str=Form(...), part_val: str=Form(...), od_01: str=Form(''), od_02: str=Form(''), noms: str=Form(''), produce_qty: int=Form(0), ok_qty: int=Form(0), rej_qty: int=Form(0), grit: str=Form(''), resource_code: str=Form(''), process_name: str=Form(''), operator_name: str=Form(''), efficiency: str=Form(''), remarks: str=Form(''), new_pc_rate: float=Form(0.0), total_new_pc_rate: float=Form(0.0), safety_ppe_cost_pc: float=Form(0.0), total_safety_ppe_cost_deduction: float=Form(0.0), power_cut: float=Form(0.0), other_work: float=Form(0.0), save_anyway: int=Form(0), db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    parsed_date = parse_date(date_val)
    fitting_type = clean_fitting_type(fitting_val)
    part_code = clean_part_code(part_val)
    form_data = {'date_val': date_val, 'shift_val': shift_val, 'fitting_val': fitting_val, 'part_val': part_val, 'od_01': od_01, 'od_02': od_02, 'noms': noms, 'produce_qty': produce_qty, 'ok_qty': ok_qty, 'rej_qty': rej_qty, 'grit': grit, 'resource_code': resource_code, 'process_name': process_name, 'operator_name': operator_name, 'efficiency': efficiency, 'remarks': remarks, 'new_pc_rate': new_pc_rate, 'total_new_pc_rate': total_new_pc_rate, 'safety_ppe_cost_pc': safety_ppe_cost_pc, 'total_safety_ppe_cost_deduction': total_safety_ppe_cost_deduction, 'power_cut': power_cut, 'other_work': other_work}
    unique_types = [r[0] for r in db.query(DPRRecord.fitting_type).distinct().all() if r[0]]
    unique_types.sort()
    if not parsed_date:
        return templates.TemplateResponse(request=request, name='dpr_admin_add.html', context={'request': request, 'username': username, 'must_change_password': request.state.must_change_password, 'error': 'Invalid date format. Use YYYY-MM-DD', 'duplicate_warning': False, 'form_data': form_data, 'unique_types': unique_types})
    if not save_anyway:
        existing_duplicate = db.query(DPRRecord).filter(DPRRecord.fitting_type == fitting_type, DPRRecord.part_code == part_code).first()
        if existing_duplicate:
            return templates.TemplateResponse(request=request, name='dpr_admin_add.html', context={'request': request, 'username': username, 'must_change_password': request.state.must_change_password, 'duplicate_warning': True, 'form_data': form_data, 'unique_types': unique_types})
    eff_parsed = to_float(efficiency, None)
    op_str = process_name if process_name else (resource_code if resource_code else operator_name)
    operation_type = normalize_operation_type(op_str)
    new_record = DPRRecord(date=parsed_date, shift=shift_val, fitting_type=fitting_type, part_code=part_code, od_01=to_float(od_01, None), od_02=to_float(od_02, None), noms=noms.strip() or None, produce_qty=produce_qty, ok_qty=ok_qty, rej_qty=rej_qty, grit=grit.strip() or None, resource_code=resource_code.strip() or None, process_name=process_name.strip() or None, operator_name=operator_name.strip() or None, operation_type=operation_type, efficiency=eff_parsed, remarks=remarks.strip() or None, new_pc_rate=new_pc_rate, total_new_pc_rate=total_new_pc_rate, safety_ppe_cost_pc=safety_ppe_cost_pc, total_safety_ppe_cost_deduction=total_safety_ppe_cost_deduction, power_cut=power_cut, other_work=other_work)
    db.add(new_record)
    db.commit()
    return RedirectResponse('/admin/dpr', status_code=303)

@app.get('/admin/dpr/edit/{record_id}', response_class=HTMLResponse)
def admin_dpr_edit_get(request: Request, record_id: int, db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    record = db.query(DPRRecord).filter(DPRRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail='Record not found')
    form_data = {'date_val': record.date.strftime('%Y-%m-%d') if record.date else '', 'shift_val': record.shift, 'fitting_val': record.fitting_type, 'part_val': record.part_code, 'od_01': record.od_01 or '', 'od_02': record.od_02 or '', 'noms': record.noms or '', 'produce_qty': record.produce_qty, 'ok_qty': record.ok_qty, 'rej_qty': record.rej_qty, 'grit': record.grit or '', 'resource_code': record.resource_code or '', 'process_name': record.process_name or '', 'operator_name': record.operator_name or '', 'efficiency': record.efficiency or '', 'remarks': record.remarks or '', 'new_pc_rate': record.new_pc_rate, 'total_new_pc_rate': record.total_new_pc_rate, 'safety_ppe_cost_pc': record.safety_ppe_cost_pc, 'total_safety_ppe_cost_deduction': record.total_safety_ppe_cost_deduction, 'power_cut': record.power_cut, 'other_work': record.other_work}
    unique_types = [r[0] for r in db.query(DPRRecord.fitting_type).distinct().all() if r[0]]
    unique_types.sort()
    return templates.TemplateResponse(request=request, name='dpr_admin_edit.html', context={'request': request, 'record_id': record_id, 'username': username, 'must_change_password': request.state.must_change_password, 'duplicate_warning': False, 'form_data': form_data, 'unique_types': unique_types})

@app.post('/admin/dpr/edit/{record_id}')
def admin_dpr_edit_post(request: Request, record_id: int, date_val: str=Form(...), shift_val: int=Form(1), fitting_val: str=Form(...), part_val: str=Form(...), od_01: str=Form(''), od_02: str=Form(''), noms: str=Form(''), produce_qty: int=Form(0), ok_qty: int=Form(0), rej_qty: int=Form(0), grit: str=Form(''), resource_code: str=Form(''), process_name: str=Form(''), operator_name: str=Form(''), efficiency: str=Form(''), remarks: str=Form(''), new_pc_rate: float=Form(0.0), total_new_pc_rate: float=Form(0.0), safety_ppe_cost_pc: float=Form(0.0), total_safety_ppe_cost_deduction: float=Form(0.0), power_cut: float=Form(0.0), other_work: float=Form(0.0), save_anyway: int=Form(0), db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    record = db.query(DPRRecord).filter(DPRRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail='Record not found')
    parsed_date = parse_date(date_val)
    fitting_type = clean_fitting_type(fitting_val)
    part_code = clean_part_code(part_val)
    form_data = {'date_val': date_val, 'shift_val': shift_val, 'fitting_val': fitting_val, 'part_val': part_val, 'od_01': od_01, 'od_02': od_02, 'noms': noms, 'produce_qty': produce_qty, 'ok_qty': ok_qty, 'rej_qty': rej_qty, 'grit': grit, 'resource_code': resource_code, 'process_name': process_name, 'operator_name': operator_name, 'efficiency': efficiency, 'remarks': remarks, 'new_pc_rate': new_pc_rate, 'total_new_pc_rate': total_new_pc_rate, 'safety_ppe_cost_pc': safety_ppe_cost_pc, 'total_safety_ppe_cost_deduction': total_safety_ppe_cost_deduction, 'power_cut': power_cut, 'other_work': other_work}
    unique_types = [r[0] for r in db.query(DPRRecord.fitting_type).distinct().all() if r[0]]
    unique_types.sort()
    if not parsed_date:
        return templates.TemplateResponse(request=request, name='dpr_admin_edit.html', context={'request': request, 'record_id': record_id, 'username': username, 'must_change_password': request.state.must_change_password, 'error': 'Invalid date format. Use YYYY-MM-DD', 'duplicate_warning': False, 'form_data': form_data, 'unique_types': unique_types})
    if not save_anyway:
        existing_duplicate = db.query(DPRRecord).filter(DPRRecord.fitting_type == fitting_type, DPRRecord.part_code == part_code, DPRRecord.id != record_id).first()
        if existing_duplicate:
            return templates.TemplateResponse(request=request, name='dpr_admin_edit.html', context={'request': request, 'record_id': record_id, 'username': username, 'must_change_password': request.state.must_change_password, 'duplicate_warning': True, 'form_data': form_data, 'unique_types': unique_types})
    
    record.date = parsed_date
    record.shift = shift_val
    record.fitting_type = fitting_type
    record.part_code = part_code
    record.od_01 = to_float(od_01, None)
    record.od_02 = to_float(od_02, None)
    record.noms = noms.strip() or None
    record.produce_qty = produce_qty
    record.ok_qty = ok_qty
    record.rej_qty = rej_qty
    record.grit = grit.strip() or None
    record.resource_code = resource_code.strip() or None
    record.process_name = process_name.strip() or None
    record.operator_name = operator_name.strip() or None
    op_str = process_name if process_name else (resource_code if resource_code else operator_name)
    record.operation_type = normalize_operation_type(op_str)
    record.efficiency = to_float(efficiency, None)
    record.remarks = remarks.strip() or None
    record.new_pc_rate = new_pc_rate
    record.total_new_pc_rate = total_new_pc_rate
    record.safety_ppe_cost_pc = safety_ppe_cost_pc
    record.total_safety_ppe_cost_deduction = total_safety_ppe_cost_deduction
    record.power_cut = power_cut
    record.other_work = other_work
    db.commit()
    return RedirectResponse('/admin/dpr', status_code=303)


# ==========================================
# ANALYTICS ROUTES
# ==========================================

from fastapi.responses import JSONResponse

@app.get('/analytics', response_class=HTMLResponse)
def analytics_dashboard(request: Request, db: Session = Depends(get_db)):
    if request.state.username != 'admin':
        return RedirectResponse('/', status_code=303)
    return templates.TemplateResponse(request=request, name='analytics.html', context={'request': request, 'username': request.state.username, 'must_change_password': request.state.must_change_password})

@app.get('/api/analytics/data')
def analytics_data(request: Request, start_date: str | None = Query(None), end_date: str | None = Query(None), db: Session = Depends(get_db)):
    if request.state.username != 'admin':
        return JSONResponse({'error': 'Unauthorized'}, status_code=403)
        
    record_query = db.query(Record)
    dpr_query = db.query(DPRRecord)
    
    if start_date:
        parsed_start = parse_date(start_date)
        if parsed_start:
            record_query = record_query.filter(Record.date >= parsed_start)
            dpr_query = dpr_query.filter(DPRRecord.date >= parsed_start)
            
    if end_date:
        parsed_end = parse_date(end_date)
        if parsed_end:
            record_query = record_query.filter(Record.date <= parsed_end)
            dpr_query = dpr_query.filter(DPRRecord.date <= parsed_end)
            
    # Fetch Standard Records Data
    records = record_query.all()
    dpr_records = dpr_query.all()
    
    # Aggregate over time (by YYYY-MM)
    time_series = {}
    type_distribution = {}
    
    total_produce = 0
    total_ok = 0
    total_rej = 0
    total_revenue = 0.0
    
    total_ppe_cost = 0.0
    total_downtime = 0.0
    
    for r in records:
        if not r.date:
            continue
        month_key = r.date.strftime('%Y-%m')
        if month_key not in time_series:
            time_series[month_key] = {'produce_qty': 0, 'ok_qty': 0, 'rej_qty': 0, 'total_amount': 0.0}
            
        time_series[month_key]['produce_qty'] += r.produce_qty
        time_series[month_key]['ok_qty'] += r.ok_qty
        time_series[month_key]['rej_qty'] += r.rej_qty
        time_series[month_key]['total_amount'] += r.total_amount
        
        ft = r.fitting_type or 'Unknown'
        if ft not in type_distribution:
            type_distribution[ft] = 0
        type_distribution[ft] += r.produce_qty
        
        total_produce += r.produce_qty
        total_ok += r.ok_qty
        total_rej += r.rej_qty
        total_revenue += r.total_amount
        
    for d in dpr_records:
        total_ppe_cost += d.total_safety_ppe_cost_deduction
        total_downtime += (d.power_cut + d.other_work)

    # Sort time series chronologically
    sorted_months = sorted(time_series.keys())
    
    labels = sorted_months
    produce_data = [time_series[m]['produce_qty'] for m in sorted_months]
    ok_data = [time_series[m]['ok_qty'] for m in sorted_months]
    rej_data = [time_series[m]['rej_qty'] for m in sorted_months]
    revenue_data = [time_series[m]['total_amount'] for m in sorted_months]
    
    # Top 10 fitting types for pie chart
    top_types = sorted(type_distribution.items(), key=lambda x: x[1], reverse=True)[:10]
    pie_labels = [x[0] for x in top_types]
    pie_data = [x[1] for x in top_types]
    
    return JSONResponse({
        'time_series': {
            'labels': labels,
            'produce_qty': produce_data,
            'ok_qty': ok_data,
            'rej_qty': rej_data,
            'revenue': revenue_data
        },
        'distribution': {
            'labels': pie_labels,
            'data': pie_data
        },
        'kpis': {
            'total_produce': total_produce,
            'total_ok': total_ok,
            'total_rej': total_rej,
            'total_revenue': total_revenue,
            'total_ppe_cost': total_ppe_cost,
            'total_downtime': total_downtime,
            'average_rejection_rate': (total_rej / total_produce * 100) if total_produce > 0 else 0
        }
    })

