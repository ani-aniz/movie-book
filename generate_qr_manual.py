from app import app, qrcode
from models import db, Booking
import io, base64

with app.app_context():
    b = Booking.query.first()
    print('before:', b.qr_code)
    if qrcode:
        qr_text = f"Booking:{b.id}|Movie:{b.showtime.movie.title}|Theater:{b.showtime.theater.name}|Seats:{b.seats}"
        qr_img = qrcode.make(qr_text)
        buf = io.BytesIO(); qr_img.save(buf, format='PNG'); buf.seek(0)
        b.qr_code = base64.b64encode(buf.read()).decode('ascii')
        db.session.commit()
        print('updated! length', len(b.qr_code))
