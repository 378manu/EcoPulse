from sqlalchemy import create_engine, text

engine = create_engine('postgresql+psycopg://postgres:zoro@127.0.0.1:5432/ecopulse_db')
with engine.connect() as conn:
    result = conn.execute(text("SELECT tablename FROM pg_tables WHERE schemaname='public'"))
    print('Tables:', [r[0] for r in result.fetchall()])
    result = conn.execute(text("SELECT indexname FROM pg_indexes WHERE schemaname='public'"))
    print('Indexes:', [r[0] for r in result.fetchall()])
    result = conn.execute(text("SELECT PostGIS_Version()"))
    print('PostGIS:', result.scalar())