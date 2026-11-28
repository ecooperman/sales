"""Load an import file (the same shape as POST /api/import) straight into one person's account, for a one-off load.

    venv/bin/python -m app.load_json seed/marketplace-2026-11-28.json you@example.com

Safe to repeat (see crud.import_items). Run from the app's folder so the right database file is used (on the droplet:
/opt/apps/sales, as the deploy user). The file is NOT in git (it names buyers): keep it in `seed/`, which is ignored."""
import json
import sys

from shared_python import owned

from . import crud, schemas
from .database import SessionLocal


def main(path: str, email: str) -> None:
    payload = schemas.ImportRequest.model_validate(json.load(open(path)))
    with owned.unscoped(), SessionLocal() as db:
        user = crud.get_or_create_user(db, email)
        user_id = user.id
    with owned.scope(user_id), SessionLocal() as db:
        print(crud.import_items(db, payload))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
