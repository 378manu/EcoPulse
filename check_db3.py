from sqlalchemy import create_engine, text

engine = create_engine('postgresql+psycopg://postgres:zoro@127.0.0.1:5432/ecopulse_db')
with engine.connect() as conn:
    # Check alembic version
    result = conn.execute(text("SELECT version_num FROM alembic_version"))
    print('Alembic version:', [r[0] for r in result.fetchall()])
    # Check all tables
    result = conn.execute(text("SELECT tablename FROM pg_tables WHERE schemaname='public'"))
    print('Tables:', [r[0] for r in result.fetchall()])