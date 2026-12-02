from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

ItemStatus = Literal["active", "pending", "sold", "gone"]
InquiryStatus = Literal["waiting", "interested", "scheduled", "picked_up", "passed", "no_show"]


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
    # The queue at a glance: how many people asked, how many said they want it, how many are still waiting, how many have a pickup
    # time, the best offer.
    total: int = 0
    interested: int = 0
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
    buyer_rating: Optional[float] = None  # Facebook's average out of 5, when the buyer has one
    buyer_rating_count: Optional[int] = None  # how many ratings it is made of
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
    # Both or neither: the buyer's Facebook rating, sent only when the extension read one.
    buyer_rating: Optional[float] = Field(default=None, ge=0, le=5)
    buyer_rating_count: Optional[int] = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _both_or_neither(self):
        if (self.buyer_rating is None) != (self.buyer_rating_count is None):
            raise ValueError("buyer_rating and buyer_rating_count go together")
        return self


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


class UserOut(BaseModel):
    id: int
    email: str
    status: str
    is_admin: bool = False


class UserAdd(BaseModel):
    email: str = Field(min_length=3, max_length=254)


class UserStatus(BaseModel):
    status: Literal["active", "removed"]
