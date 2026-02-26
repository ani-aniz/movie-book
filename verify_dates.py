from app import app
from models import Showtime, Theater
from datetime import date, timedelta
from collections import defaultdict

with app.app_context():
    t = Theater.query.first()
    today = date.today()
    date_list = [today + timedelta(days=i) for i in range(7)]
    shows = Showtime.query.filter(Showtime.theater_id==t.id,
                                  Showtime.show_date>=date_list[0],
                                  Showtime.show_date<=date_list[-1]).all()
    grouped = defaultdict(lambda: defaultdict(list))
    for s in shows:
        grouped[s.movie.title][s.show_date].append(s)
    print('theater', t.name, 'dates', [d.isoformat() for d in date_list])
    for movie, daymap in grouped.items():
        print(movie)
        for d in date_list:
            print(' ', d, len(daymap.get(d,[])))
