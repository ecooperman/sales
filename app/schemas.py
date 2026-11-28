from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

ItemStatus = Literal["active", "pending", "sold", "gone"]
InquiryStatus = Literal["waiting", "scheduled", "picked_up", "passed", "no_show"]


class Me(BaseModel):
    id: int
    email: str
    is_admin: bool
    logout_url: Optional[str] = None


# --- items ---------------------------------------------------------------

class ItemCreate(BaseModel):
    title: str = Field(min_length=1)
    asking_price: Optional[int] = Field(default=None, ge=0)
    status: ItemStatus = "active"
    listing_url: Optional[str] = None
    notes: Optional[str] = None


class ItemUpdate(BaseModel):
    """Only the fields sent are changed (an explicit null clears the price, link and notes)."""

    title: Optional[str] = Field(default=None, min_length=1)
    asking_price: Optional[int] = Field(default=None, ge=0)
    status: Optional[ItemStatus] = None
    listing_url: Optional[str] = None
    notes: Optional[str] = None


class Item(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    asking_price: Optional[int] = None
    status: str
    listing_url: Optional[str] = None
    notes: Optional[str] = None
    # The queue at a glance: how many people asked, how many are still waiting, how many have a pickup time, the best offer.
    total: int = 0
    waiting: int = 0
    scheduled: int = 0
    best_offer: Optional[int] = None


# --- inquiries (the buyers) ---------------------------------------------

class InquiryCreate(BaseModel):
    buyer_name: str = Field(min_length=1)
    first_asked_at: datetime
    replied: bool = False
    offer: Optional[int] = Field(default=None, ge=0)
    status: InquiryStatus = "waiting"
    note: Optional[str] = None
    chat_url: Optional[str] = None
    thread_key: Optional[str] = None
    pickup_at: Optional[datetime] = None
    pickup_place: Optional[str] = None


class InquiryUpdate(BaseModel):
    """Only the fields sent are changed. An explicit null clears offer, note, link, pickup time and place."""

    buyer_name: Optional[str] = Field(default=None, min_length=1)
    first_asked_at: Optional[datetime] = None
    replied: Optional[bool] = None
    offer: Optional[int] = Field(default=None, ge=0)
    status: Optional[InquiryStatus] = None
    note: Optional[str] = None
    chat_url: Optional[str] = None
    pickup_at: Optional[datetime] = None
    pickup_place: Optional[str] = None


class Inquiry(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    buyer_name: str
    first_asked_at: datetime
    replied: bool
    offer: Optional[int] = None
    status: str
    note: Optional[str] = None
    chat_url: Optional[str] = None
    pickup_at: Optional[datetime] = None
    pickup_place: Optional[str] = None
    position: int = 0  # 1 = asked first, among everyone who asked about this item


class ScheduledPickup(Inquiry):
    item_title: str
    item_price: Optional[int] = None


# --- import (the extension, or a one-off load) -----------------------------

class ImportInquiry(BaseModel):
    buyer_name: str = Field(min_length=1)
    first_asked_at: datetime
    replied: bool = False
    offer: Optional[int] = Field(default=None, ge=0)
    note: Optional[str] = None
    chat_url: Optional[str] = None
    thread_key: Optional[str] = None


class ImportItem(BaseModel):
    title: str = Field(min_length=1)
    asking_price: Optional[int] = Field(default=None, ge=0)
    status: Optional[ItemStatus] = None
    listing_url: Optional[str] = None
    inquiries: List[ImportInquiry] = []


class ImportRequest(BaseModel):
    items: List[ImportItem]


class ImportResult(BaseModel):
    items_created: int
    inquiries_created: int
    inquiries_updated: int
