
# ==========================================
# DPR ROUTES (For Book1 Data)
# ==========================================

@app.get('/dpr', response_class=HTMLResponse)
def search_dpr_records(request: Request, fitting_types: list[str]=Query(None), part_code: str=Query(None), sort_by: str=Query('date'), order: str=Query('desc'), page: int=Query(1), db: Session=Depends(get_db)):
    unique_types = [r[0] for r in db.query(DPRRecord.fitting_type).distinct().all() if r[0]]
    unique_types.sort()
    query = db.query(DPRRecord)
    if fitting_types:
        clean_types = [clean_fitting_type(t) for t in fitting_types if t]
        if clean_types:
            query = query.filter(DPRRecord.fitting_type.in_(clean_types))
    if part_code:
        query = query.filter(DPRRecord.part_code.ilike(f'%{clean_part_code(part_code)}%'))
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
    return templates.TemplateResponse(request=request, name='dpr_search.html', context={'request': request, 'records': records, 'unique_types': unique_types, 'fitting_types': fitting_types or [], 'part_code': part_code or '', 'sort_by': sort_by, 'order': order, 'page': page, 'total_pages': total_pages, 'total_records': total_records, 'username': request.state.username, 'must_change_password': request.state.must_change_password})

@app.get('/admin/dpr', response_class=HTMLResponse)
def admin_dpr_dashboard(request: Request, fitting_types: list[str]=Query(None), part_code: str=Query(None), sort_by: str=Query('date'), order: str=Query('desc'), page: int=Query(1), db: Session=Depends(get_db)):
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
    return templates.TemplateResponse(request=request, name='dpr_admin.html', context={'request': request, 'records': records, 'unique_types': unique_types, 'fitting_types': fitting_types or [], 'part_code': part_code or '', 'sort_by': sort_by, 'order': order, 'page': page, 'total_pages': total_pages, 'total_records': total_records, 'username': username, 'must_change_password': request.state.must_change_password})

@app.post('/admin/dpr/delete/{record_id}')
def admin_dpr_delete_post(request: Request, record_id: int, db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    record = db.query(DPRRecord).filter(DPRRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail='Record not found')
    db.delete(record)
    db.commit()
    return RedirectResponse('/admin/dpr', status_code=303)

@app.post('/admin/dpr/delete-all')
def admin_dpr_delete_all(request: Request, db: Session=Depends(get_db)):
    username = get_current_username(request)
    if not username:
        return RedirectResponse('/login', status_code=303)
    deleted_count = db.query(DPRRecord).delete()
    db.commit()
    return RedirectResponse('/admin/dpr?deleted_all=' + str(deleted_count), status_code=303)

@app.get('/dpr/export')
def export_dpr_records(fitting_types: list[str]=Query(None), part_code: str=Query(None), db: Session=Depends(get_db)):
    query = db.query(DPRRecord)
    if fitting_types:
        clean_types = [clean_fitting_type(t) for t in fitting_types if t]
        if clean_types:
            query = query.filter(DPRRecord.fitting_type.in_(clean_types))
    if part_code:
        query = query.filter(DPRRecord.part_code.ilike(f'%{clean_part_code(part_code)}%'))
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
