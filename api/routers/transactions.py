from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.dependencies import get_db
from api.schemas import TransactionCreate, TransactionResponse, TransactionStatus
from models.Transaction import Transaction
from models.Currency import Currency
from datetime import datetime

router = APIRouter()

@router.post("/deposit", response_model=TransactionResponse)
def create_deposit(transaction: TransactionCreate, db: Session = Depends(get_db)):
    if transaction.type != "deposit":
        raise HTTPException(status_code=400, detail="Invalid transaction type")
        
    new_txn = Transaction(
        user_id=transaction.user_id,
        payment_method_id=transaction.payment_method_id,
        account_number=transaction.account_number,
        type="deposit",
        amount=transaction.amount,
        currency=transaction.currency,
        receipt_id=transaction.receipt_id,
        deposit_date=datetime.now(),
        status="pending"
    )
    db.add(new_txn)
    db.commit()
    db.refresh(new_txn)
    return new_txn

@router.post("/withdraw", response_model=TransactionResponse)
def create_withdraw(transaction: TransactionCreate, db: Session = Depends(get_db)):
    if transaction.type != "withdraw":
        raise HTTPException(status_code=400, detail="Invalid transaction type")
        
    new_txn = Transaction(
        user_id=transaction.user_id,
        payment_method_id=transaction.payment_method_id,
        account_number=transaction.account_number,
        type="withdraw",
        amount=transaction.amount,
        currency=transaction.currency,
        payment_info=transaction.payment_info,
        status="pending"
    )
    db.add(new_txn)
    db.commit()
    db.refresh(new_txn)
    return new_txn

@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_transaction(transaction_id: int, db: Session = Depends(get_db)):
    txn = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return txn

@router.get("/user/{user_id}", response_model=list[TransactionResponse])
def get_user_transactions(user_id: int, db: Session = Depends(get_db)):
    return db.query(Transaction).filter(Transaction.user_id == user_id).all()

@router.post("/{transaction_id}/approve")
def approve_transaction(transaction_id: int, db: Session = Depends(get_db)):
    txn = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    txn.status = "approved"
    txn.completed_at = datetime.now()
    db.commit()
    return {"message": "Transaction approved"}

@router.post("/{transaction_id}/decline")
def decline_transaction(transaction_id: int, reason: str, db: Session = Depends(get_db)):
    txn = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    txn.status = "declined"
    txn.decline_reason = reason
    txn.completed_at = datetime.now()
    db.commit()
    return {"message": "Transaction declined"}
