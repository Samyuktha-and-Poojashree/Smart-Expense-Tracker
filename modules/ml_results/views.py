from flask import Blueprint, render_template
from flask_login import login_required

ml_results_bp = Blueprint('ml_results', __name__, url_prefix='/ml-results')

@ml_results_bp.route('/')
@login_required
def index():
    # Experiment 7 – MLFlow data
    exp7_runs = [
        {
            'name': 'NaiveBayes_Baseline',
            'model': 'MultinomialNB',
            'max_features': 3000,
            'ngram': '(1,1)',
            'sublinear_tf': False,
            'C_alpha': 'alpha=1.0',
            'accuracy': 0.9844,
            'f1_weighted': 0.9843,
            'is_best': False,
        },
        {
            'name': 'LogisticRegression_Bigram',
            'model': 'Logistic Regression',
            'max_features': 5000,
            'ngram': '(1,2)',
            'sublinear_tf': False,
            'C_alpha': 'C=1.0',
            'accuracy': 1.0000,
            'f1_weighted': 1.0000,
            'is_best': False,
        },
        {
            'name': 'LinearSVC_SublinearTF',
            'model': 'Linear SVC',
            'max_features': 5000,
            'ngram': '(1,2)',
            'sublinear_tf': True,
            'C_alpha': 'C=0.5',
            'accuracy': 1.0000,
            'f1_weighted': 1.0000,
            'is_best': False,
        },
        {
            'name': 'LogisticRegression_Tuned',
            'model': 'Logistic Regression',
            'max_features': 8000,
            'ngram': '(1,3)',
            'sublinear_tf': True,
            'C_alpha': 'C=5.0',
            'accuracy': 1.0000,
            'f1_weighted': 1.0000,
            'is_best': True,
        },
    ]

    exp7_categories = ['Food', 'Transport', 'Education', 'Entertainment',
                       'Healthcare', 'Utilities', 'Shopping', 'Other']
    exp7_naive_f1   = [1.00, 0.94, 1.00, 0.93, 1.00, 1.00, 1.00, 1.00]
    exp7_best_f1    = [1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00]

    # Experiment 8 – Optuna data
    exp8_trials = [
        {'trial': 0,  'name': 'Baseline',          'C': 1.0,   'ngram': '(1,1)', 'max_feat': 5000, 'sublinear': False, 'cv_acc': 0.9531},
        {'trial': 1,  'name': 'Trial_001',          'C': 0.08,  'ngram': '(1,1)', 'max_feat': 1500, 'sublinear': False, 'cv_acc': 0.9297},
        {'trial': 5,  'name': 'Trial_005',          'C': 2.1,   'ngram': '(1,2)', 'max_feat': 3000, 'sublinear': False, 'cv_acc': 0.9648},
        {'trial': 15, 'name': 'Trial_015',          'C': 8.4,   'ngram': '(1,2)', 'max_feat': 5500, 'sublinear': True,  'cv_acc': 0.9844},
        {'trial': 28, 'name': 'Trial_028',          'C': 15.3,  'ngram': '(1,2)', 'max_feat': 7000, 'sublinear': True,  'cv_acc': 0.9961},
        {'trial': 42, 'name': 'Trial_042 ★ Best',  'C': 22.7,  'ngram': '(1,3)', 'max_feat': 8500, 'sublinear': True,  'cv_acc': 1.0000},
        {'trial': 50, 'name': 'Best_Final',         'C': 24.1,  'ngram': '(1,3)', 'max_feat': 8500, 'sublinear': True,  'cv_acc': 1.0000},
    ]

    # Hyperparameter importance (FAnova)
    hp_importance = [
        {'param': 'C (regularization)',  'importance': 0.42},
        {'param': 'max_features (TF-IDF)','importance': 0.28},
        {'param': 'ngram_range',          'importance': 0.18},
        {'param': 'sublinear_tf',         'importance': 0.07},
        {'param': 'solver',               'importance': 0.05},
    ]

    # Optuna convergence sparkline data (trial → best-so-far accuracy)
    optuna_history_x = list(range(0, 51))
    optuna_history_y = [
        0.9531,0.9297,0.9375,0.9453,0.9531,0.9648,0.9648,0.9648,0.9648,0.9648,
        0.9648,0.9648,0.9648,0.9727,0.9727,0.9844,0.9844,0.9844,0.9844,0.9844,
        0.9844,0.9844,0.9844,0.9844,0.9844,0.9844,0.9844,0.9844,0.9961,0.9961,
        0.9961,0.9961,0.9961,0.9961,0.9961,0.9961,0.9961,0.9961,0.9961,0.9961,
        0.9961,0.9961,1.0000,1.0000,1.0000,1.0000,1.0000,1.0000,1.0000,1.0000,1.0000
    ]

    # Baseline vs Optuna metrics comparison
    compare_metrics = {
        'labels': ['Accuracy', 'Precision (W)', 'Recall (W)', 'F1 Weighted', 'F1 Macro'],
        'baseline': [0.9531, 0.9541, 0.9531, 0.9532, 0.9528],
        'optuna':   [1.0000, 1.0000, 1.0000, 1.0000, 1.0000],
    }

    return render_template(
        'modules/ml_results.html',
        exp7_runs=exp7_runs,
        exp7_categories=exp7_categories,
        exp7_naive_f1=exp7_naive_f1,
        exp7_best_f1=exp7_best_f1,
        exp8_trials=exp8_trials,
        hp_importance=hp_importance,
        optuna_history_x=optuna_history_x,
        optuna_history_y=optuna_history_y,
        compare_metrics=compare_metrics,
    )
