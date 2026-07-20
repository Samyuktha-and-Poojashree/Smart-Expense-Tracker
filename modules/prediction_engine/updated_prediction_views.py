from flask import Blueprint, render_template
from flask_login import login_required, current_user
from core.models import Expense
from ml_models.model_manager import ml

prediction_bp = Blueprint('prediction', __name__, url_prefix='/prediction')

@prediction_bp.route('/')
@login_required
def index():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()

    # Use ML forecaster (falls back to weighted avg if not enough data)
    forecast_summary = ml.forecast_summary(expenses)
    raw = ml.forecast(expenses)
    total_pred = raw.get('_total', {1: 0, 3: 0, 6: 0})

    # User spending profile / cluster
    profile = ml.get_user_profile(expenses)

    return render_template('modules/prediction_engine.html',
        predictions=forecast_summary,
        total_pred=total_pred,
        profile=profile,
        expense_count=len(expenses),
        ml_status=ml.status()
    )
