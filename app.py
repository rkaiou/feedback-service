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

# История

@app.route('/history')
def history():
    """
    Фильтры через query-параметры:
      ?category=продукт&rating=5&date_from=2024-01-01&date_to=2024-12-31&page=1
    """
    query = Feedback.query

    # фильтр: категория
    cat = request.args.get('category')
    if cat and cat in Feedback.ALLOWED_CATEGORIES:
        query = query.filter_by(category=cat)

    # фильтр: рейтинг
    rating = request.args.get('rating', type=int)
    if rating and 1 <= rating <= 5:
        query = query.filter_by(rating=rating)

    # фильтр: дата ОТ
    date_from = request.args.get('date_from')
    if date_from:
        try:
            dt = datetime.strptime(date_from, '%Y-%m-%d').replace(tzinfo=timezone.utc)
            query = query.filter(Feedback.created_at >= dt)
        except ValueError:
            pass

    # фильтр: дата ДО
    date_to = request.args.get('date_to')
    if date_to:
        try:
            dt = datetime.strptime(date_to, '%Y-%m-%d').replace(tzinfo=timezone.utc) + timedelta(days=1)
            query = query.filter(Feedback.created_at < dt)
        except ValueError:
            pass

    # сортировка: новые первыми
    sort = request.args.get('sort', 'date_desc')
    if sort == 'rating_desc':
        query = query.order_by(Feedback.rating.desc(), Feedback.created_at.desc())
    elif sort == 'rating_asc':
        query = query.order_by(Feedback.rating.asc(), Feedback.created_at.desc())
    else:
        query = query.order_by(Feedback.created_at.desc())

    # пагинация
    page = request.args.get('page', 1, type=int)
    per_page = 10
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return render_template(
        'history.html',
        feedbacks=pagination.items,
        pagination=pagination,
        filters=request.args,
    )

# Статистика

@app.route('/stats')
def stats():
    now = datetime.now(timezone.utc)
    day_ago = now - timedelta(days=1)
    week_ago = now - timedelta(weeks=1)
    month_ago = now - timedelta(days=30)

    total = Feedback.query.count()
    avg_all = db.session.query(func.avg(Feedback.rating)).scalar()
    avg_all = round(avg_all, 2) if avg_all else 0

    count_day = Feedback.query.filter(Feedback.created_at >= day_ago).count()
    count_week = Feedback.query.filter(Feedback.created_at >= week_ago).count()
    count_month = Feedback.query.filter(Feedback.created_at >= month_ago).count()

    # средний рейтинг по категориям
    cat_stats = (
        db.session.query(
            Feedback.category,
            func.count(Feedback.id).label('cnt'),
            func.round(func.avg(Feedback.rating), 2).label('avg_r'),
        )
        .group_by(Feedback.category)
        .order_by(func.count(Feedback.id).desc())
        .all()
    )

    # распределение оценок
    rating_dist = (
        db.session.query(Feedback.rating, func.count(Feedback.id))
        .group_by(Feedback.rating)
        .order_by(Feedback.rating)
        .all()
    )
    rating_dist_dict = {r: c for r, c in rating_dist}

    return render_template(
        'stats.html',
        total=total,
        avg_all=avg_all,
        count_day=count_day,
        count_week=count_week,
        count_month=count_month,
        cat_stats=cat_stats,
        rating_dist={i: rating_dist_dict.get(i, 0) for i in range(1, 6)},
    )
# API (JSON)

@app.route('/api/feedbacks', methods=['GET'])
def api_feedbacks():
    """Все отзывы в JSON — для внешних интеграций"""
    items = Feedback.query.order_by(Feedback.created_at.desc()).limit(100).all()
    return jsonify([f.to_dict() for f in items])


@app.route('/api/feedbacks', methods=['POST'])
def api_create_feedback():
    """Создать отзыв через API"""
    data = request.get_json(force=True)
    category = data.get('category', '')
    text = data.get('text', '')
    rating = int(data.get('rating', 0))
    is_anonymous = data.get('anonymous', False)
    author = 'Аноним' if is_anonymous else data.get('author', 'Аноним')

    errors = Feedback.validate(category, text, rating)
    if errors:
        return jsonify({'errors': errors}), 400

    fb = Feedback(category=category, text=text, rating=rating,
                  author_name=author, is_anonymous=is_anonymous)
    db.session.add(fb)
    db.session.commit()
    return jsonify(fb.to_dict()), 201


@app.route('/api/stats')
def api_stats():
    now = datetime.now(timezone.utc)
    avg = db.session.query(func.avg(Feedback.rating)).scalar()
    return jsonify({
        'total': Feedback.query.count(),
        'avg_rating': round(avg, 2) if avg else 0,
        'today': Feedback.query.filter(Feedback.created_at >= now - timedelta(days=1)).count(),
        'week': Feedback.query.filter(Feedback.created_at >= now - timedelta(weeks=1)).count(),
    })


# Запуск

if __name__ == '__main__':
    app.run(debug=True, port=5000)