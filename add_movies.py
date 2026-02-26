from app import app, db
from models import Movie
from datetime import date

with app.app_context():
    # Now Showing
    movies = [
        Movie(title="Avengers: Infinity War", genre="Action/Sci-Fi", duration=181, language="English", poster="https://i.pinimg.com/1200x/ef/89/2a/ef892aac40941346249903e5e42d53b8.jpg", price=250, release_date=date(2019, 4, 26), status="now_showing"),
        Movie(title="Avengers: Endgame", genre="Action/Sci-Fi", duration=169, language="Hindi", poster="https://i.pinimg.com/1200x/91/e8/b2/91e8b28b4cb04f5bd07d7fcd3bf08e16.jpg", price=200, release_date=date(2023, 9, 7), status="now_showing"),
        Movie(title="Leo", genre="Action/Drama", duration=164, language="Tamil", poster="https://i.pinimg.com/736x/d8/fe/f1/d8fef12a7a882c14407449dc8247320f.jpg", price=220, release_date=date(2023, 10, 19), status="now_showing"),
        Movie(title="Inception", genre="Sci-Fi/Thriller", duration=148, language="English", poster="https://i.pinimg.com/1200x/b0/ae/a4/b0aea49646879a043ad9f6ec3002e99f.jpg", price=180, release_date=date(2010, 7, 16), status="now_showing"),
    ]
    # Coming Soon
    movies += [
        Movie(title="Deadpool 3", genre="Action/Comedy", duration=120, language="English", poster="https://i.pinimg.com/736x/c0/f7/46/c0f7463cbb7e433d7c6f6068bc74b196.jpg", price=260, release_date=date(2026, 5, 1), status="coming_soon"),
        Movie(title="Little heart", genre="Romance/Comedy", duration=170, language="Telugu", poster="https://i.pinimg.com/736x/20/fd/83/20fd83ee79151c1080b559455d45c7f1.jpg", price=210, release_date=date(2026, 8, 15), status="coming_soon"),
        Movie(title="Avengers: Doomsday", genre="Action/Sci-Fi", duration=140, language="English", poster="https://i.pinimg.com/736x/b0/c3/0a/b0c30a33c9a9a9aa9ed4d63d7d22a191.jpg", price=230, release_date=date(2026, 10, 4), status="coming_soon"),
    ]
    db.session.bulk_save_objects(movies)
    db.session.commit()
    print("Movies added!")
