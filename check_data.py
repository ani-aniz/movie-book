from app import app
from models import Showtime

with app.app_context():
    print('count', Showtime.query.count())
    for s in Showtime.query.limit(5):
        print(s.id, s.movie.title, s.theater.name, s.show_date, s.show_time)
