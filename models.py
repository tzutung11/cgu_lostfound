from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
CATEGORIES = ['電子產品', '證件', '錢包', '衣物', '文具', '鑰匙', '其他']

class FoundItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(40), nullable=False)
    location = db.Column(db.String(120), nullable=False)
    found_at = db.Column(db.DateTime, nullable=False)
    description = db.Column(db.Text, nullable=False)
    finder = db.Column(db.String(100), nullable=False)
    image = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(30), default='待審核', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)
    published_at = db.Column(db.DateTime)
    extended = db.Column(db.Boolean, default=False)
    review_note = db.Column(db.Text)
    claims = db.relationship('Claim', backref='item', lazy=True)

class Claim(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('found_item.id'), nullable=False)
    claimant = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    feature1 = db.Column(db.String(200), nullable=False)
    feature2 = db.Column(db.String(200), nullable=False)
    note = db.Column(db.Text)
    status = db.Column(db.String(30), default='審核中', nullable=False)
    decision_note = db.Column(db.Text)
    reviewed_at = db.Column(db.DateTime)
    collected_at = db.Column(db.DateTime)
    __table_args__ = (db.Index('one_pending_claim_per_item', 'item_id', unique=True, sqlite_where=db.text("status = '審核中'"), postgresql_where=db.text("status = '審核中'")),)

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    recipient = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

def notify(to, msg):
    db.session.add(Notification(recipient=to, message=msg))
