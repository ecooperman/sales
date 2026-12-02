from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from . import models, schemas

# Fields that may never be set to null (the rest may be cleared by sending null).
_REQUIRED_ITEM = {"title", "status"}
_REQUIRED_INQUIRY = {"buyer_name", "first_asked_at", "replied", "status"}


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


# --- accounts ------------------------------------------------------------

def get_or_create_user(db: Session, email: str) -> models.User:
    """An administrator's account, made the first time they sign in."""
    email = normalize_email(email)
    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        user = models.User(email=email)
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def get_user_by_email(db: Session, email: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.email == normalize_email(email)).first()


def get_user(db: Session, user_id: int) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.id == user_id).first()


def list_users(db: Session) -> List[models.User]:
    return db.query(models.User).order_by(func.lower(models.User.email)).all()


def add_user(db: Session, email: str):
    """Let someone in (an administrator's decision). Returns (user, changed): a person whose access was removed is
    restored, and someone who already has access is left as they are."""
    user = get_user_by_email(db, email)
    if user is not None:
        restored = user.status != models.USER_ACTIVE
        user.status = models.USER_ACTIVE
        db.commit()
        return user, restored
    user = models.User(email=normalize_email(email))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user, True


def set_user_status(db: Session, user: models.User, status: str) -> models.User:
    user.status = status
    db.commit()
    return user


# --- items ---------------------------------------------------------------

def _summary(item: models.Item) -> schemas.Item:
    people = list(item.inquiries)
    offers = [p.offer for p in people if p.offer is not None and p.status not in (models.PASSED,)]
    return schemas.Item(
        id=item.id,
        title=item.title,
        asking_price=item.asking_price,
        status=item.status,
        listing_url=item.listing_url,
        notes=item.notes,
        total=len(people),
        interested=sum(1 for p in people if p.status == models.INTERESTED),
        waiting=sum(1 for p in people if p.status == models.WAITING),
        scheduled=sum(1 for p in people if p.status == models.SCHEDULED),
        best_offer=max(offers) if offers else None,
    )


def list_items(db: Session) -> List[schemas.Item]:
    items = db.query(models.Item).order_by(models.Item.id).all()
    rank = {models.ITEM_ACTIVE: 0, models.ITEM_PENDING: 1, models.ITEM_SOLD: 2, models.ITEM_GONE: 3}
    items.sort(key=lambda i: (rank.get(i.status, 9), -len(i.inquiries), i.title.lower()))
    return [_summary(i) for i in items]


def get_item(db: Session, item_id: int) -> Optional[models.Item]:
    return db.query(models.Item).filter(models.Item.id == item_id).first()


def create_item(db: Session, data: schemas.ItemCreate) -> models.Item:
    item = models.Item(**data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_item(db: Session, item: models.Item, data: schemas.ItemUpdate) -> models.Item:
    for key, value in data.model_dump(exclude_unset=True).items():
        if value is None and key in _REQUIRED_ITEM:
            continue
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


def delete_item(db: Session, item: models.Item) -> None:
    for person in list(item.inquiries):
        db.delete(person)
    db.delete(item)
    db.commit()


def item_summary(item: models.Item) -> schemas.Item:
    return _summary(item)


# --- inquiries -----------------------------------------------------------

def _with_positions(people: List[models.Inquiry]) -> List[schemas.Inquiry]:
    """The queue: first to ask first (ties broken by arrival order in the database)."""
    ordered = sorted(people, key=lambda p: (p.first_asked_at, p.id))
    return [schemas.Inquiry.model_validate(p).model_copy(update={"position": n}) for n, p in enumerate(ordered, start=1)]


def list_inquiries(db: Session, item: models.Item) -> List[schemas.Inquiry]:
    return _with_positions(list(item.inquiries))


def get_inquiry(db: Session, inquiry_id: int) -> Optional[models.Inquiry]:
    return db.query(models.Inquiry).filter(models.Inquiry.id == inquiry_id).first()


def position_of(db: Session, inquiry: models.Inquiry) -> schemas.Inquiry:
    people = db.query(models.Inquiry).filter(models.Inquiry.item_id == inquiry.item_id).all()
    return next(p for p in _with_positions(people) if p.id == inquiry.id)


def create_inquiry(db: Session, item: models.Item, data: schemas.InquiryCreate) -> models.Inquiry:
    person = models.Inquiry(item_id=item.id, **data.model_dump())
    db.add(person)
    db.commit()
    db.refresh(person)
    return person


def update_inquiry(db: Session, person: models.Inquiry, data: schemas.InquiryUpdate) -> models.Inquiry:
    changes = data.model_dump(exclude_unset=True)
    for key, value in changes.items():
        if value is None and key in _REQUIRED_INQUIRY:
            continue
        setattr(person, key, value)
    # Dropping the pickup time puts a scheduled person back in the queue; a time on a waiting or interested person schedules them.
    if "pickup_at" in changes and "status" not in changes:
        if person.pickup_at is None and person.status == models.SCHEDULED:
            person.status = models.WAITING
        elif person.pickup_at is not None and person.status in (models.WAITING, models.INTERESTED):
            person.status = models.SCHEDULED
    db.commit()
    db.refresh(person)
    return person


def delete_inquiry(db: Session, person: models.Inquiry) -> None:
    db.delete(person)
    db.commit()


def schedule(db: Session) -> List[schemas.ScheduledPickup]:
    """Everyone with a pickup time that is still to come or just passed without being marked, soonest first."""
    people = (
        db.query(models.Inquiry)
        .filter(models.Inquiry.pickup_at.isnot(None), models.Inquiry.status.in_([models.SCHEDULED, models.NO_SHOW]))
        .order_by(models.Inquiry.pickup_at, models.Inquiry.id)
        .all()
    )
    out = []
    for p in people:
        base = schemas.Inquiry.model_validate(p).model_dump()
        out.append(schemas.ScheduledPickup(**base, item_title=p.item.title, item_price=p.item.asking_price))
    return out


# --- import --------------------------------------------------------------

def import_items(db: Session, payload: schemas.ImportRequest, dry_run: bool = False) -> schemas.ImportResult:
    """Load items and the people who asked about them, safe to repeat: an item is matched by its title, a person by
    their chat id (`thread_key`) when there is one, else by name and first-message time. Seeing a person again only
    adds what Facebook knows (that you replied, an offer where none is recorded yet, the link, the buyer's rating, which the
    latest reading replaces): it never overwrites
    what you set here (status, notes, pickup, an offer already on file). The one thing it does move is the time they first
    asked, and only EARLIER: a first reading made from a chat whose start had not loaded gave a later time than the truth, and
    the queue goes by that time. With `dry_run` nothing is saved: the counts say
    what a real import would do."""
    items_created = inquiries_created = inquiries_updated = 0
    for entry in payload.items:
        item = db.query(models.Item).filter(models.Item.title == entry.title).first()
        if item is None:
            item = models.Item(title=entry.title, asking_price=entry.asking_price, status=entry.status or models.ITEM_ACTIVE,
                               listing_url=entry.listing_url)
            db.add(item)
            db.flush()
            items_created += 1
        else:
            if entry.asking_price is not None and item.asking_price is None:
                item.asking_price = entry.asking_price
            if entry.listing_url and not item.listing_url:
                item.listing_url = entry.listing_url
        for ask in entry.inquiries:
            person = None
            if ask.thread_key:
                person = db.query(models.Inquiry).filter(models.Inquiry.thread_key == ask.thread_key).first()
            if person is None:
                person = (
                    db.query(models.Inquiry)
                    .filter(models.Inquiry.item_id == item.id, models.Inquiry.buyer_name == ask.buyer_name,
                            models.Inquiry.first_asked_at == ask.first_asked_at)
                    .first()
                )
            if person is None:
                db.add(models.Inquiry(item_id=item.id, **ask.model_dump()))
                inquiries_created += 1
            else:
                if ask.replied:
                    person.replied = True
                if ask.offer is not None and person.offer is None:
                    person.offer = ask.offer
                if ask.chat_url:
                    person.chat_url = ask.chat_url
                if ask.buyer_rating is not None:  # Facebook's number: the latest reading replaces the last
                    person.buyer_rating = ask.buyer_rating
                    person.buyer_rating_count = ask.buyer_rating_count
                if ask.thread_key and not person.thread_key:
                    person.thread_key = ask.thread_key
                if ask.first_asked_at < person.first_asked_at:  # an earlier first message is the truth; a later one never moves them down
                    person.first_asked_at = ask.first_asked_at
                inquiries_updated += 1
        db.flush()
    if dry_run:
        db.rollback()
    else:
        db.commit()
    return schemas.ImportResult(items_created=items_created, inquiries_created=inquiries_created, inquiries_updated=inquiries_updated)
