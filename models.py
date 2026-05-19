from datetime import datetime, timezone
from database import db


class Feedback(db.Model):
    """Модель отзыва"""
    __tablename__ = 'feedbacks'

    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(50), nullable=False) # услуга / продукт / сайт
    text = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, nullable=False) # 1–5
    author_name = db.Column(db.String(100), default='Аноним') # имя или "Аноним"
    is_anonymous = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
# Валидация перед сохранением
    ALLOWED_CATEGORIES = {'услуга', 'продукт', 'сайт'}

    @staticmethod
    def validate(category: str, text: str, rating: int) -> list[str]:
        errors = []
        if category not in Feedback.ALLOWED_CATEGORIES:
            errors.append(f'Недопустимая категория: {category}')
        if not text or not text.strip():
            errors.append('Текст отзыва не может быть пустым')
        if not (1 <= rating <= 5):
            errors.append('Оценка должна быть от 1 до 5')
        return errors

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'category': self.category,
            'text': self.text,
            'rating': self.rating,
            'author': self.author_name,
            'is_anonymous': self.is_anonymous,
            'created_at': self.created_at.strftime('%d.%m.%Y %H:%M'),
        }