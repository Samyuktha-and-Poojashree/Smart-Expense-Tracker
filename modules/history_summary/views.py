from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from core.models import Expense
from collections import defaultdict
from datetime import date

history_bp = Blueprint('history', __name__, url_prefix='/history')

@history_bp.route('/')
@login_required
def index():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()
    monthly = defaultdict(float)
    weekly = defaultdict(float)
    cat_summary = defaultdict(float)
    for e in expenses:
        if e.date:
            key = e.date.strftime('%Y-%m')
            monthly[key] += e.amount
            cat_summary[e.category] += e.amount
    monthly = dict(sorted(monthly.items()))
    return render_template('modules/history_summary.html',
        monthly=monthly, cat_summary=dict(cat_summary), total=sum(e.amount for e in expenses), count=len(expenses))
