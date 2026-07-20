from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import login_required, current_user
from core.models import Expense
from config import db
from datetime import date

cold_start_bp = Blueprint('cold_start', __name__, url_prefix='/cold-start')

TEMPLATES = [
    {'name':'Student Budget','expenses':[('Canteen Lunch',120,'Food'),('Bus Pass Recharge',500,'Transport'),
     ('Course Books',800,'Education'),('Mobile Recharge',299,'Utilities'),('Movie OTT',199,'Entertainment')]},
    {'name':'Working Professional','expenses':[('Lunch',200,'Food'),('Cab to Office',350,'Transport'),
     ('Gym Membership',1200,'Healthcare'),('Electricity Bill',1500,'Utilities'),('Weekend Dinner',800,'Food')]},
]

@cold_start_bp.route('/', methods=['GET','POST'])
@login_required
def index():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()
    has_data = len(expenses) > 0
    if request.method=='POST':
        tpl_idx = int(request.form.get('template',0))
        tpl = TEMPLATES[tpl_idx]
        for desc,amt,cat in tpl['expenses']:
            db.session.add(Expense(user_id=current_user.id,amount=amt,description=desc,
                                   category=cat,date=date.today(),academic_type='Personal' if cat!='Education' else 'Academic'))
        db.session.commit()
        return redirect(url_for('core.dashboard'))
    return render_template('modules/cold_start.html', templates=TEMPLATES, has_data=has_data)
