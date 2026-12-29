"""Hosted demo identities and dataset ownership, separate from the legacy schema."""

from sqlalchemy import BigInteger, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.core.database import Base


class WorkspaceAccount(Base):
    __tablename__ = "workspace_accounts"
    username: Mapped[str] = mapped_column(String(32), primary_key=True)
    password_hash: Mapped[str] = mapped_column(String(150), default="")


class WorkspaceSession(Base):
    __tablename__ = "workspace_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    username: Mapped[str] = mapped_column(String(32), index=True)
    expires_at: Mapped[int] = mapped_column(BigInteger, index=True)


class DatasetOwnership(Base):
    __tablename__ = "dataset_ownership"
    dataset_id: Mapped[int] = mapped_column(
        ForeignKey("datasets.id", ondelete="CASCADE"), primary_key=True
    )
    username: Mapped[str] = mapped_column(
        ForeignKey("workspace_accounts.username", ondelete="CASCADE"), index=True
    )
