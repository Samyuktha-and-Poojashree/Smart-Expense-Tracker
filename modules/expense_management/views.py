from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from flask_login import login_required, current_user
from core.models import Expense
from config import db
from datetime import datetime, date

expense_bp = Blueprint('expense', __name__, url_prefix='/expenses')

CATEGORIES = ['Food','Transport','Education','Entertainment','Utilities','Healthcare','Shopping','Other']

@expense_bp.route('/', methods=['GET','POST'])
@login_required
def index():
    if request.method == 'POST':
        amt = float(request.form.get('amount',0))
        desc = request.form.get('description','').strip()
        cat = request.form.get('category','Other')
        loc = request.form.get('location','').strip()
        notes = request.form.get('notes','').strip()
        dt_str = request.form.get('date', date.today().strftime('%Y-%m-%d'))
        try: dt = datetime.strptime(dt_str,'%Y-%m-%d').date()
        except: dt = date.today()
        academic = 'Academic' if cat=='Education' else 'Personal'
        e = Expense(user_id=current_user.id,amount=amt,description=desc,
                    category=cat,location=loc,notes=notes,date=dt,academic_type=academic)
        db.session.add(e); db.session.commit()
        return redirect(url_for('expense.index'))
    expenses = Expense.query.filter_by(user_id=current_user.id).order_by(Expense.date.desc()).all()
    return render_template('modules/expense_management.html', expenses=expenses, categories=CATEGORIES)

@expense_bp.route('/delete/<int:eid>', methods=['POST'])
@login_required
def delete(eid):
    e = Expense.query.filter_by(id=eid,user_id=current_user.id).first()
    if e: db.session.delete(e); db.session.commit()
    return redirect(url_for('expense.index'))

@expense_bp.route('/api/list')
@login_required
def api_list():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()
    return jsonify([e.to_dict() for e in expenses])
