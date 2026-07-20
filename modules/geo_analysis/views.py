from flask import Blueprint, render_template
from flask_login import login_required, current_user
from core.models import Expense
from collections import defaultdict

geo_bp = Blueprint('geo', __name__, url_prefix='/geo-analysis')

@geo_bp.route('/')
@login_required
def index():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()
    loc_data = defaultdict(lambda:{'count':0,'total':0.0,'expenses':[]})
    for e in expenses:
        loc = e.location.strip() if e.location else 'Unknown'
        if not loc: loc = 'Unknown'
        loc_data[loc]['count']+=1
        loc_data[loc]['total']+=e.amount
        loc_data[loc]['expenses'].append(e.description)
    hotspots = []
    for loc,d in loc_data.items():
        status = 'danger' if d['count']>=10 or d['total']>=3000 else 'warning' if d['count']>=5 or d['total']>=1500 else 'success'
        hotspots.append({'location':loc,'count':d['count'],'total':round(d['total'],2),'status':status,'label':'Hotspot' if status=='danger' else 'Moderate' if status=='warning' else 'Low'})
    hotspots.sort(key=lambda x:x['total'],reverse=True)
    return render_template('modules/geo_analysis.html', hotspots=hotspots)
