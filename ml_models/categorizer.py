"""
ExpenseCategorizer
------------------
Uses a TF-IDF + LogisticRegression pipeline when enough labeled data exists
(>= 20 expenses). Falls back to keyword rules otherwise.
"""

import os
import joblib

CATEGORIES = ['Food', 'Transport', 'Education', 'Entertainment',
              'Utilities', 'Healthcare', 'Shopping', 'Other']

KEYWORD_RULES = {
    'Food': [
        # Meals & times
        'food','eat','eating','meal','meals','lunch','dinner','breakfast','brunch','supper','snack','snacks','tiffin',
        # Drinks (non-alcohol)
        'chai','tea','coffee','juice','lassi','milk','shake','smoothie','soft drink','soda',
        # Alcohol — beer/wine/spirits all = Food category (consumption)
        'beer','beers','wine','whiskey','whisky','rum','vodka','gin','brandy','alcohol','booze',
        'brewery','drinks','cocktail','mocktail','liquor',
        # Restaurants & delivery
        'restaurant','cafe','canteen','dhaba','mess','bakery','sweet shop','confectionery',
        'zomato','swiggy','blinkit','zepto','dunzo','magicpin',
        # Fast food & cuisines
        'pizza','burger','biryani','noodles','pasta','sandwich','wrap','roll','paratha','dosa',
        'idli','vada','pav','bhaji','chaat','samosa','momos','sushi','shawarma','kebab',
        # Grocery
        'grocery','groceries','supermarket','provisions','vegetables','fruits','ration',
        'eggs','bread','rice','dal','flour','oil','spices','masala',
        'bigbasket','jiomart','dmart','reliance fresh',
        # Sweets & desserts
        'ice cream','dessert','cake','pastry','chocolate','mithai','halwa','gulab jamun',
    ],

    'Transport': [
        # Ride hailing
        'uber','ola','rapido','meru','cab','taxi','auto','rickshaw',
        # Public transport
        'bus','metro','local train','monorail','ferry','shuttle',
        'bus pass','metro card','smart card','token','travel card',
        # Train & flight
        'train','railway','irctc','flight','airline','indigo','air india','spicejet',
        'airport','boarding','luggage','baggage',
        # Fuel & vehicle
        'petrol','diesel','fuel','cng','ev charge','charging','pump',
        'toll','highway','parking','valet',
        # Vehicle maintenance
        'tyre','tire','service','repair','mechanic','garage','alignment','brake',
        # Booking platforms
        'redbus','makemytrip','cleartrip','yatra','ixigo','goibibo',
        # General
        'travel','commute','ride','journey','fare','ticket','pass','conveyance',
    ],

    'Education': [
        # Fees
        'tuition','fee','fees','college fee','school fee','hostel fee',
        'semester','admission','registration','examination','exam fee',
        # Learning
        'course','class','classes','coaching','training','workshop','seminar','bootcamp',
        'lecture','tutorial','lesson','online course','certification',
        # Platforms
        'udemy','coursera','byju','unacademy','vedantu','khan academy','skillshare',
        'upgrad','simplilearn',
        # Materials
        'book','books','textbook','notebook','stationery','pen','pencil','marker',
        'eraser','calculator','lab','equipment','kit',
        # Printing
        'printing','photocopy','xerox','lamination','binding',
        'library','study','assignment','project','research','thesis',
    ],

    'Entertainment': [
        # Movies & shows
        'movie','movies','film','cinema','theatre','multiplex','pvr','inox','cinepolis',
        'netflix','amazon prime','hotstar','disney','zee5','sonyliv','voot','jiocinema',
        'youtube premium','apple tv',
        # Music
        'spotify','gaana','jiosaavn','wynk','apple music','concert','gig','live music',
        # Gaming
        'game','gaming','steam','playstation','xbox','nintendo','bgmi','freefire',
        'pubg','fortnite','game pass','psn','in-app purchase',
        # Events & outings
        'event','show','exhibition','museum','zoo','aquarium','amusement','theme park',
        'party','birthday party','celebration','outing','hangout',
        'stand up','comedy',
        # Sports & recreation
        'match','ipl','cricket','football','bowling','laser tag','go karting','paintball',
        'escape room','karaoke','club','nightclub','disc','dance',
        # Pubs and bars (entertainment context, not consumption)
        'pub','bar','lounge',
        'subscription','membership',
    ],

    'Healthcare': [
        # Consultations
        'doctor','physician','specialist','clinic','hospital','nursing home',
        'appointment','consultation','checkup','check-up','diagnosis','opd',
        # Medicines
        'medicine','medicines','tablet','capsule','syrup','injection','drops',
        'pharmacy','medical store','apollo pharmacy','medplus','1mg','netmeds','pharmeasy',
        # Tests
        'blood test','urine test','scan','xray','x-ray','mri','ct scan',
        'ecg','ultrasound','report','pathology','lab test',
        # Fitness
        'gym','fitness','yoga','zumba','pilates','crossfit','workout','personal trainer',
        'cult fit','gold gym',
        # Wellness
        'salon','haircut','spa','massage','facial','manicure','pedicure','threading',
        'waxing','grooming','barbershop','beauty parlour',
        # Dental & optical
        'dental','dentist','teeth','braces','spectacles','glasses','lens',
        'health insurance','medical insurance','mediclaim',
    ],

    'Utilities': [
        # Electricity & water
        'electricity','electric bill','power bill','bescom','tneb','mseb','tangedco',
        'water bill','bwssb',
        # Gas
        'gas','lpg','cylinder','indane','hp gas','bharat gas','piped gas',
        # Internet & phone
        'internet','broadband','wifi','fiber','airtel','jio','bsnl','act fibernet',
        'mobile recharge','prepaid','postpaid','phone bill',
        'dth','tata sky','dish tv','sun direct',
        # Rent & housing
        'rent','house rent','flat rent','pg','paying guest','accommodation',
        'maintenance','society','apartment','deposit',
        # Bills
        'electricity bill','water bill','municipal','property tax',
        'emi','home loan','personal loan','credit card bill',
    ],

    'Shopping': [
        # Clothing
        'clothes','clothing','shirt','t-shirt','tshirt','trousers','jeans','kurta',
        'saree','dress','skirt','leggings','shorts','jacket','coat','blazer','hoodie',
        'shoes','sandals','slippers','sneakers','boots','heels','footwear','chappal',
        # Accessories
        'watch','sunglasses','belt','wallet','bag','handbag','backpack','purse',
        'jewellery','jewelry','earrings','necklace','bracelet','ring','bangles',
        # Electronics
        'phone','laptop','tablet','headphones','earphones','charger',
        'power bank','speaker','camera','gadget',
        # Online platforms
        'amazon','flipkart','myntra','meesho','ajio','nykaa','snapdeal','shopsy',
        'tata cliq','reliance digital','croma','vijay sales',
        # Home
        'furniture','home decor','curtains','bedsheet','pillow','mattress',
        'utensils','crockery','cookware','appliance','mixer','fan',
        # Gifting
        'gift','gifts','present','gifting','hamper',
        # General
        'purchase','buy','bought','order','ordered','mall','market','bazaar','store',
    ],
}


def _keyword_classify(description: str) -> tuple:
    """
    Returns (category, matched_keyword).
    Uses substring matching so partial words and phrases are caught.
    """
    desc_lower = description.lower()
    for cat, keywords in KEYWORD_RULES.items():
        for kw in keywords:
            if kw in desc_lower:
                return cat, kw
    return 'Other', None


MODEL_PATH = os.path.join(os.path.dirname(__file__), 'saved', 'categorizer.pkl')


class ExpenseCategorizer:
    MIN_SAMPLES = 20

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

    def train(self, expenses: list) -> dict:
        labeled = [
            (e.description, e.category) for e in expenses
            if e.description and e.category and e.category != 'Other'
        ]
        if len(labeled) < self.MIN_SAMPLES:
            return {'trained': False,
                    'reason': f'Need at least {self.MIN_SAMPLES} labeled expenses, got {len(labeled)}'}
        try:
            from sklearn.pipeline import Pipeline
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.linear_model import LogisticRegression
            from sklearn.model_selection import cross_val_score
            import numpy as np

            X = [d for d, _ in labeled]
            y = [c for _, c in labeled]

            pipeline = Pipeline([
                ('tfidf', TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
                ('clf',   LogisticRegression(max_iter=500, C=1.0, random_state=42))
            ])

            accuracy = None
            if len(labeled) >= 50:
                scores   = cross_val_score(pipeline, X, y, cv=3, scoring='accuracy')
                accuracy = float(np.mean(scores))

            pipeline.fit(X, y)
            self._model   = pipeline
            self._trained = True

            os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
            joblib.dump(pipeline, MODEL_PATH)

            return {'trained': True, 'samples': len(labeled), 'accuracy': accuracy}
        except Exception as ex:
            return {'trained': False, 'reason': str(ex)}

    def predict(self, description: str) -> dict:
        if self._trained and self._model:
            try:
                cat        = self._model.predict([description])[0]
                proba      = self._model.predict_proba([description])
                confidence = float(max(proba[0]))
                _, kw      = _keyword_classify(description)

                if confidence >= 0.4:
                    return {'category': cat, 'method': 'ml',
                            'confidence': round(confidence, 3), 'matched_kw': kw}
                else:
                    kw_cat, kw = _keyword_classify(description)
                    return {'category': kw_cat, 'method': 'keyword_fallback',
                            'confidence': round(confidence, 3), 'matched_kw': kw}
            except Exception:
                pass

        kw_cat, kw = _keyword_classify(description)
        return {'category': kw_cat, 'method': 'keyword',
                'confidence': None, 'matched_kw': kw}

    def predict_batch(self, descriptions: list) -> list:
        return [self.predict(d) for d in descriptions]

    @property
    def is_trained(self) -> bool:
        return self._trained
