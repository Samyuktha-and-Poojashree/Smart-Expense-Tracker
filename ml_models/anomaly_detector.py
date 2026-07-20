"""
AnomalyDetector
---------------
Flags unusual expenses using IsolationForest (sklearn) when >= 30 expenses exist.
Falls back to statistical z-score method otherwise.
"""

import os
import joblib
from collections import defaultdict

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'saved', 'anomaly.pkl')
Z_THRESHOLD = 2.5  # standard deviations for fallback


def _zscore_anomalies(expenses: list) -> list:
    """Simple per-category z-score detection."""
    cat_amounts = defaultdict(list)
    for e in expenses:
        cat_amounts[e.category].append((e, e.amount))

    results = []
    for cat, items in cat_amounts.items():
        amounts = [amt for _, amt in items]
        if len(amounts) < 3:
            for e, amt in items:
                results.append(_make_result(e, False, 'insufficient_data', None))
            continue
        mean = sum(amounts) / len(amounts)
        variance = sum((a - mean) ** 2 for a in amounts) / len(amounts)
        std = variance ** 0.5 if variance > 0 else 1
        for e, amt in items:
            z = abs(amt - mean) / std
            is_anomaly = z > Z_THRESHOLD
            reason = f'₹{amt:.0f} is {z:.1f}σ above avg ₹{mean:.0f} for {cat}' if is_anomaly else None
            results.append(_make_result(e, is_anomaly, 'zscore', reason, z))
    return results


def _make_result(expense, is_anomaly, method, reason, score=None):
    return {
        'expense_id': expense.id,
        'description': expense.description,
        'amount': expense.amount,
        'category': expense.category,
        'date': expense.date.strftime('%d %b %Y') if expense.date else '-',
        'is_anomaly': is_anomaly,
        'method': method,
        'reason': reason,
        'score': round(score, 3) if score is not None else None,
    }


class AnomalyDetector:
    MIN_SAMPLES = 30

    def __init__(self):
        self._model = None
        self._trained = False
        self._feature_stats = {}
        self._load_model()

    def _load_model(self):
        if os.path.exists(MODEL_PATH):
            try:
                saved = joblib.load(MODEL_PATH)
                self._model = saved['model']
                self._feature_stats = saved.get('stats', {})
                self._trained = True
            except Exception:
                self._trained = False

    def _extract_features(self, expenses: list):
        """Convert expenses to numeric feature matrix."""
        import numpy as np
        cat_map = {'Food': 0, 'Transport': 1, 'Education': 2, 'Entertainment': 3,
                   'Utilities': 4, 'Healthcare': 5, 'Shopping': 6, 'Other': 7}
        rows = []
        for e in expenses:
            cat_idx = cat_map.get(e.category, 7)
            dow = e.date.weekday() if e.date else 0  # day of week
            rows.append([e.amount, cat_idx, dow])
        return np.array(rows, dtype=float)

    def train(self, expenses: list) -> dict:
        if len(expenses) < self.MIN_SAMPLES:
            return {'trained': False, 'reason': f'Need {self.MIN_SAMPLES} expenses, got {len(expenses)}'}
        try:
            from sklearn.ensemble import IsolationForest
            from sklearn.preprocessing import StandardScaler
            import numpy as np

            X = self._extract_features(expenses)
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)

            model = IsolationForest(contamination=0.1, random_state=42, n_estimators=100)
            model.fit(X_scaled)

            self._model = {'iso': model, 'scaler': scaler}
            self._trained = True

            os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
            joblib.dump({'model': self._model, 'stats': self._feature_stats}, MODEL_PATH)

            return {'trained': True, 'samples': len(expenses)}
        except Exception as ex:
            return {'trained': False, 'reason': str(ex)}

    def detect(self, expenses: list) -> list:
        """
        Returns list of dicts with anomaly info for each expense.
        """
        if not expenses:
            return []

        if self._trained and self._model and len(expenses) >= self.MIN_SAMPLES:
            try:
                import numpy as np
                X = self._extract_features(expenses)
                scaler = self._model['scaler']
                iso = self._model['iso']
                X_scaled = scaler.transform(X)
                preds = iso.predict(X_scaled)       # -1 = anomaly, 1 = normal
                scores = iso.score_samples(X_scaled) # lower = more anomalous

                results = []
                for e, pred, score in zip(expenses, preds, scores):
                    is_anomaly = pred == -1
                    reason = None
                    if is_anomaly:
                        reason = f'Unusual spend of ₹{e.amount:.0f} detected in {e.category}'
                    results.append(_make_result(e, is_anomaly, 'isolation_forest', reason, float(score)))
                return results
            except Exception:
                pass

        # Fallback to z-score
        return _zscore_anomalies(expenses)

    def get_anomalies_only(self, expenses: list) -> list:
        """Convenience: returns only flagged anomalies."""
        return [r for r in self.detect(expenses) if r['is_anomaly']]

    @property
    def is_trained(self) -> bool:
        return self._trained
