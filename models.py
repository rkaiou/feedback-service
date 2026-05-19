from datetime import datetime, timezone
from database import db


class Feedback(db.Model):
    """Модель отзыва"""
    __tablename__ = 'feedbacks'

    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(50), nullable=False)        # услуга / продукт / сайт
    text = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, nullable=False)              # 1–5
    author_name = db.Column(db.String(100), default='Аноним')   # имя или "Аноним"
    is_anonymous = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))