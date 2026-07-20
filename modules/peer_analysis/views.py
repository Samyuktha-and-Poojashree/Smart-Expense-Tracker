from flask import Blueprint, render_template
from flask_login import login_required, current_user
from core.models import Expense
from config import db
from collections import defaultdict

peer_bp = Blueprint('peer', __name__, url_prefix='/peer-analysis')

# Simulated anonymous peer averages (₹/month)
PEER_AVERAGES = {'Food':2600,'Transport':1200,'Education':3500,'Entertainment':800,
                 'Utilities':1500,'Healthcare':600,'Shopping':1800,'Other':500}

@peer_bp.route('/')
@login_required
def index():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()
    months = set()
    cat_total = defaultdict(float)
    for e in expenses:
        if e.date: months.add((e.date.year,e.date.month)); cat_total[e.category]+=e.amount
    num_months = max(len(months),1)
    user_monthly = {c: round(t/num_months,2) for c,t in cat_total.items()}
    analysis = []
    for cat, peer_avg in PEER_AVERAGES.items():
        user_avg = user_monthly.get(cat,0)
        diff = user_avg - peer_avg
        pct = round((diff/peer_avg)*100,1) if peer_avg else 0
        if pct > 15: status,label = 'danger','Above Average'
        elif pct < -15: status,label = 'info','Below Average'
        else: status,label = 'success','Normal'
        analysis.append({'category':cat,'user_avg':user_avg,'peer_avg':peer_avg,
                         'diff':diff,'pct':pct,'status':status,'label':label})
    return render_template('modules/peer_analysis.html', analysis=analysis, num_months=num_months)
