"""What the dashboard's stats pages ask this app: for each account, when they were last here and how many items and buyers they keep,
as numbers and dates only (never a title, a name or a note). Administrators only. The counts run inside `owned.unscoped()` because
every table here is private to its owner: this is the one place everyone's rows are counted together."""
from fastapi import APIRouter, Depends
from shared_python import accounts_gate, owned, usage
from sqlalchemy.orm import Session

from .. import models
from ..deps import get_db

router = APIRouter(prefix="/api/admin/stats", tags=["stats"], dependencies=[Depends(accounts_gate.require_admin)])


@router.get("")
def stats(db: Session = Depends(get_db)):
    with owned.unscoped():
        return usage.build(db, models.User, {
            "items": usage.per_user(db, models.Item.owner_id, models.Item.created_at),
            "buyers": usage.per_user(db, models.Inquiry.owner_id, models.Inquiry.first_asked_at),
        })
