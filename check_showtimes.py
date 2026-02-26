from app import app
from models import Movie, Showtime

with app.app_context():
    movie_id = 2
    m = Movie.query.get(movie_id)
    if not m:
        print(f'Movie id {movie_id} not found')
    else:
        sts = Showtime.query.filter_by(movie_id=movie_id).all()
        print('Movie:', m.title)
        print('Showtime count:', len(sts))
        for s in sts:
            print(s.id, s.show_date, s.show_time, getattr(s.theater,'name',None))
