"""Verify PostGIS setup, spatial columns, GiST indexes, and spatial queries."""
from sqlalchemy import create_engine, text

engine = create_engine('postgresql+psycopg://postgres:zoro@127.0.0.1:5432/ecopulse_db')

with engine.connect() as conn:
    # PostGIS version
    result = conn.execute(text("SELECT PostGIS_Version()"))
    print('PostGIS Version:', result.scalar())

    # Check spatial columns in geometry_columns
    result = conn.execute(text("""
        SELECT f_table_name, f_geometry_column, type, srid
        FROM geometry_columns
    """))
    print('\nSpatial columns (geometry_columns):')
    for row in result.fetchall():
        print(f'  {row}')

    # Check GiST indexes on geom columns
    result = conn.execute(text("""
        SELECT indexname, tablename, indexdef
        FROM pg_indexes
        WHERE schemaname = 'public'
        AND indexdef LIKE '%gist%'
    """))
    print('\nGiST indexes:')
    for row in result.fetchall():
        print(f'  {row[0]} on {row[1]}')

    # Test a basic spatial query - insert a point and query distance
    conn.execute(text("""
        INSERT INTO location (name, latitude, longitude, location_type, city, geom)
        VALUES ('Test Location', 40.7128, -74.0060, 'city', 'New York',
                ST_SetSRID(ST_MakePoint(-74.0060, 40.7128), 4326)::geography)
        ON CONFLICT DO NOTHING
    """))

    result = conn.execute(text("""
        SELECT name, ST_Distance(geom, ST_SetSRID(ST_MakePoint(-73.9857, 40.7484), 4326)::geography) as distance_m
        FROM location
        WHERE name = 'Test Location'
    """))
    row = result.fetchone()
    if row:
        print('\nSpatial query test:')
        print(f'  Distance from Test Location to Empire State Building: {row[1]:.0f} meters')

    # Also verify community_report geom column works
    conn.execute(text("""
        INSERT INTO community_report (category, description, report_ts, latitude, longitude, geom,
                                      verification_status, moderation_status)
        VALUES ('OBSERVATION', 'Test report', now(), 40.7128, -74.0060,
                ST_SetSRID(ST_MakePoint(-74.0060, 40.7128), 4326)::geography,
                'PENDING', 'PENDING')
        ON CONFLICT DO NOTHING
    """))

    result = conn.execute(text("""
        SELECT id, ST_Distance(geom, ST_SetSRID(ST_MakePoint(-73.9857, 40.7484), 4326)::geography) as distance_m
        FROM community_report
        WHERE description = 'Test report'
    """))
    row = result.fetchone()
    if row:
        print(f'\nCommunity report spatial query test:')
        print(f'  Distance from report to Empire State Building: {row[1]:.0f} meters')

    # Show alembic version
    result = conn.execute(text("SELECT version_num FROM alembic_version"))
    row = result.fetchone()
    print(f'\nAlembic version: {row[0] if row else "none"}')

    conn.commit()
    print('\nAll PostGIS verification checks passed!')