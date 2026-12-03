from sqlalchemy import create_engine, text

engine = create_engine('postgresql+psycopg://postgres:zoro@127.0.0.1:5432/ecopulse_db')
with engine.connect() as conn:
    # Check all indexes
    result = conn.execute(text(
        "SELECT indexname, indexdef FROM pg_indexes WHERE schemaname='public' ORDER BY indexname"
    ))
    print('All indexes:')
    for r in result.fetchall():
        print(f'  {r[0]}: {r[1][:100]}')
    # Check all tables
    result = conn.execute(text(
        "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename"
    ))
    print('\nAll tables:')
    for r in result.fetchall():
        print(f'  {r[0]}')