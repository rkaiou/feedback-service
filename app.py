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