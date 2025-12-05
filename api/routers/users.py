from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from api.dependencies import get_db
from api.schemas import UserCreate, UserResponse, LanguageEnum
from models.User import User
from models.Language import Language

router = APIRouter()

@router.post("/", response_model=UserResponse)
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.user_id == user.user_id).first()
    if db_user:
        raise HTTPException(status_code=400, detail="User already registered")
    
    # Map Pydantic Enum to SQLAlchemy Enum
    lang_map = {
        LanguageEnum.ARABIC: Language.ARABIC,
        LanguageEnum.ENGLISH: Language.ENGLISH
    }
    
    new_user = User(
        user_id=user.user_id,
        username=user.username,
        name=user.name,
        lang=lang_map.get(user.lang, Language.ARABIC)
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.patch("/{user_id}/settings")
def update_user_settings(user_id: int, lang: LanguageEnum, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    lang_map = {
        LanguageEnum.ARABIC: Language.ARABIC,
        LanguageEnum.ENGLISH: Language.ENGLISH
    }
    user.lang = lang_map[lang]
    db.commit()
    return {"message": "Settings updated"}

@router.post("/{user_id}/ban")
def ban_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_banned = True
    db.commit()
    return {"message": "User banned"}

@router.post("/{user_id}/unban")
def unban_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_banned = False
    db.commit()
    return {"message": "User unbanned"}
