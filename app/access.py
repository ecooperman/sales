"""Who may use this app, and whose data they see.

For now only administrators (ADMIN_EMAILS) have an account: this is a private sales tracker, so there is no Users page and
nobody else can be let in. An administrator's account is made on their first sign-in. Anyone else gets "none" and is refused.

shared_python.accounts_gate wraps the WHOLE app: every page, API route and file refuses anyone without an account, and runs
each request inside that person's scope, so every database read and write is filtered to them below the routes' own code
(shared_python.owned).

Nothing calls this app (the Chrome extension, when it exists, signs in as the person like a browser), so there is no
machine-to-machine exception."""
from typing import Union

from shared_python import accounts_gate, usage
from shared_python.accounts_gate import Account

from . import config, crud
from .database import SessionLocal

PUBLIC_PATHS = ()
seen = usage.LastSeen(SessionLocal, app="sales")  # when each person was last here, for the dashboard's stats pages


def account_for(email: str) -> Union[Account, str]:
    """This person's account in the app: administrators always have one (made on first sign-in); anyone else has none."""
    if email not in config.ADMIN_EMAILS:
        return "none"
    with SessionLocal() as db:
        user = crud.get_or_create_user(db, email)
        return Account(id=user.id, email=user.email, is_admin=True)


def install(app) -> None:
    accounts_gate.install(
        app,
        account_for=account_for,
        dev_user_email=config.DEV_USER_EMAIL,
        public_paths=PUBLIC_PATHS,
        seen=seen,
    )
