from sqlalchemy import select
from sqlalchemy.orm import Session
from werkzeug.security import generate_password_hash

from scheduling.api.models.app_user import AppUser


class AppUserService:
    def __init__(self, session: Session):
        self.session = session

    def create(self, email: str, password: str, role: str) -> AppUser:
        user = AppUser(
            email=email.strip().lower(),
            password_hash=generate_password_hash(password),
            role=role,
        )
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)
        return user

    def get(self, user_id: int) -> AppUser | None:
        return self.session.get(AppUser, user_id)

    def get_by_email(self, email: str) -> AppUser | None:
        return self.session.scalar(
            select(AppUser).where(AppUser.email == email.strip().lower())
        )

    def list(self) -> list[AppUser]:
        return list(self.session.scalars(select(AppUser).order_by(AppUser.email)))

    def update(self, user_id: int, **values) -> AppUser | None:
        user = self.get(user_id)
        if user is None:
            return None
        if "password" in values:
            user.password_hash = generate_password_hash(values.pop("password"))
        for key, value in values.items():
            if hasattr(user, key):
                setattr(user, key, value)
        self.session.commit()
        self.session.refresh(user)
        return user

    def delete(self, user_id: int) -> bool:
        user = self.get(user_id)
        if user is None:
            return False
        self.session.delete(user)
        self.session.commit()
        return True
