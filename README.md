# Movie Booking (Python/Flask)

This is a Python/Flask rewrite of the original PHP movie booking project. It mirrors the same structure and features: user registration, login, movie listings, seat selection, booking and a simple admin dashboard.

## Setup

1. **Create a virtual environment and install dependencies**
   ```bash
   python -m venv venv
   venv\Scripts\activate      # Windows
   pip install flask flask_sqlalchemy werkzeug
   # install the QR generation library (needed for ticket codes)
   pip install "qrcode[pil]"
   ```

2. **Initialize the database**
   ```python
   from app import db
   db.create_all()
   ```
   Optionally import records from the provided `movie_booking.sql` by converting it to SQLite or use MySQL by adjusting `DATABASE_URL` in `config.py`.

3. **Run the app**
   ```bash
   set FLASK_APP=app.py
   set FLASK_ENV=development
   flask run
   ```
   Open `http://localhost:5000/` in your browser.

   To add sample showtimes quickly you can execute `create_test_showtimes.py` in the
   project root.  The current version of the script will create **six show slots per day**
   for every movie in every theatre over the next three days (09:00,11:00,13:00,15:00,17:00,19:00),
   which saves you from manually clicking through the admin UI repeatedly.  Run the
   script again anytime you need to regenerate fresh sample data.

4. **Create an admin user manually**
   In Python shell:
   ```python
   from app import db
   from models import User
   u = User(name='Admin', email='admin@movie.com', password="admin", role='admin')
   db.session.add(u)
   db.session.commit()
   ```

## Converting from PHP

- Each PHP page became a Flask route in `app.py`.
- Templates are located in `templates/` using Jinja2 syntax (very similar to PHP echo statements).
- Shared CSS was copied to `static/css/style.css` so the UI remains consistent.
- Database access is handled via SQLAlchemy models defined in `models.py`.

You can extend the application by adding additional routes or refining the seat-selection JavaScript in `book_ticket.html`. The pattern illustrated above can be used to migrate the remaining PHP files (e.g. `confirm_booking.php`, `admin/manage_movie.php`, etc.).

## Notes

- This rewrite uses SQLite out of the box for simplicity; switch to MySQL by setting `DATABASE_URL`.
- Sessions are stored in Flask's secure cookie; modify `SECRET_KEY` in `config.py`.


### QR codes

The app relies on the Python `qrcode` library to generate the booking QR images.  Make sure it is installed (`pip install "qrcode[pil]"`).  The helper in `app.py` produces a coloured, high‑error‑correction
QR so it is easy to scan with modern phone cameras.  If the module is missing the ticket page will simply display *"QR generation not available"* and the
log will contain an import error.

You can customise the appearance (fill/back colour, size, logo overlays, etc.) by editing `_generate_qr_for_booking` in `app.py`.

Feel free to enhance the structure by splitting admin routes into a Blueprint and adding WTForms for form validation.
