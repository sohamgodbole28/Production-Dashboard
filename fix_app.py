import sys

with open('app.py', 'r') as f:
    content = f.read()

# Fix types in function definitions
content = content.replace('filter_month: int=Query(None), filter_year: int=Query(None)', 'filter_month: str=Query(None), filter_year: str=Query(None)')

# Fix the filter logic
old_block = '''    if filter_month:
        query = query.filter(extract('month', Record.date) == filter_month)
    if filter_year:
        query = query.filter(extract('year', Record.date) == filter_year)'''
new_block = '''    f_month = int(filter_month) if filter_month and filter_month.isdigit() else None
    f_year = int(filter_year) if filter_year and filter_year.isdigit() else None
    if f_month:
        query = query.filter(extract('month', Record.date) == f_month)
    if f_year:
        query = query.filter(extract('year', Record.date) == f_year)'''

content = content.replace(old_block, new_block)

old_dpr_block = '''    if filter_month:
        query = query.filter(extract('month', DPRRecord.date) == filter_month)
    if filter_year:
        query = query.filter(extract('year', DPRRecord.date) == filter_year)'''
new_dpr_block = '''    f_month = int(filter_month) if filter_month and filter_month.isdigit() else None
    f_year = int(filter_year) if filter_year and filter_year.isdigit() else None
    if f_month:
        query = query.filter(extract('month', DPRRecord.date) == f_month)
    if f_year:
        query = query.filter(extract('year', DPRRecord.date) == f_year)'''

content = content.replace(old_dpr_block, new_dpr_block)

# Replace filter_month or '' with f_month or '' in template context
content = content.replace("'filter_month': filter_month or '', 'filter_year': filter_year or ''", "'filter_month': f_month or '', 'filter_year': f_year or ''")

with open('app.py', 'w') as f:
    f.write(content)
print('Replaced content in app.py')
