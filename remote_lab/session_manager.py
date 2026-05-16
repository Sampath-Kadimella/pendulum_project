from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from models import Session as DBSession
from models import Queue


SESSION_DURATION_MINUTES = 20


def get_active_session(db: Session):

    return db.query(DBSession).filter(
        DBSession.is_active == True
    ).first()


def create_session(db: Session, user_id: int):

    start = datetime.utcnow()

    end = start + timedelta(
        minutes=SESSION_DURATION_MINUTES
    )

    new_session = DBSession(
        user_id=user_id,
        start_time=start,
        end_time=end,
        is_active=True
    )

    db.add(new_session)

    db.commit()

    db.refresh(new_session)

    return new_session


def add_to_queue(db: Session, user_id: int):

    existing = db.query(Queue).filter(
        Queue.user_id == user_id,
        Queue.status == "waiting"
    ).first()

    if existing:
        return existing

    q = Queue(user_id=user_id)

    db.add(q)

    db.commit()

    db.refresh(q)

    return q


def release_expired_sessions(db: Session):

    active = get_active_session(db)

    if active:

        if datetime.utcnow() >= active.end_time:

            active.is_active = False

            db.commit()

            next_user = db.query(Queue).filter(
                Queue.status == "waiting"
            ).order_by(Queue.joined_at).first()

            if next_user:

                next_user.status = "done"

                db.commit()

                create_session(db, next_user.user_id)