from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import login_required, current_user
from core.models import Expense
from config import db
from collections import defaultdict

academic_bp = Blueprint('academic', __name__, url_prefix='/academic')

ACADEMIC_KEYWORDS = ['book','course','tuition','fee','college','exam','study','library',
                     'stationery','pen','notebook','class','lecture','lab','hostel',
                     'university','assignment','project','printing','xerox','coaching']

def classify_academic(desc, category):
    desc_lower = desc.lower()
    if any(k in desc_lower for k in ACADEMIC_KEYWORDS) or category=='Education':
        return 'Academic'
    return 'Personal'

@academic_bp.route('/', methods=['GET','POST'])
@login_required
def index():
    if request.method=='POST':
        expenses = Expense.query.filter_by(user_id=current_user.id).all()
        for e in expenses:
            e.academic_type = classify_academic(e.description, e.category)
        db.session.commit()
        return redirect(url_for('academic.index'))
    expenses = Expense.query.filter_by(user_id=current_user.id).all()
    summary = defaultdict(float)
    for e in expenses: summary[e.academic_type]+=e.amount
    return render_template('modules/academic_classification.html',
        expenses=expenses, summary=dict(summary))
