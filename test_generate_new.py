from app import app
from models import db, Booking, Showtime, User
import io, base64

with app.app_context():
    # create a dummy booking for existing user and showtime
    user = User.query.first()
    showtime = Showtime.query.first()
    b = Booking(user_id=user.id, showtime_id=showtime.id, seats='A1', total_amount=100.0, status='pending')
    db.session.add(b)
    db.session.commit()
    print('new booking id', b.id, 'status', b.status, 'qr', b.qr_code)
    # simulate payment route logic
    b.status='confirmed'
    from app import _generate_qr_for_booking
    _generate_qr_for_booking(b)
    print('after status', b.status, 'qr len', len(b.qr_code))
