from fastapi import APIRouter, HTTPException

from backend.brokers.registry import list_brokers
from backend.dependencies import CurrentUser, DbSession
from backend.models import Account
from backend.schemas import AccountCreate, AccountOut, SyncResult
from backend.services.encryption import encrypt_credentials
from backend.services.sync import sync_account

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.get("", response_model=list[AccountOut])
def list_accounts(user: CurrentUser, db: DbSession) -> list[Account]:
    return db.query(Account).filter(Account.user_id == user.id).order_by(Account.id).all()


@router.post("", response_model=AccountOut, status_code=201)
def create_account(payload: AccountCreate, user: CurrentUser, db: DbSession) -> Account:
    if payload.broker.lower() not in list_brokers():
        raise HTTPException(status_code=400, detail=f"Unsupported broker: {payload.broker}")

    creds = {
        "username": payload.credentials.username,
        "password": payload.credentials.password,
        "int_account": payload.credentials.int_account,
    }

    account = Account(
        user_id=user.id,
        broker=payload.broker.lower(),
        account_name=payload.account_name,
        credentials_encrypted=encrypt_credentials(creds),
        broker_account_id=str(payload.credentials.int_account) if payload.credentials.int_account else None,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


@router.get("/{account_id}", response_model=AccountOut)
def get_account(account_id: int, user: CurrentUser, db: DbSession) -> Account:
    account = _get_user_account(db, user.id, account_id)
    return account


@router.delete("/{account_id}", status_code=204)
def delete_account(account_id: int, user: CurrentUser, db: DbSession) -> None:
    account = _get_user_account(db, user.id, account_id)
    db.delete(account)
    db.commit()


@router.post("/{account_id}/sync", response_model=SyncResult)
def sync_broker_account(account_id: int, user: CurrentUser, db: DbSession) -> SyncResult:
    account = _get_user_account(db, user.id, account_id)
    try:
        result = sync_account(db, account)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return SyncResult(**result)


def _get_user_account(db: DbSession, user_id: int, account_id: int) -> Account:
    account = (
        db.query(Account)
        .filter(Account.id == account_id, Account.user_id == user_id)
        .first()
    )
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return account
