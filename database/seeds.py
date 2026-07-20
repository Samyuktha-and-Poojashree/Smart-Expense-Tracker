from datetime import date, timedelta
import random

def seed_data(app):
    from config import db
    from accounts.models import User
    from core.models import Expense, Budget
    with app.app_context():
        if User.query.filter_by(username='demo').first():
            return
        demo = User(username='demo', email='demo@example.com', full_name='Demo User')
        demo.set_password('demo1234')
        db.session.add(demo)
        db.session.flush()

        categories = ['Food','Transport','Education','Entertainment','Utilities','Healthcare','Shopping']
        sample = [
            ('Canteen Lunch',120,'Food','Campus Canteen'),
            ('Bus Pass',500,'Transport','Bus Stand'),
            ('Python Book',650,'Education','Book Store'),
            ('Movie Ticket',350,'Entertainment','PVR Mall'),
            ('Electricity Bill',1200,'Utilities','Home'),
            ('Mobile Recharge',299,'Utilities','Home'),
            ('Gym Fee',800,'Healthcare','Fitness Hub'),
            ('Grocery Shopping',1500,'Food','Big Bazaar'),
            ('Uber Ride',180,'Transport','MG Road'),
            ('Stationery',250,'Education','Stationery Shop'),
            ('Coffee Shop',120,'Food','Cafe Coffee Day'),
            ('Netflix',499,'Entertainment','Home'),
            ('Doctor Visit',500,'Healthcare','Apollo Clinic'),
        ]
        today = date.today()
        for i, (desc,amt,cat,loc) in enumerate(sample*3):
            d = today - timedelta(days=random.randint(0,90))
            db.session.add(Expense(user_id=demo.id, amount=amt+random.randint(-20,50),
                description=desc, category=cat, location=loc, date=d,
                academic_type='Academic' if cat=='Education' else 'Personal'))

        for cat in categories:
            db.session.add(Budget(user_id=demo.id,category=cat,
                monthly_limit=random.choice([1500,2000,2500,3000]),
                month=today.month,year=today.year))

        db.session.commit()
        print("✅ Demo data seeded. Login: demo / demo1234")
