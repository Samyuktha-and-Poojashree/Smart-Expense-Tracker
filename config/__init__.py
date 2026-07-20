from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
import os

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

def create_app():
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    app = Flask(__name__,
                template_folder=os.path.join(base,'frontend','templates'),
                static_folder=os.path.join(base,'frontend','static'))
    app.config['SECRET_KEY'] = 'smart-expense-2024-secret'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///'+os.path.join(base,'smart_expense.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['WTF_CSRF_ENABLED'] = True

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    # Redirect unauthenticated users to the public home, not the login page
    login_manager.login_view = 'accounts.login'

    with app.app_context():
        from accounts.views import accounts_bp
        from core.views import core_bp
        from modules.expense_management.views import expense_bp
        from modules.categorization.views import category_bp
        from modules.history_summary.views import history_bp
        from modules.budget_monitoring.views import budget_bp
        from modules.prediction_engine.views import prediction_bp
        from modules.peer_analysis.views import peer_bp
        from modules.geo_analysis.views import geo_bp
        from modules.academic_classification.views import academic_bp
        from modules.explainable_ai.views import xai_bp
        from modules.reporting.views import reporting_bp
        from modules.cold_start.views import cold_start_bp
        from modules.compliance.views import compliance_bp
        from modules.ml_results.views import ml_results_bp
        from modules.mlflow_experiments.views import mlflow_exp_bp

        # Exempt the mlflow blueprint from CSRF (public JSON API + password-gated UI)
        csrf.exempt(mlflow_exp_bp)

        for bp in [accounts_bp, core_bp, expense_bp, category_bp, history_bp,
                   budget_bp, prediction_bp, peer_bp, geo_bp, academic_bp,
                   xai_bp, reporting_bp, cold_start_bp, compliance_bp,
                   ml_results_bp, mlflow_exp_bp]:
            app.register_blueprint(bp)

        db.create_all()
        from database.seeds import seed_data
        seed_data(app)
        register_context_processors(app)
    return app


def register_context_processors(app):
    from datetime import datetime
    @app.context_processor
    def inject_now():
        return {'now': datetime.utcnow()}
