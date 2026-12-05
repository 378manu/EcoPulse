import sys, os
repo_root = os.path.abspath('.')
sys.path.insert(0, repo_root)

from backend.database import SessionLocal
from backend.app.services.geospatial.cell_service import build_cell_risk_data

session = SessionLocal()
try:
    cells = build_cell_risk_data(session, resolution=7, hours_back=24)
    print(f'Cells found: {len(cells)}')
    for h3_cell, cell_data in list(cells.items())[:3]:
        print(f'  Cell {h3_cell[:6]}...: centre ({cell_data["centre_lat"]:.4f},{cell_data["centre_lng"]:.4f})')
        print(f'    params: {list(cell_data["parameters"].keys())}')
        print(f'    air_risk: {cell_data["air_pollution_risk"] is not None}')
        print(f'    heat_risk: {cell_data["heat_stress_risk"] is not None}')
        print(f'    csi: {cell_data["compound_stress"] is not None}')
        print(f'    obs count: {cell_data["data_quality"]["total_observations"]}')
finally:
    session.close()