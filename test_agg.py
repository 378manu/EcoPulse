import sys, os
repo_root = os.path.abspath('.')
sys.path.insert(0, repo_root)
from backend.database import SessionLocal
from backend.app.services.aggregation import aggregate_observations

session = SessionLocal()
try:
    agg = aggregate_observations(session, resolution=7, hours_back=24)
    print(f'Number of cells: {len(agg)}')
    for h3_cell, params in agg.items():
        print(f'Cell {h3_cell}:')
        for param, cell_agg in params.items():
            print(f'  {param}: count={cell_agg.count}, mean={cell_agg.mean:.4f}, median={cell_agg.median:.4f}, min={cell_agg.minimum:.4f}, max={cell_agg.maximum:.4f}')
            print(f'    oldest={cell_agg.oldest_ts}, newest={cell_agg.newest_ts}')
finally:
    session.close()