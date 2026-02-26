from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine

# create the SQLAlchemy DB object here and initialize it from the application
# to avoid circular imports between `app.py` and `models.py`.
db = SQLAlchemy()

# NOTE: database tables should be created explicitly from the application context
# e.g. in a Python shell:
#   from app import app
#   from models import db
#   with app.app_context():
#       db.create_all()

@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    except Exception:
        pass

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    password = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), default='user')
    bookings = db.relationship('Booking', backref='user', lazy=True)

class Movie(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    genre = db.Column(db.String(100))
    duration = db.Column(db.Integer)
    language = db.Column(db.String(50))
    poster = db.Column(db.String(500))
    price = db.Column(db.Float)
    release_date = db.Column(db.Date)
    status = db.Column(db.String(50))
    showtimes = db.relationship('Showtime', backref='movie', lazy=True, cascade="all, delete-orphan")

class Theater(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    total_seats = db.Column(db.Integer)
    showtimes = db.relationship('Showtime', backref='theater', lazy=True, cascade="all, delete-orphan")

class Showtime(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    movie_id = db.Column(db.Integer, db.ForeignKey('movie.id', ondelete='CASCADE'), nullable=False)
    theater_id = db.Column(db.Integer, db.ForeignKey('theater.id', ondelete='CASCADE'), nullable=False)
    show_date = db.Column(db.Date)
    show_time = db.Column(db.Time)

    bookings = db.relationship('Booking', backref='showtime', lazy=True, cascade="all, delete-orphan")

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    showtime_id = db.Column(db.Integer, db.ForeignKey('showtime.id', ondelete='CASCADE'), nullable=False)
    seats = db.Column(db.String(200))  # comma-separated
    total_amount = db.Column(db.Float)
    status = db.Column(db.String(50), default='confirmed')
    # store QR code image as base64 text so we don't regenerate on every page load
    qr_code = db.Column(db.Text)
