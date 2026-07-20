from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from core.models import Expense
from collections import defaultdict
from datetime import date

reporting_bp = Blueprint('reporting', __name__, url_prefix='/reporting')

@reporting_bp.route('/')
@login_required
def index():
    today = date.today()
    expenses = Expense.query.filter_by(user_id=current_user.id).all()
    monthly = defaultdict(float); cat_monthly = defaultdict(lambda:defaultdict(float))
    for e in expenses:
        if e.date:
            m=e.date.strftime('%Y-%m')
            monthly[m]+=e.amount
            cat_monthly[m][e.category]+=e.amount
    monthly = dict(sorted(monthly.items()))
    top_cats = defaultdict(float)
    for e in expenses: top_cats[e.category]+=e.amount
    top_cats = sorted(top_cats.items(),key=lambda x:x[1],reverse=True)
    insights = []
    vals = list(monthly.values())
    if len(vals)>=2:
        change = ((vals[-1]-vals[-2])/vals[-2]*100) if vals[-2] else 0
        if change>20: insights.append({'type':'warning','msg':f'Spending increased by {change:.1f}% vs last month!'})
        elif change<-20: insights.append({'type':'success','msg':f'Spending decreased by {abs(change):.1f}% vs last month!'})
    return render_template('modules/reporting.html',
        monthly=monthly, top_cats=top_cats, insights=insights,
        total=sum(e.amount for e in expenses), count=len(expenses))
