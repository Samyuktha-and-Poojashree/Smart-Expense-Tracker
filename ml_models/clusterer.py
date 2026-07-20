"""
SpendingClusterer
-----------------
Groups users' spending patterns into clusters using KMeans.
Requires >= 10 expenses for ML clustering.
Falls back to manual high/medium/low grouping otherwise.
"""

import os
import joblib
from collections import defaultdict

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'saved', 'clusterer.pkl')

CLUSTER_LABELS = {
    0: {'name': 'Essential Spender',    'color': 'success', 'icon': 'fa-leaf',
        'desc': 'Mostly spends on necessities like food, transport and utilities.'},
    1: {'name': 'Lifestyle Spender',    'color': 'warning', 'icon': 'fa-star',
        'desc': 'Balanced mix of essentials and leisure.'},
    2: {'name': 'High Spender',         'color': 'danger',  'icon': 'fa-fire',
        'desc': 'Higher than average spend across most categories.'},
    3: {'name': 'Academic Focused',     'color': 'info',    'icon': 'fa-graduation-cap',
        'desc': 'Significant proportion of spend on education and study materials.'},
}

CATEGORIES = ['Food', 'Transport', 'Education', 'Entertainment',
              'Utilities', 'Healthcare', 'Shopping', 'Other']


def _build_feature_vector(expenses: list) -> list:
    """Returns a per-category spend vector normalized by total."""
    totals = defaultdict(float)
    for e in expenses:
        totals[e.category] += e.amount
    grand_total = sum(totals.values()) or 1
    return [totals.get(cat, 0) / grand_total for cat in CATEGORIES]


def _manual_cluster(expenses: list) -> dict:
    """Rule-based fallback grouping."""
    totals = defaultdict(float)
    for e in expenses:
        totals[e.category] += e.amount
    grand_total = sum(totals.values()) or 1

    edu_ratio = totals.get('Education', 0) / grand_total
    entertainment_ratio = (totals.get('Entertainment', 0) + totals.get('Shopping', 0)) / grand_total
    avg_spend = grand_total / max(len(expenses), 1)

    if edu_ratio > 0.25:
        cluster_id = 3
    elif avg_spend > 500:
        cluster_id = 2
    elif entertainment_ratio > 0.25:
        cluster_id = 1
    else:
        cluster_id = 0

    label_info = CLUSTER_LABELS[cluster_id]
    return {
        'cluster_id': cluster_id,
        'label': label_info['name'],
        'color': label_info['color'],
        'icon': label_info['icon'],
        'description': label_info['desc'],
        'method': 'rule_based',
        'category_breakdown': [
            {'category': cat, 'amount': round(totals.get(cat, 0), 2),
             'pct': round(totals.get(cat, 0) / grand_total * 100, 1)}
            for cat in CATEGORIES if totals.get(cat, 0) > 0
        ],
        'total': round(grand_total, 2),
    }


class SpendingClusterer:
    MIN_SAMPLES = 10
    N_CLUSTERS = 4

    def __init__(self):
        self._model = None
        self._trained = False
        self._load_model()

    def _load_model(self):
        if os.path.exists(MODEL_PATH):
            try:
                self._model = joblib.load(MODEL_PATH)
                self._trained = True
            except Exception:
                self._trained = False

    def train(self, expenses_by_user: dict) -> dict:
        """
        Train on a dict of {user_id: [expenses]}.
        In single-user mode, pass {user_id: expenses_list}.
        """
        try:
            from sklearn.cluster import KMeans
            from sklearn.preprocessing import StandardScaler
            import numpy as np

            vectors = []
            user_ids = []
            for uid, exps in expenses_by_user.items():
                if len(exps) >= self.MIN_SAMPLES:
                    vectors.append(_build_feature_vector(exps))
                    user_ids.append(uid)

            if len(vectors) < self.N_CLUSTERS:
                return {'trained': False, 'reason': f'Need data from at least {self.N_CLUSTERS} users'}

            X = np.array(vectors)
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)

            kmeans = KMeans(n_clusters=self.N_CLUSTERS, random_state=42, n_init=10)
            kmeans.fit(X_scaled)

            self._model = {'kmeans': kmeans, 'scaler': scaler}
            self._trained = True

            os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
            joblib.dump(self._model, MODEL_PATH)

            return {'trained': True, 'users': len(vectors)}
        except Exception as ex:
            return {'trained': False, 'reason': str(ex)}

    def classify_user(self, expenses: list) -> dict:
        """
        Returns cluster info dict for a single user's expenses.
        """
        if not expenses:
            return {'cluster_id': 0, 'label': 'No Data', 'color': 'secondary',
                    'icon': 'fa-question', 'description': 'No expenses recorded yet.',
                    'method': 'none', 'category_breakdown': [], 'total': 0}

        if len(expenses) < self.MIN_SAMPLES:
            return _manual_cluster(expenses)

        if self._trained and self._model:
            try:
                import numpy as np
                vec = np.array([_build_feature_vector(expenses)])
                scaler = self._model['scaler']
                kmeans = self._model['kmeans']
                vec_scaled = scaler.transform(vec)
                cluster_id = int(kmeans.predict(vec_scaled)[0])

                label_info = CLUSTER_LABELS.get(cluster_id, CLUSTER_LABELS[0])
                totals = defaultdict(float)
                for e in expenses:
                    totals[e.category] += e.amount
                grand_total = sum(totals.values()) or 1

                return {
                    'cluster_id': cluster_id,
                    'label': label_info['name'],
                    'color': label_info['color'],
                    'icon': label_info['icon'],
                    'description': label_info['desc'],
                    'method': 'kmeans',
                    'category_breakdown': [
                        {'category': cat, 'amount': round(totals.get(cat, 0), 2),
                         'pct': round(totals.get(cat, 0) / grand_total * 100, 1)}
                        for cat in CATEGORIES if totals.get(cat, 0) > 0
                    ],
                    'total': round(grand_total, 2),
                }
            except Exception:
                pass

        return _manual_cluster(expenses)

    @property
    def is_trained(self) -> bool:
        return self._trained
