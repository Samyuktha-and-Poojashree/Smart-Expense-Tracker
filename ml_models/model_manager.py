"""
ModelManager
------------
Single entry point for all ML features in the app.
Import and use this in your Flask views instead of individual classes.

Usage:
    from ml_models.model_manager import ml

    # Categorize a new expense
    result = ml.categorize("bought python book")
    # -> {'category': 'Education', 'method': 'ml', 'confidence': 0.91}

    # Detect anomalies
    anomalies = ml.get_anomalies(expenses)

    # Forecast spending
    forecast = ml.forecast(expenses)

    # Get user spending profile
    profile = ml.get_user_profile(expenses)

    # Retrain all models (call after bulk expense import)
    ml.retrain(expenses)
"""

from .categorizer import ExpenseCategorizer
from .anomaly_detector import AnomalyDetector
from .forecaster import SpendingForecaster
from .clusterer import SpendingClusterer


class ModelManager:
    def __init__(self):
        self._cat = ExpenseCategorizer()
        self._ano = AnomalyDetector()
        self._fore = SpendingForecaster()
        self._clus = SpendingClusterer()

    # ── Categorization ────────────────────────────────────────────────────────

    def categorize(self, description: str) -> dict:
        """Predict category for a single expense description."""
        return self._cat.predict(description)

    def categorize_batch(self, descriptions: list) -> list:
        """Predict categories for multiple descriptions."""
        return self._cat.predict_batch(descriptions)

    # ── Anomaly Detection ─────────────────────────────────────────────────────

    def get_anomalies(self, expenses: list) -> list:
        """Return only anomalous expenses."""
        return self._ano.get_anomalies_only(expenses)

    def get_all_with_anomaly_flags(self, expenses: list) -> list:
        """Return all expenses with is_anomaly flag."""
        return self._ano.detect(expenses)

    # ── Forecasting ───────────────────────────────────────────────────────────

    def forecast(self, expenses: list, months_ahead: list = None) -> dict:
        """Raw forecast dict per category."""
        return self._fore.forecast(expenses, months_ahead)

    def forecast_summary(self, expenses: list) -> list:
        """Flat list of forecast rows, sorted by next_month spend."""
        return self._fore.forecast_summary(expenses)

    # ── Clustering / User Profile ─────────────────────────────────────────────

    def get_user_profile(self, expenses: list) -> dict:
        """Returns spending cluster profile for the current user."""
        return self._clus.classify_user(expenses)

    # ── Training ──────────────────────────────────────────────────────────────

    def retrain(self, expenses: list) -> dict:
        """
        Retrain all models on the given expense list.
        Call this after a user imports/adds bulk expenses.
        Returns a status dict.
        """
        results = {}
        results['categorizer'] = self._cat.train(expenses)
        results['anomaly']     = self._ano.train(expenses)
        results['forecaster']  = self._fore.train(expenses)
        # Clusterer needs multi-user data; skip for single-user retraining
        results['clusterer']   = {'trained': False, 'reason': 'Requires multi-user data'}
        return results

    # ── Status ────────────────────────────────────────────────────────────────

    def status(self) -> dict:
        return {
            'categorizer_trained': self._cat.is_trained,
            'anomaly_trained':     self._ano.is_trained,
            'forecaster_trained':  self._fore.is_trained,
            'clusterer_trained':   self._clus.is_trained,
        }


# Singleton — import this in your views
ml = ModelManager()
