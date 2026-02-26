from app import app, qrcode
from models import db, Booking
import io, base64

with app.app_context():
    bookings = Booking.query.all()
    for b in bookings:
        print('booking', b.id, 'has qr_code', bool(b.qr_code))
        if not b.qr_code and qrcode:
            qr_text = f"Booking:{b.id}|Movie:{b.showtime.movie.title}|Theater:{b.showtime.theater.name}|Seats:{b.seats}"
            qr_img = qrcode.make(qr_text)
            buf = io.BytesIO(); qr_img.save(buf, format='PNG'); buf.seek(0)
            b.qr_code = base64.b64encode(buf.read()).decode('ascii')
            db.session.commit()
            print('  generated for', b.id)
    print('done')
