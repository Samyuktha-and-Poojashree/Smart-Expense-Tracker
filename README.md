# 💸 SpendSmart — AI-Powered Expense Tracker

A full-stack Smart Expense Tracker built with Flask, SQLite, and ML-powered modules.

## 🚀 Quick Start

```bash
# 1. Create virtual environment
python3 -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
python manage.py
```

Open http://localhost:5000 in your browser.

## 🔑 Demo Login
- Username: `demo`
- Password: `demo1234`

## 📦 Project Structure
- `accounts/` — Login, Signup, Auth
- `core/` — Models, Dashboard
- `modules/` — All 12 AI modules
- `frontend/` — HTML Templates + CSS/JS
- `database/` — SQLite + Seeds

## 🧩 12 Modules
1. Expense Management — Add/View/Delete
2. Auto Categorization — Keyword ML classifier
3. History & Summary — Monthly breakdowns
4. Budget Monitoring — Limit tracking
5. Prediction Engine — Future spending simulator
6. Peer Analysis — Anonymous deviation
7. Geo Hotspot — Location spending tracker
8. Academic Classification — Academic vs Personal
9. Explainable AI — Transparent reasoning
10. Reporting — Charts & insights
11. Cold Start — Template bootstrapping
12. Compliance — Scope boundary checker

## ⚙️ Tech Stack
- Backend: Flask 3.0 + SQLAlchemy + SQLite
- Frontend: HTML5 + CSS3 + Chart.js + Anime.js
- Auth: Flask-Login + Werkzeug
- ML: Rule-based + scikit-learn (prediction)
