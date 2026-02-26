from app import app
from models import db

with app.app_context():
    # sqlite-specific alteration to add qr_code column if missing
    engine = db.get_engine()
    from sqlalchemy import text
    with engine.connect() as conn:
        if engine.dialect.name == 'sqlite':
            result = conn.execute(text("PRAGMA table_info(booking)")).fetchall()
            cols = [r[1] for r in result]
            if 'qr_code' not in cols:
                conn.execute(text("ALTER TABLE booking ADD COLUMN qr_code TEXT"))
                print('Added qr_code column to booking table')
            else:
                print('qr_code column already present')
        else:
            # For other databases, let SQLAlchemy handle with create_all after manual migration.
            print('Non-sqlite database, run alembic or manual migration to add qr_code column')
