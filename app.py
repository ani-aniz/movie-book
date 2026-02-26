from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import os
from datetime import datetime, time, timedelta
import io
import base64
try:
    import qrcode
except Exception:
    qrcode = None
try:
    import requests
except Exception:
    requests = None

app = Flask(__name__)
app.config.from_object('config.Config')

# make session cookies persistent by default (6 minutes)
app.permanent_session_lifetime = timedelta(minutes=6)

# import the DB object and models from `models.py` (db is created there)
from models import db, User, Movie, Showtime, Booking, Theater

# initialize the DB with this Flask app
db.init_app(app)

# ensure database tables exist whenever the application is initialized
with app.app_context():
    db.create_all()

# helpers

def is_logged_in():
    return 'user_id' in session


def _generate_qr_for_booking(b):
    """Ensure the given booking has a qr_code value stored.

    When the QR library is available we build a fairly modern-looking
    code (dark blue fill, rounded borders, high error correction) that
    can be embedded in the ticket UI.  This helper is idempotent; if the
    booking already has a value or ``qrcode`` wasn't imported it simply
    returns without doing anything.
    """
    if not qrcode or not b or b.qr_code:
        # nothing to do, either the module is missing or we already have a
        # QR stored
        return

    try:
        qr_text = (
            f"Booking:{b.id}|Movie:{b.showtime.movie.title}" \
            f"|Theater:{b.showtime.theater.name}|Seats:{b.seats}"
        )

        # build a styled QR code rather than rely on the bare ``make``
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=8,
            border=4,
        )
        qr.add_data(qr_text)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#1e3a8a", back_color="white").convert("RGB")

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        b.qr_code = base64.b64encode(buf.read()).decode("ascii")
        db.session.commit()
    except Exception:
        app.logger.exception('Failed to generate QR for booking %s', getattr(b, 'id', None))


def is_admin():
    return session.get('role') == 'admin'


# make helper functions available in Jinja templates
@app.context_processor
def utility_processor():
    return dict(is_logged_in=is_logged_in, is_admin=is_admin)


@app.route('/')
def index():
    now_showing = Movie.query.filter_by(status='now_showing').order_by(Movie.release_date.desc()).all()
    coming_soon = Movie.query.filter_by(status='coming_soon').order_by(Movie.release_date.asc()).all()
    return render_template('index.html', now_showing=now_showing, coming_soon=coming_soon)


# new user-facing showtimes listing per theatre and day
@app.route('/showtimes')
def public_showtimes():
    theaters = Theater.query.order_by(Theater.name.asc()).all()
    theater_id = request.args.get('theater_id', type=int)
    date_str = request.args.get('date')
    selected_theater = None
    selected_date = None
    showtimes = []
    showtimes_by_movie = {}

    if theater_id:
        selected_theater = Theater.query.get_or_404(theater_id)
        from datetime import date as _date
        today = _date.today()
        if date_str:
            try:
                selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            except Exception:
                selected_date = today
        else:
            selected_date = today
        # always build 7-day window starting from selected_date
        date_list = [(selected_date + timedelta(days=i)) for i in range(0,7)]
        first = date_list[0]
        last = date_list[-1]
        showtimes = (Showtime.query
                     .filter(Showtime.theater_id==theater_id,
                             Showtime.show_date>=first,
                             Showtime.show_date<=last)
                     .order_by(Showtime.show_date.asc(), Showtime.show_time.asc())
                     .all())

        # group by movie and date
        showtimes_by_movie = {}
        for s in showtimes:
            mdict = showtimes_by_movie.setdefault(s.movie, {})
            mdict.setdefault(s.show_date, []).append(s)

    return render_template('showtimes.html',
                           theaters=theaters,
                           selected_theater=selected_theater,
                           selected_date=selected_date,
                           date_list=date_list if theater_id else None,
                           showtimes=showtimes,
                           showtimes_by_movie=showtimes_by_movie)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if is_logged_in():
        return redirect(url_for('index'))

    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip()
        phone = request.form.get('phone', '').strip()
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
        else:
            existing = User.query.filter_by(email=email).first()
            if existing:
                flash('Email already registered!', 'danger')
            else:
                hashed = generate_password_hash(password)
                user = User(name=name, email=email, phone=phone, password=hashed, role='user')
                db.session.add(user)
                db.session.commit()
                flash('Registration successful! Please login.', 'success')
                return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if is_logged_in():
        return redirect(url_for('index'))

    if request.method == 'POST':
        email = request.form['email'].strip()
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['name'] = user.name
            session['email'] = user.email
            session['role'] = user.role
            # keep session persistent across browser refreshes
            session.permanent = True
            session.modified = True
            if user.role == 'admin':
                return redirect(url_for('admin_index'))
            else:
                return redirect(url_for('index'))
        else:
            flash('Invalid email or password!', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# additional routes (movie_details, book_ticket, confirm_booking, my_bookings, admin pages) would follow similar patterns

@app.route('/movie/<int:movie_id>')
def movie_details(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    theater_id = request.args.get('theater_id', type=int)
    date_str = request.args.get('date')

    selected_theater = None
    selected_date = None
    showtimes = []
    theaters = []

    if theater_id:
        # user has chosen a theater, show times for that movie/theater over the week
        selected_theater = Theater.query.get_or_404(theater_id)
        today = datetime.today().date()
        if date_str:
            try:
                selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            except Exception:
                selected_date = today
        else:
            selected_date = today
        date_list = [(selected_date + timedelta(days=i)) for i in range(0,7)]
        first = date_list[0]
        last = date_list[-1]
        showtimes = (Showtime.query
                     .filter(Showtime.movie_id==movie_id,
                             Showtime.theater_id==theater_id,
                             Showtime.show_date>=first,
                             Showtime.show_date<=last)
                     .order_by(Showtime.show_date.asc(), Showtime.show_time.asc())
                     .all())
        # nested grouping
        showtimes_grouped = {}
        for s in showtimes:
            date_dict = showtimes_grouped.setdefault(s.show_date, [])
            date_dict.append(s)
    else:
        # initial view: list theaters that have at least one showtime for this movie
        theaters = (Theater.query
                    .join(Showtime)
                    .filter(Showtime.movie_id == movie_id)
                    .distinct()
                    .order_by(Theater.name.asc())
                    .all())

    return render_template('movie_details.html',
                           movie=movie,
                           theaters=theaters,
                           selected_theater=selected_theater,
                           selected_date=selected_date,
                           date_list=date_list if theater_id else None,
                           showtimes_grouped=showtimes_grouped if theater_id else None)

@app.route('/book/<int:showtime_id>', methods=['GET', 'POST'])
def book_ticket(showtime_id):
    if not is_logged_in():
        return redirect(url_for('login'))
    showtime = Showtime.query.get_or_404(showtime_id)
    # calculate booked seats
    booked = []
    for b in Booking.query.filter_by(showtime_id=showtime_id, status='confirmed').all():
        booked += b.seats.split(',') if b.seats else []

    if request.method == 'POST':
        seats = request.form.get('seats', '')
        amount = float(request.form.get('total_amount') or 0)
        # create booking as pending and redirect to payment
        booking = Booking(user_id=session['user_id'], showtime_id=showtime_id,
                          seats=seats, total_amount=amount, status='pending')
        db.session.add(booking)
        db.session.commit()
        return redirect(url_for('pay', booking_id=booking.id))

    return render_template('book_ticket.html', showtime=showtime, booked=booked)

@app.route('/my-bookings')
def my_bookings():
    if not is_logged_in():
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    bookings = user.bookings
    bookings_with_qr = []
    for b in bookings:
        # prefer the stored value; regenerate only if missing
        qr_img_b64 = b.qr_code
        if not qr_img_b64 and qrcode:
            # helper will generate and persist a nicely styled QR code
            _generate_qr_for_booking(b)
            qr_img_b64 = b.qr_code
        bookings_with_qr.append({'booking': b, 'qr_img_b64': qr_img_b64})

    return render_template('my_bookings.html', bookings_with_qr=bookings_with_qr)

# admin blueprint could be added for movie management, showtimes, etc. Example stub:
@app.route('/admin')
def admin_index():
    if not is_admin():
        return redirect(url_for('login'))
    movies = Movie.query.all()
    return render_template('admin/admin_index.html', movies=movies)

@app.route('/admin/edit/<int:movie_id>', methods=['GET', 'POST'])
def edit_movie(movie_id):
    if not is_admin():
        return redirect(url_for('login'))
    movie = Movie.query.get_or_404(movie_id)
    
    if request.method == 'POST':
        movie.title = request.form['title']
        movie.genre = request.form['genre']
        movie.duration = request.form['duration']
        movie.language = request.form['language']
        movie.poster = request.form['poster']
        movie.price = float(request.form['price'])
        movie.status = request.form['status']
        db.session.commit()
        flash('Movie updated successfully!', 'success')
        return redirect(url_for('admin_index'))
    
    return render_template('admin/edit_movie.html', movie=movie)

@app.route('/admin/delete/<int:movie_id>', methods=['POST'])
def delete_movie(movie_id):
    if not is_admin():
        return redirect(url_for('login'))
    movie = Movie.query.get_or_404(movie_id)
    # Delete all showtimes related to this movie first
    for showtime in movie.showtimes:
        db.session.delete(showtime)
    db.session.delete(movie)
    db.session.commit()
    flash('Movie deleted successfully!', 'success')
    return redirect(url_for('admin_index'))

@app.route('/admin/add', methods=['GET', 'POST'])
def add_movie():
    if not is_admin():
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        title = request.form['title'].strip()
        genre = request.form['genre'].strip()
        duration = int(request.form['duration']) if request.form['duration'] else None
        language = request.form['language'].strip()
        poster = request.form['poster'].strip()
        price = float(request.form['price'])
        status = request.form['status']
        
        if not title:
            flash('Movie title is required!', 'danger')
        else:
            movie = Movie(title=title, genre=genre, duration=duration, 
                         language=language, poster=poster, price=price, status=status)
            db.session.add(movie)
            db.session.commit()
            flash('Movie added successfully!', 'success')
            return redirect(url_for('admin_index'))
    
    return render_template('admin/add_movie.html')

@app.route('/admin/theaters')
def admin_theaters():
    if not is_admin():
        return redirect(url_for('login'))
    theaters = Theater.query.all()
    return render_template('admin/theaters.html', theaters=theaters)


@app.route('/admin/theaters/add', methods=['GET', 'POST'])
def add_theater():
    if not is_admin():
        return redirect(url_for('login'))
    if request.method == 'POST':
        name = request.form['name'].strip()
        total_seats = int(request.form['total_seats']) if request.form.get('total_seats') else None
        if not name:
            flash('Theater name is required!', 'danger')
        else:
            t = Theater(name=name, total_seats=total_seats)
            db.session.add(t)
            db.session.commit()
            flash('Theater added successfully!', 'success')
            return redirect(url_for('admin_theaters'))
    return render_template('admin/add_theater.html')


@app.route('/admin/showtimes/add', methods=['GET', 'POST'])
def add_showtime():
    if not is_admin():
        return redirect(url_for('login'))
    movies = Movie.query.all()
    theaters = Theater.query.all()
    if request.method == 'POST':
        movie_id = int(request.form['movie_id'])
        theater_id = int(request.form['theater_id'])
        show_date_str = request.form['show_date']
        show_time_str = request.form['show_time']
        try:
            show_date = datetime.strptime(show_date_str, '%Y-%m-%d').date()
            show_time = datetime.strptime(show_time_str, '%H:%M').time()
        except Exception:
            flash('Invalid date or time format.', 'danger')
            return render_template('admin/add_showtime.html', movies=movies, theaters=theaters)

        st = Showtime(movie_id=movie_id, theater_id=theater_id, show_date=show_date, show_time=show_time)
        db.session.add(st)
        db.session.commit()
        flash('Showtime added successfully!', 'success')
        return redirect(url_for('admin_index'))

    return render_template('admin/add_showtime.html', movies=movies, theaters=theaters)

# more admin routes (manage_movie, view_bookings, etc.) would be added here


@app.route('/admin/showtimes')
def admin_showtimes():
    if not is_admin():
        return redirect(url_for('login'))
    showtimes = Showtime.query.order_by(Showtime.show_date.asc(), Showtime.show_time.asc()).all()
    return render_template('admin/showtimes.html', showtimes=showtimes)


@app.route('/admin/showtimes/edit/<int:showtime_id>', methods=['GET', 'POST'])
def edit_showtime(showtime_id):
    if not is_admin():
        return redirect(url_for('login'))
    st = Showtime.query.get_or_404(showtime_id)
    movies = Movie.query.all()
    theaters = Theater.query.all()
    if request.method == 'POST':
        st.movie_id = int(request.form['movie_id'])
        st.theater_id = int(request.form['theater_id'])
        try:
            st.show_date = datetime.strptime(request.form['show_date'], '%Y-%m-%d').date()
            st.show_time = datetime.strptime(request.form['show_time'], '%H:%M').time()
        except Exception:
            flash('Invalid date or time format.', 'danger')
            return render_template('admin/edit_showtime.html', showtime=st, movies=movies, theaters=theaters)
        db.session.commit()
        flash('Showtime updated successfully!', 'success')
        return redirect(url_for('admin_showtimes'))
    return render_template('admin/edit_showtime.html', showtime=st, movies=movies, theaters=theaters)


@app.route('/admin/showtimes/delete/<int:showtime_id>', methods=['POST'])
def delete_showtime(showtime_id):
    if not is_admin():
        return redirect(url_for('login'))
    st = Showtime.query.get_or_404(showtime_id)
    db.session.delete(st)
    db.session.commit()
    flash('Showtime deleted.', 'success')
    return redirect(url_for('admin_showtimes'))


@app.route('/admin/theaters/edit/<int:theater_id>', methods=['GET', 'POST'])
def edit_theater(theater_id):
    if not is_admin():
        return redirect(url_for('login'))
    t = Theater.query.get_or_404(theater_id)
    if request.method == 'POST':
        t.name = request.form['name'].strip()
        t.total_seats = int(request.form['total_seats']) if request.form.get('total_seats') else None
        db.session.commit()
        flash('Theater updated successfully!', 'success')
        return redirect(url_for('admin_theaters'))
    return render_template('admin/edit_theater.html', theater=t)


@app.route('/admin/theaters/delete/<int:theater_id>', methods=['POST'])
def delete_theater(theater_id):
    if not is_admin():
        return redirect(url_for('login'))
    t = Theater.query.get_or_404(theater_id)
    db.session.delete(t)
    db.session.commit()
    flash('Theater deleted.', 'success')
    return redirect(url_for('admin_theaters'))


@app.route('/booking/<int:booking_id>')
def booking_detail(booking_id):
    b = Booking.query.get_or_404(booking_id)
    # ensure only owner or admin can view
    if not is_logged_in() or (session.get('user_id') != b.user_id and not is_admin()):
        return redirect(url_for('login'))

    # prefer stored qr_code to avoid regeneration
    qr_img_b64 = b.qr_code
    if not qr_img_b64 and qrcode:
        _generate_qr_for_booking(b)
        qr_img_b64 = b.qr_code

    return render_template('booking_detail.html', booking=b, qr_img_b64=qr_img_b64)


@app.route('/pay/<int:booking_id>', methods=['GET', 'POST'])
def pay(booking_id):
    b = Booking.query.get_or_404(booking_id)
    # only owner can pay
    if not is_logged_in() or session.get('user_id') != b.user_id:
        return redirect(url_for('login'))

    if request.method == 'POST':
        # simulate payment processing (replace with real gateway)
        card = request.form.get('card')
        name = request.form.get('name')
        # basic validation
        if not card or not name:
            flash('Card details required.', 'danger')
            return render_template('payment.html', booking=b)

        b.status = 'confirmed'
        # generate and persist QR so it's immediately available
        _generate_qr_for_booking(b)
        flash('Payment successful! Booking confirmed.', 'success')
        return redirect(url_for('booking_detail', booking_id=b.id))

    return render_template('payment.html', booking=b)


@app.route('/create_razorpay_order/<int:booking_id>', methods=['POST'])
def create_razorpay_order(booking_id):
    if requests is None:
        return {'error': 'requests library not installed on server'}, 500
    b = Booking.query.get_or_404(booking_id)
    key_id = app.config.get('RAZORPAY_KEY_ID')
    key_secret = app.config.get('RAZORPAY_KEY_SECRET')
    if not key_id or not key_secret:
        return {'error': 'Razorpay keys not configured'}, 400

    amount_paise = int((b.total_amount or 0) * 100)
    payload = {'amount': amount_paise, 'currency': 'INR', 'receipt': f'booking_{b.id}', 'payment_capture': 1}
    try:
        resp = requests.post('https://api.razorpay.com/v1/orders', auth=(key_id, key_secret), json=payload, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        app.logger.exception('Razorpay order creation failed')
        return {'error': str(e)}, 500


# simple helper route that a client-side razorpay integration can call once
# the payment is captured.  It mirrors the logic used by the PayPal return
# handler so that the booking status is updated and a QR code is generated.
@app.route('/razorpay_capture/<int:booking_id>', methods=['POST'])
def razorpay_capture(booking_id):
    b = Booking.query.get_or_404(booking_id)
    if not is_logged_in() or session.get('user_id') != b.user_id:
        return {'error': 'unauthorized'}, 403

    # in a real app you'd verify the Razorpay signature here; we just accept
    # the request for demo purposes.
    b.status = 'confirmed'
    db.session.commit()
    _generate_qr_for_booking(b)
    return {'success': True}


@app.route('/create_paypal_order/<int:booking_id>', methods=['POST'])
def create_paypal_order(booking_id):
    if requests is None:
        return {'error': 'requests library not installed on server'}, 500
    b = Booking.query.get_or_404(booking_id)
    client = app.config.get('PAYPAL_CLIENT_ID')
    secret = app.config.get('PAYPAL_SECRET')
    env = app.config.get('PAYPAL_ENV', 'sandbox')
    if not client or not secret:
        return {'error': 'PayPal keys not configured'}, 400

    base = 'https://api-m.paypal.com' if env == 'live' else 'https://api-m.sandbox.paypal.com'
    # get access token
    try:
        t = requests.post(f'{base}/v1/oauth2/token', auth=(client, secret), data={'grant_type':'client_credentials'}, timeout=10)
        t.raise_for_status()
        access = t.json().get('access_token')
        headers = {'Authorization': f'Bearer {access}', 'Content-Type': 'application/json'}
        order_payload = {
            'intent': 'CAPTURE',
            'purchase_units': [{'amount': {'currency_code': 'INR', 'value': f"{(b.total_amount or 0):.2f}"}}],
            'application_context': {'return_url': url_for('paypal_return', booking_id=b.id, _external=True), 'cancel_url': url_for('pay', booking_id=b.id, _external=True)}
        }
        o = requests.post(f'{base}/v2/checkout/orders', headers=headers, json=order_payload, timeout=10)
        o.raise_for_status()
        return o.json()
    except Exception as e:
        app.logger.exception('PayPal order creation failed')
        return {'error': str(e)}, 500


@app.route('/paypal_return')
def paypal_return():
    # PayPal redirects back with token=orderID and PayerID sometimes; capture the order
    order_id = request.args.get('token')
    booking_id = request.args.get('booking_id') or request.args.get('custom')
    client = app.config.get('PAYPAL_CLIENT_ID')
    secret = app.config.get('PAYPAL_SECRET')
    env = app.config.get('PAYPAL_ENV', 'sandbox')
    if not client or not secret or not order_id:
        flash('PayPal capture failed (missing data).', 'danger')
        return redirect(url_for('my_bookings'))
    base = 'https://api-m.paypal.com' if env == 'live' else 'https://api-m.sandbox.paypal.com'
    try:
        t = requests.post(f'{base}/v1/oauth2/token', auth=(client, secret), data={'grant_type':'client_credentials'}, timeout=10)
        t.raise_for_status()
        access = t.json().get('access_token')
        headers = {'Authorization': f'Bearer {access}', 'Content-Type': 'application/json'}
        cap = requests.post(f'{base}/v2/checkout/orders/{order_id}/capture', headers=headers, timeout=10)
        cap.raise_for_status()
        # mark booking confirmed if booking_id provided
        if booking_id:
            try:
                b = Booking.query.get(int(booking_id))
                if b:
                    b.status = 'confirmed'
                    db.session.commit()
                    # also ensure QR is generated for the captured order
                    _generate_qr_for_booking(b)
            except Exception:
                app.logger.exception('Failed to mark booking confirmed after PayPal')
        flash('Payment captured via PayPal.', 'success')
        return redirect(url_for('my_bookings'))
    except Exception as e:
        app.logger.exception('PayPal capture failed')
        flash('PayPal capture failed: ' + str(e), 'danger')
        return redirect(url_for('pay', booking_id=booking_id or 0))

if __name__ == '__main__':
    # create database tables if they don't exist
    from models import db
    with app.app_context():
        db.create_all()
    app.run(debug=True,port=5001)