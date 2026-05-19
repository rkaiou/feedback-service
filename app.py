from datetime import datetime, timedelta, timezone
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from sqlalchemy import func

from database import db, init_db
from models import Feedback

app = Flask(__name__)
app.secret_key = 'super-secret-change-me'

init_db(app)


# Страницы

@app.route('/')
def index():
    """Главная — последние 5 отзывов + мини-статистика"""
    recent = Feedback.query.order_by(Feedback.created_at.desc()).limit(5).all()
    total = Feedback.query.count()
    avg = db.session.query(func.avg(Feedback.rating)).scalar()
    avg_rating = round(avg, 1) if avg else 0
    return render_template('index.html', recent=recent, total=total, avg_rating=avg_rating)
# Отправка отзыва

@app.route('/submit', methods=['GET', 'POST'])
def submit():
    if request.method == 'GET':
        return render_template('submit.html')

    # сбор данных
    category = request.form.get('category', '').strip()
    text = request.form.get('text', '').strip()
    rating = int(request.form.get('rating', 0))
    is_anonymous = 'anonymous' in request.form
    author_name = 'Аноним' if is_anonymous else request.form.get('author', '').strip() or 'Аноним'

    # валидация
    errors = Feedback.validate(category, text, rating)
    if errors:
        for e in errors:
            flash(e, 'danger')
        return render_template('submit.html'), 400

    # сохранение
    fb = Feedback(
        category=category,
        text=text,
        rating=rating,
        author_name=author_name,
        is_anonymous=is_anonymous,
    )
    db.session.add(fb)
    db.session.commit()

    flash('Спасибо за ваш отзыв!', 'success')
    return redirect(url_for('index'))