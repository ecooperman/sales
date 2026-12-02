from datetime import datetime

from shared_python import owned
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from .database import Base

USER_ACTIVE = "active"
USER_REMOVED = "removed"

# What is happening to the thing being sold.
ITEM_ACTIVE = "active"    # listed, taking enquiries
ITEM_PENDING = "pending"  # promised to someone, waiting for pickup
ITEM_SOLD = "sold"
ITEM_GONE = "gone"        # given away, thrown out, or taken down
ITEM_STATUSES = (ITEM_ACTIVE, ITEM_PENDING, ITEM_SOLD, ITEM_GONE)

# Where one buyer stands for one item.
WAITING = "waiting"        # asked, nothing decided
INTERESTED = "interested"  # said they want it; still in line in the order they first asked, nothing agreed yet
SCHEDULED = "scheduled"    # a pickup time is agreed
PICKED_UP = "picked_up"    # they have it
PASSED = "passed"          # you are not going with this person (taken by someone else, declined, gone quiet)
NO_SHOW = "no_show"        # they did not come
INQUIRY_STATUSES = (WAITING, INTERESTED, SCHEDULED, PICKED_UP, PASSED, NO_SHOW)


class User(Base):
    """A person with an account in this app. An administrator's account is made on first sign-in; anyone else is let in by an
    administrator (default-deny: signing in is not enough), and `status` says whether they still may. Everything below belongs to one User
    (owned.OwnedMixin), and nobody can see or change another's rows."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String, nullable=False, unique=True)
    status = Column(String, nullable=False, default=USER_ACTIVE, server_default=USER_ACTIVE)
    created_at = Column(DateTime, default=datetime.utcnow)
    # When they last used the app and on how many different (UTC) days: counts only, kept by shared_python.usage for the dashboard's stats pages.
    last_seen_at = Column(DateTime, nullable=True)
    active_days = Column(Integer, nullable=False, default=0, server_default="0")


class Item(Base, owned.OwnedMixin):
    """One thing being sold (one Marketplace listing)."""

    __tablename__ = "items"

    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    asking_price = Column(Integer, nullable=True)  # whole dollars; None = no price / free
    status = Column(String, nullable=False, default=ITEM_ACTIVE, server_default=ITEM_ACTIVE)
    listing_url = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    inquiries = relationship("Inquiry", back_populates="item", order_by="Inquiry.first_asked_at")


class Inquiry(Base, owned.OwnedMixin):
    """One person who asked about one item. The queue for an item is its inquiries in `first_asked_at` order."""

    __tablename__ = "inquiries"
    __table_args__ = (UniqueConstraint("owner_id", "thread_key", name="uq_inquiries_owner_id_thread_key"),)

    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.id"), nullable=False, index=True)
    buyer_name = Column(String, nullable=False)
    first_asked_at = Column(DateTime, nullable=False, index=True)  # when their first message arrived (local time, as Facebook shows it)
    replied = Column(Boolean, nullable=False, default=False, server_default="0")  # have you answered them at all
    offer = Column(Integer, nullable=True)  # whole dollars they offered instead of the asking price, if any
    status = Column(String, nullable=False, default=WAITING, server_default=WAITING)
    note = Column(Text, nullable=True)
    chat_url = Column(String, nullable=True)  # a link that opens the chat
    thread_key = Column(String, nullable=True)  # the chat's own id, so a repeat import updates instead of duplicating
    pickup_at = Column(DateTime, nullable=True, index=True)
    pickup_place = Column(String, nullable=True)
    # The buyer's Facebook rating as the extension last read it from their profile: the average out of 5 and how many ratings it is
    # made of. Empty when they have none (or it has not been read yet). Facebook's number, not yours, so an import replaces it.
    buyer_rating = Column(Float, nullable=True)
    buyer_rating_count = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    item = relationship("Item", back_populates="inquiries")
