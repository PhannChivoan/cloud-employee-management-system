from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import AppSetting
from auth import get_current_user
import json

router = APIRouter(prefix="/settings", tags=["Settings"])

DEFAULTS = {
    "tax_rate": "15.0",
    "pay_frequency": "monthly",
    "currency": "USD",
    "pension_rate": "5.0",
    "work_start": "08:00",
    "work_end": "17:00",
    "late_threshold": "15",
    "work_days": "5",
}


def _get_all(db: Session) -> dict:
    rows = db.query(AppSetting).all()
    result = dict(DEFAULTS)
    for row in rows:
        result[row.key] = row.value
    # cast numerics
    for k in ("tax_rate", "pension_rate"):
        try:
            result[k] = float(result[k])
        except (ValueError, TypeError):
            result[k] = 0.0
    for k in ("late_threshold", "work_days"):
        try:
            result[k] = int(result[k])
        except (ValueError, TypeError):
            result[k] = 0
    return result


@router.get("/")
def get_settings(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return _get_all(db)


@router.put("/")
def update_settings(payload: dict, db: Session = Depends(get_db), _=Depends(get_current_user)):
    for key, val in payload.items():
        row = db.query(AppSetting).filter(AppSetting.key == key).first()
        if row:
            row.value = str(val)
        else:
            db.add(AppSetting(key=key, value=str(val)))
    db.commit()
    return _get_all(db)
