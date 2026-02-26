from app import app, db
from models import Movie, Theater, Showtime
from datetime import datetime, timedelta

with app.app_context():
    # create a theater if none exists
    t = Theater.query.filter_by(name='Main Theater').first()
    if not t:
        t = Theater(name='Main Theater', total_seats=50)
        db.session.add(t)
        db.session.commit()
        print('Created theater:', t.name)
    else:
        print('Theater exists:', t.name)

    movies = Movie.query.all()
    if not movies:
        print('No movies found in database. Run add_test_movies.py first.')
    else:
        # for each theater generate six show times per day over the next 3 days
        base_date = datetime.now().date()
        # six slots to satisfy the user's requirement
        slots = ['09:00','11:00','13:00','15:00','17:00','19:00']
        created = 0
        theaters = Theater.query.all()
        for theater in theaters:
            for movie in movies:
                for day_offset in range(0, 3):
                    show_date = base_date + timedelta(days=day_offset)
                    for tm in slots:
                        show_time = datetime.strptime(tm, '%H:%M').time()
                        exists = Showtime.query.filter_by(movie_id=movie.id, theater_id=theater.id,
                                                         show_date=show_date, show_time=show_time).first()
                        if not exists:
                            st = Showtime(movie_id=movie.id, theater_id=theater.id,
                                          show_date=show_date, show_time=show_time)
                            db.session.add(st)
                            created += 1
        db.session.commit()
        print(f'Created {created} showtimes across {len(theaters)} theater(s).')
