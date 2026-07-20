from flask import Blueprint, render_template, request, redirect, url_for, jsonify
from flask_login import login_required, current_user
from core.models import Expense, Budget
from config import db
from datetime import date
from collections import defaultdict

budget_bp = Blueprint('budget', __name__, url_prefix='/budget')
CATEGORIES = ['Food','Transport','Education','Entertainment','Utilities','Healthcare','Shopping','Other']

@budget_bp.route('/', methods=['GET','POST'])
@login_required
def index():
    today = date.today()
    if request.method == 'POST':
        cat = request.form.get('category')
        lim = float(request.form.get('limit',0))
        existing = Budget.query.filter_by(user_id=current_user.id,category=cat,month=today.month,year=today.year).first()
        if existing: existing.monthly_limit = lim
        else: db.session.add(Budget(user_id=current_user.id,category=cat,monthly_limit=lim,month=today.month,year=today.year))
        db.session.commit()
        return redirect(url_for('budget.index'))

    budgets = Budget.query.filter_by(user_id=current_user.id,month=today.month,year=today.year).all()
    expenses = Expense.query.filter_by(user_id=current_user.id).all()
    spent = defaultdict(float)
    for e in expenses:
        if e.date and e.date.month==today.month and e.date.year==today.year:
            spent[e.category]+=e.amount
    budget_status = []
    for b in budgets:
        s=spent.get(b.category,0)
        pct = min(int(s/b.monthly_limit*100),100) if b.monthly_limit>0 else 0
        status = 'danger' if pct>=90 else 'warning' if pct>=70 else 'success'
        budget_status.append({'budget':b,'spent':s,'pct':pct,'status':status,'remaining':b.monthly_limit-s})
    return render_template('modules/budget_monitoring.html',
        budget_status=budget_status, categories=CATEGORIES, today=today)
