"""
SpendingForecaster
------------------
Forecasts future monthly spending per category.
Uses sklearn LinearRegression when >= 3 months of data exist.
Falls back to weighted moving average otherwise.
"""

import os
import joblib
from collections import defaultdict
from datetime import date

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'saved', 'forecaster.pkl')


def _group_by_month(expenses: list) -> dict:
    """Returns {category: {(year, month): total_amount}}"""
    cat_monthly = defaultdict(lambda: defaultdict(float))
    for e in expenses:
        if e.date:
            cat_monthly[e.category][(e.date.year, e.date.month)] += e.amount
    return cat_monthly


def _weighted_avg_forecast(values: list, months_ahead: list) -> dict:
    """Simple weighted moving average — more recent months weighed higher."""
    n = len(values)
    weights = list(range(1, n + 1))
    total_w = sum(weights)
    avg = sum(v * w for v, w in zip(values, weights)) / total_w
    if n >= 2:
        trend = (values[-1] - values[0]) / (n - 1)
    else:
        trend = 0
    return {m: round(max(avg + trend * m, 0), 2) for m in months_ahead}


class SpendingForecaster:
    MIN_MONTHS = 3  # minimum distinct months before using regression

    def __init__(self):
        self._models = {}   # category -> fitted sklearn model
        self._trained = False
        self._load_model()

    def _load_model(self):
        if os.path.exists(MODEL_PATH):
            try:
                self._models = joblib.load(MODEL_PATH)
                self._trained = bool(self._models)
            except Exception:
                self._trained = False

    def train(self, expenses: list) -> dict:
        """Train per-category linear regression models."""
        try:
            from sklearn.linear_model import LinearRegression
            import numpy as np

            cat_monthly = _group_by_month(expenses)
            trained_cats = []

            for cat, monthly_data in cat_monthly.items():
                sorted_months = sorted(monthly_data.keys())
                if len(sorted_months) < self.MIN_MONTHS:
                    continue
                X = np.array(range(len(sorted_months))).reshape(-1, 1)
                y = np.array([monthly_data[m] for m in sorted_months])
                model = LinearRegression()
                model.fit(X, y)
                self._models[cat] = {
                    'model': model,
                    'n_months': len(sorted_months),
                    'last_idx': len(sorted_months) - 1,
                    'last_value': y[-1],
                    'values': y.tolist(),
                }
                trained_cats.append(cat)

            self._trained = bool(trained_cats)
            if self._trained:
                os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
                joblib.dump(self._models, MODEL_PATH)

            return {'trained': self._trained, 'categories': trained_cats}
        except Exception as ex:
            return {'trained': False, 'reason': str(ex)}

    def forecast(self, expenses: list, months_ahead: list = None) -> dict:
        """
        Returns {category: {1: pred, 3: pred, 6: pred}, ...}
        Also returns a 'total' key with summed predictions.
        """
        if months_ahead is None:
            months_ahead = [1, 3, 6]

        cat_monthly = _group_by_month(expenses)
        result = {}

        for cat, monthly_data in cat_monthly.items():
            sorted_months = sorted(monthly_data.keys())
            values = [monthly_data[m] for m in sorted_months]

            if self._trained and cat in self._models and len(sorted_months) >= self.MIN_MONTHS:
                try:
                    import numpy as np
                    entry = self._models[cat]
                    model = entry['model']
                    last_idx = len(sorted_months) - 1
                    preds = {}
                    for m in months_ahead:
                        X_pred = np.array([[last_idx + m]])
                        preds[m] = round(float(max(model.predict(X_pred)[0], 0)), 2)
                    result[cat] = {**preds, 'method': 'linear_regression', 'data_points': len(values)}
                    continue
                except Exception:
                    pass

            # Fallback: weighted average
            preds = _weighted_avg_forecast(values, months_ahead)
            result[cat] = {**preds, 'method': 'weighted_avg', 'data_points': len(values)}

        # Add total forecast across all categories
        total = {}
        for m in months_ahead:
            total[m] = round(sum(result[cat].get(m, 0) for cat in result), 2)
        result['_total'] = {**total, 'method': 'sum'}

        return result

    def forecast_summary(self, expenses: list) -> list:
        """
        Returns a flat list of dicts suitable for rendering in templates.
        """
        raw = self.forecast(expenses)
        summary = []
        for cat, data in raw.items():
            if cat == '_total':
                continue
            summary.append({
                'category': cat,
                'next_month': data.get(1, 0),
                'next_3_months': data.get(3, 0),
                'next_6_months': data.get(6, 0),
                'method': data.get('method', 'unknown'),
                'data_points': data.get('data_points', 0),
            })
        summary.sort(key=lambda x: x['next_month'], reverse=True)
        return summary

    @property
    def is_trained(self) -> bool:
        return self._trained
