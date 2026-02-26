from app import app
from models import Booking

with app.app_context():
    b = Booking.query.get(3)
    print('qr_code repr:', repr(b.qr_code))
    print('length:', len(b.qr_code) if b.qr_code else None)
    print('status:', b.status)
