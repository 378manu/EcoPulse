import sys, os
repo_root = os.path.abspath('.')
sys.path.insert(0, repo_root)
from backend.database import SessionLocal
from backend.app.models import EnvironmentalObservation, Location, DataSource
from sqlalchemy import select, func

session = SessionLocal()
try:
    total = session.execute(select(func.count()).select_from(EnvironmentalObservation)).scalar()
    print(f'Total observations: {total}')

    params = session.execute(
        select(EnvironmentalObservation.parameter_name, func.count())
        .group_by(EnvironmentalObservation.parameter_name)
    ).all()
    print('\nBy parameter:')
    for p, c in params:
        print('  %s: %s' % (p, c))

    locs = session.execute(
        select(Location.name, Location.latitude, Location.longitude, Location.city)
    ).all()
    print('\nLocations:')
    for name, lat, lon, city in locs:
        print('  %s (%s, %s, %s)' % (name, city, lat, lon))

    sources = session.execute(select(DataSource)).scalars().all()
    print('\nData sources:')
    for s in sources:
        print('  %s (%s)' % (s.name, s.provider))

    # Count observations per location via join
    obs_per_loc = session.execute(
        select(Location.id, func.count(EnvironmentalObservation.id))
        .join(EnvironmentalObservation, EnvironmentalObservation.location_id == Location.id)
        .group_by(Location.id)
    ).all()
    print('\nObs per location:')
    for loc_id, c in obs_per_loc:
        print('  loc_id=%s count=%s' % (loc_id, c))
finally:
    session.close()
