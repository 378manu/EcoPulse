import sys, os
repo_root = os.path.abspath('.')
sys.path.insert(0, repo_root)

from backend.app.api.routes.v1.router import api_router

for r in api_router.routes:
    orig = getattr(r, 'original_router', None)
    if orig:
        print(f'Included router type: {type(orig).__name__}')
        print(f'  routes count: {len(orig.routes)}')
        for rr in orig.routes:
            if hasattr(rr, 'path'):
                print(f'    path={rr.path}')
    else:
        dr = getattr(r, 'path', None)
        print(f'Direct route: {dr}')