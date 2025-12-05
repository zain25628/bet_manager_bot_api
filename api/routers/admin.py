from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.dependencies import get_db
from models.User import User

router = APIRouter()

@router.post("/broadcast")
def broadcast_message(message: str, db: Session = Depends(get_db)):
    # In a real implementation, this would trigger the Telegram bot to send messages
    # For the API, we might just log it or queue it
    return {"message": "Broadcast initiated", "content": message}

@router.get("/admins")
def list_admins(db: Session = Depends(get_db)):
    return db.query(User).filter(User.is_admin == True).all()

@router.post("/admins/{user_id}")
def add_admin(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_admin = True
    db.commit()
    return {"message": "Admin added"}

@router.delete("/admins/{user_id}")
def remove_admin(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_admin = False
    db.commit()
    return {"message": "Admin removed"}
