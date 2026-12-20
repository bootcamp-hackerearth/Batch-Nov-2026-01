from sqlalchemy import select
from sqlalchemy.orm import Session

from scheduling.api.models.provider import Provider


class ProviderService:
    def __init__(self, session: Session):
        self.session = session

    def create(self, provider: Provider) -> Provider:
        self.session.add(provider)
        self.session.commit()
        self.session.refresh(provider)
        return provider

    def get(self, provider_id: str) -> Provider | None:
        return self.session.get(Provider, provider_id)

    def get_by_user_id(self, user_id: int) -> Provider | None:
        return self.session.scalar(
            select(Provider).where(Provider.user_id == user_id)
        )

    def list(self, active_only: bool = True) -> list[Provider]:
        statement = select(Provider).order_by(Provider.name)
        if active_only:
            statement = statement.where(Provider.active.is_(True))
        return list(self.session.scalars(statement))

    def update(self, provider_id: str, **values) -> Provider | None:
        provider = self.get(provider_id)
        if provider is None:
            return None
        for key, value in values.items():
            if hasattr(provider, key):
                setattr(provider, key, value)
        self.session.commit()
        self.session.refresh(provider)
        return provider

    def delete(self, provider_id: str) -> bool:
        provider = self.get(provider_id)
        if provider is None:
            return False
        self.session.delete(provider)
        self.session.commit()
        return True
