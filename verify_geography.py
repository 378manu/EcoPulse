"""Verify PostGIS geography columns (geometry_columns is for geometry type only)."""
from sqlalchemy import create_engine, text

engine = create_engine('postgresql+psycopg://postgres:zoro@127.0.0.1:5432/ecopulse_db')

with engine.connect() as conn:
    # geography columns are tracked in geography_columns view
    result = conn.execute(text("SELECT f_table_name, f_geography_column, type, srid FROM geography_columns"))
    print('Geography columns (geography_columns):')
    for row in result.fetchall():
        print(f'  {row}')

    # Also inspect actual column type from information_schema
    result = conn.execute(text("""
        SELECT table_name, column_name, data_type, udt_name
        FROM information_schema.columns
        WHERE column_name = 'geom'
    """))
    print('\nGeom column type info (information_schema):')
    for row in result.fetchall():
        print(f'  {row}')

    # Check PostGIS functions available
    result = conn.execute(text("SELECT proname FROM pg_proc WHERE proname IN ('st_geogfromtext','st_makeenvelope','st_dwithin')"))
    print('\nPostGIS functions available:')
    for row in result.fetchall():
        print(f'  {row[0]}')

    conn.commit()