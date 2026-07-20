from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from core.models import Expense
from collections import defaultdict
from datetime import date, timedelta
import statistics

prediction_bp = Blueprint('prediction', __name__, url_prefix='/prediction')

def predict_future(expenses, months_ahead=[1,3,6]):
    cat_monthly = defaultdict(lambda: defaultdict(float))
    for e in expenses:
        if e.date:
            key = (e.date.year, e.date.month)
            cat_monthly[e.category][key] += e.amount
    predictions = {}
    for cat, monthly_data in cat_monthly.items():
        vals = list(monthly_data.values())
        if len(vals) >= 2:
            avg = sum(vals)/len(vals)
            trend = (vals[-1]-vals[0])/(len(vals)-1) if len(vals)>1 else 0
        elif len(vals)==1:
            avg = vals[0]; trend = 0
        else:
            continue
        predictions[cat] = {m: round(avg + trend*m, 2) for m in months_ahead}
    return predictions

@prediction_bp.route('/')
@login_required
def index():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()
    predictions = predict_future(expenses)
    total_pred = {m: round(sum(p[m] for p in predictions.values()),2) for m in [1,3,6]}
    return render_template('modules/prediction_engine.html',
        predictions=predictions, total_pred=total_pred, expense_count=len(expenses))
