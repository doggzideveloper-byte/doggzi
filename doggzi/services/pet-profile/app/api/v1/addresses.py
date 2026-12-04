"""Saved addresses: logged-in customers only (guests type an address fresh each checkout)."""
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.security import AuthUser, CurrentUser
from ...db import get_db
from ...models import Address
from ...schemas.address import AddressIn, AddressOut

router = APIRouter(prefix="/addresses", tags=["addresses"])


@router.get("", response_model=list[AddressOut])
def list_addresses(user: AuthUser = CurrentUser, db: Session = Depends(get_db)) -> list[Address]:
    return db.scalars(select(Address).where(Address.owner_user_id == user.id).order_by(Address.is_default.desc(), Address.created_at.desc())).all()


@router.post("", response_model=AddressOut, status_code=status.HTTP_201_CREATED)
def create_address(body: AddressIn, user: AuthUser = CurrentUser, db: Session = Depends(get_db)) -> Address:
    if body.is_default:
        db.query(Address).filter(Address.owner_user_id == user.id, Address.is_default.is_(True)).update({"is_default": False})
    a = Address(owner_user_id=user.id, **body.model_dump())
    db.add(a)
    db.commit()
    db.refresh(a)
    return a


def _owned(db: Session, address_id: uuid.UUID, user: AuthUser) -> Address:
    a = db.scalar(select(Address).where(Address.id == address_id, Address.owner_user_id == user.id))
    if not a:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Address not found")
    return a


@router.delete("/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_address(address_id: uuid.UUID, user: AuthUser = CurrentUser, db: Session = Depends(get_db)) -> None:
    db.delete(_owned(db, address_id, user))
    db.commit()


@router.patch("/{address_id}/default", response_model=AddressOut)
def set_default(address_id: uuid.UUID, user: AuthUser = CurrentUser, db: Session = Depends(get_db)) -> Address:
    a = _owned(db, address_id, user)
    db.query(Address).filter(Address.owner_user_id == user.id, Address.is_default.is_(True)).update({"is_default": False})
    a.is_default = True
    db.commit()
    db.refresh(a)
    return a
