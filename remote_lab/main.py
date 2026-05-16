from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from jose import jwt, JWTError

from database import SessionLocal, engine
from models import Base, User
from schemas import UserCreate, LoginData

from auth import (
    hash_password,
    verify_password,
    create_access_token,
    SECRET_KEY,
    ALGORITHM
)

from session_manager import (
    get_active_session,
    create_session,
    add_to_queue,
    release_expired_sessions
)

Base.metadata.create_all(bind=engine)

app = FastAPI()


def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


@app.get("/")
def root():

    return {"message": "Remote Lab Backend Running"}


@app.post("/register")
def register(user: UserCreate, db: Session = Depends(get_db)):

    existing = db.query(User).filter(
        User.username == user.username
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Username already exists"
        )

    new_user = User(
        username=user.username,
        password=hash_password(user.password)
    )

    db.add(new_user)

    db.commit()

    db.refresh(new_user)

    return {"message": "User registered"}


@app.post("/login")
def login(data: LoginData, db: Session = Depends(get_db)):

    user = db.query(User).filter(
        User.username == data.username
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid username"
        )

    if not verify_password(data.password, user.password):
        raise HTTPException(
            status_code=401,
            detail="Invalid password"
        )

    token = create_access_token(
        {"sub": user.username}
    )

    return {
        "access_token": token,
        "token_type": "bearer"
    }


def get_current_user(token: str, db: Session):

    try:

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        username = payload.get("sub")

        if username is None:
            return None

        user = db.query(User).filter(
            User.username == username
        ).first()

        return user

    except JWTError:
        return None


@app.post("/request-control")
def request_control(
    token: str,
    db: Session = Depends(get_db)
):

    release_expired_sessions(db)

    user = get_current_user(token, db)

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )

    active = get_active_session(db)

    if active:

        if active.user_id == user.id:
            return {
                "message": "You already control system"
            }

        add_to_queue(db, user.id)

        return {
            "message": "Added to queue"
        }

    session = create_session(db, user.id)

    return {
        "message": "Access granted",
        "session_end": session.end_time
    }


@app.get("/current-session")
def current_session(db: Session = Depends(get_db)):

    release_expired_sessions(db)

    active = get_active_session(db)

    if not active:
        return {
            "message": "No active session"
        }

    return {
        "user_id": active.user_id,
        "start_time": active.start_time,
        "end_time": active.end_time
    }