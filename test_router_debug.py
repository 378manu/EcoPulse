import sys, os
repo_root = os.path.abspath('.')
sys.path.insert(0, repo_root)

from fastapi import APIRouter
from backend.app.api.routes.v1.environmental_risk import router as er_router

new_router = APIRouter()
new_router.include_router(er_router)
print("After include_router (no prefix):")
for r in new_router.routes:
    print(f"  {type(r).__name__}: {getattr(r, 'path', None)}")

new_router2 = APIRouter()
new_router2.include_router(er_router, prefix="/test")
print()
print("After include_router (prefix=/test):")
for r in new_router2.routes:
    print(f"  {type(r).__name__}: {getattr(r, 'path', None)}")