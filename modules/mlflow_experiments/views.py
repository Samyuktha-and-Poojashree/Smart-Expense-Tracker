from flask import Blueprint, render_template, jsonify, redirect, url_for
from flask_login import login_required, current_user
from core.models import Expense
from accounts.models import User

mlflow_exp_bp = Blueprint('mlflow_exp', __name__, url_prefix='/mlflow')


@mlflow_exp_bp.route('/')
def index():
    """
    MLflow results page — accessible from the public home page after
    password check (handled client-side). If the user is logged in we
    can also show their own expense count; otherwise show 0.
    """
    if current_user.is_authenticated:
        expense_count = Expense.query.filter_by(user_id=current_user.id).count()
    else:
        expense_count = Expense.query.count()   # total in system for display
    return render_template('modules/mlflow_experiments.html',
                           expense_count=expense_count,
                           last_result=None)


@mlflow_exp_bp.route('/run_experiment', methods=['POST'])
def run_experiment():
    """
    POST /mlflow/run_experiment — AJAX JSON endpoint.
    Uses all DB data so app-level stats are real.
    No login required (page is password-gated client-side).
    """
    from modules.mlflow_experiments.runner import run_experiments
    try:
        all_users    = User.query.all()
        all_expenses = Expense.query.all()
    except Exception as exc:
        return jsonify({"error": str(exc), "runs": [], "app_stats": {}})

    result = run_experiments(all_users, all_expenses)
    return jsonify(result)


@mlflow_exp_bp.route('/status')
def status():
    try:
        import mlflow   # noqa
        mlflow_ok = True
    except ImportError:
        mlflow_ok = False
    try:
        import sklearn  # noqa
        sklearn_ok = True
    except ImportError:
        sklearn_ok = False
    return jsonify({"mlflow": mlflow_ok, "sklearn": sklearn_ok})
