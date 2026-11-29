from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..deps import get_db

router = APIRouter(prefix="/api")


def _item_or_404(db: Session, item_id: int):
    item = crud.get_item(db, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


def _inquiry_or_404(db: Session, inquiry_id: int):
    person = crud.get_inquiry(db, inquiry_id)
    if person is None:
        raise HTTPException(status_code=404, detail="Buyer not found")
    return person


# --- items ---------------------------------------------------------------

@router.get("/items", response_model=List[schemas.Item])
def list_items(db: Session = Depends(get_db)):
    return crud.list_items(db)


@router.post("/items", response_model=schemas.Item, status_code=201)
def create_item(data: schemas.ItemCreate, db: Session = Depends(get_db)):
    return crud.item_summary(crud.create_item(db, data))


@router.patch("/items/{item_id}", response_model=schemas.Item)
def update_item(item_id: int, data: schemas.ItemUpdate, db: Session = Depends(get_db)):
    return crud.item_summary(crud.update_item(db, _item_or_404(db, item_id), data))


@router.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int, db: Session = Depends(get_db)):
    crud.delete_item(db, _item_or_404(db, item_id))


# --- the people who asked about an item -------------------------------------

@router.get("/items/{item_id}/inquiries", response_model=List[schemas.Inquiry])
def list_inquiries(item_id: int, db: Session = Depends(get_db)):
    return crud.list_inquiries(db, _item_or_404(db, item_id))


@router.post("/items/{item_id}/inquiries", response_model=schemas.Inquiry, status_code=201)
def create_inquiry(item_id: int, data: schemas.InquiryCreate, db: Session = Depends(get_db)):
    person = crud.create_inquiry(db, _item_or_404(db, item_id), data)
    return crud.position_of(db, person)


@router.patch("/inquiries/{inquiry_id}", response_model=schemas.Inquiry)
def update_inquiry(inquiry_id: int, data: schemas.InquiryUpdate, db: Session = Depends(get_db)):
    person = crud.update_inquiry(db, _inquiry_or_404(db, inquiry_id), data)
    return crud.position_of(db, person)


@router.delete("/inquiries/{inquiry_id}", status_code=204)
def delete_inquiry(inquiry_id: int, db: Session = Depends(get_db)):
    crud.delete_inquiry(db, _inquiry_or_404(db, inquiry_id))


# --- pickups, and loading data in ---------------------------------------------

@router.get("/schedule", response_model=List[schemas.ScheduledPickup])
def schedule(db: Session = Depends(get_db)):
    return crud.schedule(db)


@router.post("/import", response_model=schemas.ImportResult)
def import_items(data: schemas.ImportRequest, dry_run: bool = False, db: Session = Depends(get_db)):
    """`?dry_run=true` reports what the import would do and saves nothing (the extension shows it before saving)."""
    return crud.import_items(db, data, dry_run=dry_run)
