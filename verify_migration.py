"""Verify migration was applied."""
from sqlalchemy import create_engine, text

engine = create_engine('postgresql+psycopg://postgres:zoro@127.0.0.1:5432/ecopulse_db')
with engine.connect() as c:
    v = c.execute(text("SELECT version_num FROM alembic_version")).fetchall()
    print('Alembic version:', v)
    cols = c.execute(text(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_name='environmental_observation' AND column_name IN ('original_unit','retrieval_ts')"
    )).fetchall()
    print('New columns:', cols)
    c.commit()