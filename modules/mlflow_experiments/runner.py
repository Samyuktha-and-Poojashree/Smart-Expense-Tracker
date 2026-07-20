"""
mlflow_experiments/runner.py
-----------------------------
Runs real MLflow experiments against live user data from the Flask app.

Two models are trained per experiment run:
  1. RandomForestClassifier  — predicts expense category from amount + month
  2. RandomForestRegressor   — predicts spending amount (RMSE metric)

Application-level stats (total_users, active_users, total_expenses,
avg_expense_per_user) are logged as MLflow parameters so every run
captures a snapshot of the live system state at training time.

Multiple runs with varying n_estimators / max_depth let you compare
results in the MLflow UI at http://localhost:5000 (mlflow ui).
"""

import os
import csv
import json
import tempfile
from datetime import datetime, date
from collections import defaultdict

# ── MLflow (optional — degrades gracefully if not installed) ─────────────────
try:
    import mlflow
    import mlflow.sklearn
    MLFLOW_AVAILABLE = True
except ImportError:
    MLFLOW_AVAILABLE = False

# ── sklearn ──────────────────────────────────────────────────────────────────
try:
    from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import LabelEncoder
    from sklearn.metrics import accuracy_score, mean_squared_error
    import numpy as np
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

# Path where MLflow stores its tracking data (inside the project)
MLFLOW_TRACKING_URI = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    'mlruns'
)
EXPERIMENT_NAME = "SmartExpensePlanner_LiveData"


def _collect_app_stats(users, expenses):
    """Compute application-level statistics from live DB objects."""
    total_users = len(users)
    # active = users who have at least one expense
    active_user_ids = {e.user_id for e in expenses}
    active_users = len(active_user_ids)
    total_expenses = len(expenses)
    avg_expense_per_user = (
        round(sum(e.amount for e in expenses) / active_users, 2)
        if active_users > 0 else 0.0
    )
    return {
        "total_users": total_users,
        "active_users": active_users,
        "total_expenses": total_expenses,
        "avg_expense_per_user": avg_expense_per_user,
    }


def _build_feature_matrix(expenses):
    """
    Build X (features) and y_cat / y_amt (targets) from expense objects.

    Features used:
      - amount
      - month (1-12)
      - day_of_week (0=Mon … 6=Sun)
      - academic_type encoded as int

    Returns (X, y_cat_encoded, y_amt, label_encoder, category_names) or None.
    """
    if not SKLEARN_AVAILABLE:
        return None

    rows, y_cat, y_amt = [], [], []
    at_map = {"Academic": 0, "Personal": 1, "Research": 2}

    for e in expenses:
        if e.date is None or not e.category:
            continue
        month = e.date.month
        dow = e.date.weekday()
        at_enc = at_map.get(e.academic_type or "Personal", 1)
        rows.append([e.amount, month, dow, at_enc])
        y_cat.append(e.category)
        y_amt.append(e.amount)

    if len(rows) < 10:
        return None  # not enough data

    X = np.array(rows, dtype=float)
    le = LabelEncoder()
    y_cat_enc = le.fit_transform(y_cat)
    y_amt_arr = np.array(y_amt, dtype=float)
    return X, y_cat_enc, y_amt_arr, le, le.classes_.tolist()


def _export_dataset_csv(expenses, tmpdir):
    """Write a CSV snapshot of all expenses and return the file path."""
    path = os.path.join(tmpdir, "expense_dataset_snapshot.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "id", "user_id", "amount", "description",
            "category", "academic_type", "date", "location"
        ])
        writer.writeheader()
        for e in expenses:
            writer.writerow({
                "id": e.id,
                "user_id": e.user_id,
                "amount": e.amount,
                "description": e.description,
                "category": e.category,
                "academic_type": e.academic_type or "",
                "date": e.date.isoformat() if e.date else "",
                "location": e.location or "",
            })
    return path


def _export_summary_report(app_stats, run_results, tmpdir):
    """Write a plain-text analytics summary report and return its path."""
    path = os.path.join(tmpdir, "analytics_summary_report.txt")
    lines = [
        "=" * 60,
        "  Smart Expense Planner — MLflow Experiment Summary",
        f"  Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}",
        "=" * 60,
        "",
        "APPLICATION STATISTICS",
        "-" * 30,
        f"  Total Users          : {app_stats['total_users']}",
        f"  Active Users         : {app_stats['active_users']}",
        f"  Total Expenses       : {app_stats['total_expenses']}",
        f"  Avg Expense/User (₹) : {app_stats['avg_expense_per_user']}",
        "",
        "EXPERIMENT RUNS",
        "-" * 30,
    ]
    for r in run_results:
        lines += [
            f"  Run: {r['run_name']}",
            f"    n_estimators : {r['n_estimators']}",
            f"    max_depth    : {r['max_depth']}",
            f"    Classifier Accuracy : {r.get('accuracy', 'N/A')}",
            f"    Regressor RMSE      : {r.get('rmse', 'N/A')}",
            f"    MLflow Run ID       : {r.get('run_id', 'N/A')}",
            "",
        ]
    lines += ["=" * 60]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


def run_experiments(users, expenses):
    """
    Main entry point called from the Flask route.

    Trains models with varying hyperparameters and logs everything to MLflow.
    Returns a results dict consumed by the Jinja template.
    """
    result = {
        "mlflow_available": MLFLOW_AVAILABLE,
        "sklearn_available": SKLEARN_AVAILABLE,
        "experiment_name": EXPERIMENT_NAME,
        "tracking_uri": MLFLOW_TRACKING_URI,
        "app_stats": {},
        "runs": [],
        "error": None,
        "enough_data": True,
    }

    # ── Guard: need both libraries ───────────────────────────────────────────
    if not MLFLOW_AVAILABLE:
        result["error"] = "mlflow not installed. Run: pip install mlflow"
        return result
    if not SKLEARN_AVAILABLE:
        result["error"] = "scikit-learn not installed. Run: pip install scikit-learn"
        return result

    # ── Collect app-level statistics ─────────────────────────────────────────
    app_stats = _collect_app_stats(users, expenses)
    result["app_stats"] = app_stats

    # ── Build feature matrix from live data ──────────────────────────────────
    matrix = _build_feature_matrix(expenses)
    if matrix is None:
        result["enough_data"] = False
        result["error"] = (
            "Not enough expense data to train (need ≥ 10 expenses with dates). "
            "Add more expenses first."
        )
        return result

    X, y_cat, y_amt, le, categories = matrix

    # ── Configure MLflow ─────────────────────────────────────────────────────
    mlflow.set_tracking_uri(f"file://{MLFLOW_TRACKING_URI}")
    mlflow.set_experiment(EXPERIMENT_NAME)

    # ── Hyperparameter grid (3 runs to compare) ───────────────────────────────
    param_grid = [
        {"n_estimators": 50,  "max_depth": 5},
        {"n_estimators": 100, "max_depth": 10},
        {"n_estimators": 200, "max_depth": None},   # None = unlimited
    ]

    run_results = []

    with tempfile.TemporaryDirectory() as tmpdir:

        # Export artifacts once (shared across runs)
        csv_path    = _export_dataset_csv(expenses, tmpdir)

        for i, params in enumerate(param_grid, start=1):
            n_est  = params["n_estimators"]
            m_dep  = params["max_depth"]
            run_name = f"Run_{i}_n{n_est}_d{m_dep if m_dep else 'full'}"

            with mlflow.start_run(run_name=run_name) as run:
                run_id = run.info.run_id

                # ── Log application stats as parameters ──────────────────────
                mlflow.log_param("total_users",          app_stats["total_users"])
                mlflow.log_param("active_users",         app_stats["active_users"])
                mlflow.log_param("total_expenses",       app_stats["total_expenses"])
                mlflow.log_param("avg_expense_per_user", app_stats["avg_expense_per_user"])

                # ── Log model parameters ─────────────────────────────────────
                mlflow.log_param("n_estimators", n_est)
                mlflow.log_param("max_depth",    m_dep if m_dep is not None else "unlimited")
                mlflow.log_param("model_type",   "RandomForest")
                mlflow.log_param("feature_count", X.shape[1])
                mlflow.log_param("training_samples", X.shape[0])
                mlflow.log_param("categories", json.dumps(categories))

                # ── Train / evaluate Classifier ──────────────────────────────
                X_tr, X_te, yc_tr, yc_te = train_test_split(
                    X, y_cat, test_size=0.2, random_state=42, stratify=y_cat
                    if len(set(y_cat)) > 1 else None
                )

                clf = RandomForestClassifier(
                    n_estimators=n_est,
                    max_depth=m_dep,
                    random_state=42,
                    n_jobs=-1
                )
                clf.fit(X_tr, yc_tr)
                y_pred_cat = clf.predict(X_te)
                accuracy = round(accuracy_score(yc_te, y_pred_cat), 4)
                mlflow.log_metric("accuracy", accuracy)
                mlflow.sklearn.log_model(clf, artifact_path="classifier")

                # ── Train / evaluate Regressor ───────────────────────────────
                X_tr2, X_te2, ya_tr, ya_te = train_test_split(
                    X, y_amt, test_size=0.2, random_state=42
                )
                reg = RandomForestRegressor(
                    n_estimators=n_est,
                    max_depth=m_dep,
                    random_state=42,
                    n_jobs=-1
                )
                reg.fit(X_tr2, ya_tr)
                y_pred_amt = reg.predict(X_te2)
                rmse = round(float(np.sqrt(mean_squared_error(ya_te, y_pred_amt))), 4)
                mlflow.log_metric("rmse", rmse)
                mlflow.sklearn.log_model(reg, artifact_path="regressor")

                # ── Log artifacts ─────────────────────────────────────────────
                mlflow.log_artifact(csv_path, artifact_path="data")

                # Per-run summary report
                run_info = {
                    "run_name": run_name, "run_id": run_id,
                    "n_estimators": n_est,
                    "max_depth": m_dep if m_dep is not None else "unlimited",
                    "accuracy": accuracy, "rmse": rmse,
                }
                report_path = _export_summary_report(app_stats, [run_info], tmpdir)
                mlflow.log_artifact(report_path, artifact_path="reports")

                run_results.append(run_info)

    # Final combined report artifact (all runs)
    with tempfile.TemporaryDirectory() as td2:
        combined = _export_summary_report(app_stats, run_results, td2)
        # Log combined report under a neutral run so it appears in the UI
        with mlflow.start_run(run_name="Combined_Summary"):
            mlflow.log_artifact(combined, artifact_path="reports")
            mlflow.log_param("total_runs", len(run_results))
            best = min(run_results, key=lambda r: r["rmse"])
            mlflow.log_metric("best_accuracy",
                              max(r["accuracy"] for r in run_results))
            mlflow.log_metric("best_rmse", best["rmse"])

    result["runs"] = run_results
    return result
