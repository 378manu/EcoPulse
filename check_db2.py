from sqlalchemy import create_engine, text

engine = create_engine('postgresql+psycopg://postgres:zoro@127.0.0.1:5432/ecopulse_db')
with engine.connect() as conn:
    result = conn.execute(text("SELECT relname, relkind FROM pg_class WHERE relnamespace = 'public'::regnamespace"))
    print('Relations:', [tuple(r) for r in result.fetchall()])