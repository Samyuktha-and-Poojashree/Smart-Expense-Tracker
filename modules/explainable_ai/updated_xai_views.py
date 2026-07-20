from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from core.models import Expense
from collections import defaultdict
from ml_models.model_manager import ml

xai_bp = Blueprint('xai', __name__, url_prefix='/explainable-ai')

@xai_bp.route('/')
@login_required
def index():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()

    # Per-category trend explanations
    explanations = []
    cat_data = defaultdict(list)
    for e in expenses:
        if e.date:
            cat_data[e.category].append((e.date, e.amount))

    for cat, records in cat_data.items():
        records.sort(key=lambda x: x[0])
        amounts = [r[1] for r in records]
        avg = sum(amounts) / len(amounts)
        last = amounts[-1] if amounts else 0
        days = (records[-1][0] - records[0][0]).days if len(records) > 1 else 1
        trend = ('increasing' if len(amounts) > 1 and amounts[-1] > amounts[0]
                 else 'stable' if len(amounts) > 1 and abs(amounts[-1] - amounts[0]) < 50
                 else 'decreasing')
        explanations.append({
            'category': cat, 'avg': round(avg, 2), 'last': round(last, 2),
            'count': len(amounts), 'trend': trend, 'days': days,
            'explanation': f"Based on {len(amounts)} transactions over {days} days. "
                           f"Average spend: ₹{avg:.0f}. Trend is {trend}."
        })

    # Anomaly detection
    anomalies = ml.get_anomalies(expenses)

    # ML model status
    status = ml.status()

    return render_template('modules/explainable_ai.html',
        explanations=explanations,
        anomalies=anomalies,
        ml_status=status
    )


@xai_bp.route('/api/classify', methods=['POST'])
@login_required
def api_classify():
    """API endpoint to classify a description using ML."""
    desc = request.json.get('description', '')
    result = ml.categorize(desc)
    return jsonify({
        'category': result['category'],
        'method': result['method'],
        'confidence': result['confidence'],
        'description': desc
    })
