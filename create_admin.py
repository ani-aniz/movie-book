from app import app, db
from models import User
from werkzeug.security import generate_password_hash

with app.app_context():
    hashed = generate_password_hash('admin')
    # Remove existing admin if present
    User.query.filter_by(email='admin@movie.com').delete()
    u = User(name='Admin', email='admin@movie.com', phone="1234657890", password=hashed, role='admin')
    db.session.add(u)
    db.session.commit()
    print('Admin user created with hashed password.')
