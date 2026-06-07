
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
    new_record = DPRRecord(date=parsed_date, shift=shift_val, fitting_type=fitting_type, part_code=part_code, od_01=to_float(od_01, None), od_02=to_float(od_02, None), noms=noms.strip() or None, produce_qty=produce_qty, ok_qty=ok_qty, rej_qty=rej_qty, grit=grit.strip() or None, resource_code=resource_code.strip() or None, process_name=process_name.strip() or None, operator_name=operator_name.strip() or None, efficiency=eff_parsed, remarks=remarks.strip() or None, new_pc_rate=new_pc_rate, total_new_pc_rate=total_new_pc_rate, safety_ppe_cost_pc=safety_ppe_cost_pc, total_safety_ppe_cost_deduction=total_safety_ppe_cost_deduction, power_cut=power_cut, other_work=other_work)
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
