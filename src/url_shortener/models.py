from sqlalchemy import String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class URL(Base):
    __tablename__ = "urls"
    id: Mapped[int] = mapped_column(primary_key=True)
    short_form: Mapped[str | None]
    full_form_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    full_form: Mapped[str] = mapped_column(String(2048))
