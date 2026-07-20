from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from core.models import Expense, Budget
from datetime import date
from collections import defaultdict

core_bp = Blueprint('core', __name__)

@core_bp.route('/')
def index():
    """Public landing page with sample dashboard. Logged-in users go straight to dashboard."""
    if current_user.is_authenticated:
        return redirect(url_for('core.dashboard'))
    return render_template('public_home.html')

@core_bp.route('/dashboard')
@login_required
def dashboard():
    today = date.today()
    expenses = Expense.query.filter_by(user_id=current_user.id).all()

    monthly = [e for e in expenses if e.date and e.date.month == today.month and e.date.year == today.year]
    total_monthly = sum(e.amount for e in monthly)

    cat_data = {}
    for e in expenses:
        cat_data[e.category] = cat_data.get(e.category, 0) + e.amount

    monthly_spent = defaultdict(float)
    for e in monthly:
        monthly_spent[e.category] += e.amount

    recent = sorted(expenses, key=lambda x: x.created_at, reverse=True)[:6]

    budgets = Budget.query.filter_by(
        user_id=current_user.id,
        month=today.month,
        year=today.year
    ).all()

    return render_template('dashboard/main_dashboard.html',
        total_monthly=total_monthly,
        total_all=sum(e.amount for e in expenses),
        count=len(expenses),
        cat_data=cat_data,
        monthly_spent=dict(monthly_spent),
        recent=recent,
        budgets=budgets,
        today=today,
        monthly_count=len(monthly)
    )
