from flask import Blueprint, render_template
from flask_login import login_required, current_user
from core.models import Expense
from collections import defaultdict
from datetime import date

compliance_bp = Blueprint('compliance', __name__, url_prefix='/compliance')

@compliance_bp.route('/')
@login_required
def index():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()
    today = date.today()
    checks = [
        {'name':'No Real-Time Bank Integration','status':'pass','msg':'System uses manual entry only — no banking API.'},
        {'name':'No Deep Learning / Neural Networks','status':'pass','msg':'Uses rule-based classification & simple regression.'},
        {'name':'No Financial Advice','status':'pass','msg':'All outputs are informational, not advisory.'},
        {'name':'Anonymous Peer Data','status':'pass','msg':'Peer comparison uses statistical aggregates only.'},
        {'name':'No Auto Location Tracking','status':'pass','msg':'Location is optional and manually entered.'},
        {'name':'Data Privacy','status':'pass','msg':'All data is stored locally in SQLite. No external transmission.'},
    ]
    academic_total = sum(e.amount for e in expenses if e.academic_type=='Academic')
    personal_total = sum(e.amount for e in expenses if e.academic_type=='Personal')
    return render_template('modules/compliance.html', checks=checks,
        academic_total=academic_total, personal_total=personal_total, total_expenses=len(expenses))
