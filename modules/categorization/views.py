from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from core.models import Expense

category_bp = Blueprint('category', __name__, url_prefix='/categorization')

# ── Import the ML categorizer ────────────────────────────────────────────────
try:
    from ml_models.categorizer import ExpenseCategorizer, _keyword_classify, KEYWORD_RULES
    _categorizer = ExpenseCategorizer()
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False
    _categorizer = None

# ── Fallback keyword rules (used if ml_models not found) ────────────────────
_FALLBACK_RULES = {
    'Food':          ['food','eat','lunch','dinner','breakfast','restaurant','cafe',
                      'canteen','zomato','swiggy','pizza','burger','chai','coffee','snack','meal','grocery','bakery'],
    'Transport':     ['bus','auto','cab','uber','ola','metro','train','ticket','fuel',
                      'petrol','travel','fare','rickshaw','rapido','parking'],
    'Education':     ['book','course','tuition','fee','college','exam','study','library',
                      'stationery','pen','notebook','class','lecture','lab','hostel',
                      'university','printing','xerox','coaching'],
    'Entertainment': ['movie','game','netflix','spotify','prime','hotstar','party',
                      'concert','event','fun','outing','trip'],
    'Healthcare':    ['medicine','doctor','hospital','pharmacy','clinic','health',
                      'medical','test','diagnosis','gym','fitness','yoga'],
    'Utilities':     ['electricity','water','internet','wifi','mobile','recharge',
                      'bill','rent','maintenance','gas','lpg','dth','insurance'],
    'Shopping':      ['clothes','shirt','shoes','amazon','flipkart','mall','purchase',
                      'buy','dress','watch','bag','meesho','myntra'],
}

def _fallback_classify(desc: str):
    """Keyword-only classify, returns (category, matched_keyword)."""
    desc_lower = desc.lower()
    for cat, kws in _FALLBACK_RULES.items():
        for k in kws:
            if k in desc_lower:
                return cat, k
    return 'Other', 'no match'


def classify_full(desc: str) -> dict:
    """
    Returns full classification dict:
    {
        'category':   str,
        'method':     'ml' | 'keyword_fallback' | 'keyword',
        'confidence': float | None,
        'reason':     str,
    }
    """
    if ML_AVAILABLE and _categorizer:
        # Try to auto-train if not trained yet (uses current user's expenses via lazy load)
        result = _categorizer.predict(desc)
        method     = result['method']        # 'ml', 'keyword_fallback', or 'keyword'
        category   = result['category']
        confidence = result.get('confidence')

        # Build human-readable reason
        if method == 'ml':
            reason = f'ML model · {confidence*100:.1f}% confidence'
        elif method == 'keyword_fallback':
            _, kw = _fallback_classify(desc)
            reason = f'ML uncertain (<40%) → keyword fallback · matched "{kw}"'
        else:
            _, kw = _fallback_classify(desc)
            reason = f'Matched keyword: "{kw}"' if kw != 'no match' else 'No keyword match — default Other'

        return {'category': category, 'method': method,
                'confidence': confidence, 'reason': reason}

    # Pure fallback when ml_models not importable
    cat, kw = _fallback_classify(desc)
    reason = f'Matched keyword: "{kw}"' if kw != 'no match' else 'No keyword match — default Other'
    return {'category': cat, 'method': 'keyword', 'confidence': None, 'reason': reason}


def _try_train(expenses):
    """Train the ML model if not already trained and enough data exists."""
    if ML_AVAILABLE and _categorizer and not _categorizer.is_trained:
        if len(expenses) >= _categorizer.MIN_SAMPLES:
            _categorizer.train(expenses)


# ── Routes ───────────────────────────────────────────────────────────────────

@category_bp.route('/')
@login_required
def index():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()

    # Auto-train ML model on first visit if enough data
    _try_train(expenses)

    # Build (expense, predicted_category, reason) tuples for the template
    categorized = []
    for e in expenses:
        result = classify_full(e.description)
        categorized.append((e, result['category'], result['reason']))

    ml_status = {
        'available': ML_AVAILABLE,
        'trained':   _categorizer.is_trained if _categorizer else False,
    }

    return render_template('modules/categorization.html',
                           categorized=categorized,
                           ml_status=ml_status)


@category_bp.route('/api/classify', methods=['POST'])
@login_required
def api_classify():
    """
    Returns JSON with full ML classification info.
    Used by the live classifier and the step-by-step ML logic panel in the template.
    """
    desc = request.json.get('description', '').strip()
    if not desc:
        return jsonify({'error': 'No description provided'}), 400

    result = classify_full(desc)
    return jsonify({
        'description': desc,
        'category':    result['category'],
        'method':      result['method'],        # 'ml' | 'keyword_fallback' | 'keyword'
        'confidence':  result['confidence'],    # float or null
        'reason':      result['reason'],
    })


@category_bp.route('/api/train', methods=['POST'])
@login_required
def api_train():
    """
    Manually trigger ML model training.
    Call this after bulk importing expenses.
    """
    if not ML_AVAILABLE:
        return jsonify({'trained': False, 'reason': 'ml_models package not available'})
    expenses = Expense.query.filter_by(user_id=current_user.id).all()
    result = _categorizer.train(expenses)
    return jsonify(result)
