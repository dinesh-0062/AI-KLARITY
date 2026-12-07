from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class MarketSnapshot(Base):
    __tablename__ = "market_snapshots"
    __table_args__ = (UniqueConstraint("role_key", "region", name="uq_market_role_region"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    role_key: Mapped[str] = mapped_column(String(160), nullable=False)
    region: Mapped[str] = mapped_column(String(100), default="Global", nullable=False)
    source: Mapped[str] = mapped_column(String(200), nullable=False)
    estimated: Mapped[bool] = mapped_column(default=True, nullable=False)
    open_positions: Mapped[int] = mapped_column(Integer, nullable=False)
    trend: Mapped[str] = mapped_column(String(20), nullable=False)
    salary_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    salary_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    salary_currency: Mapped[str] = mapped_column(String(8), default="USD", nullable=False)
    entry_share: Mapped[int | None] = mapped_column(Integer, nullable=True)
    senior_share: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    skills: Mapped[list["MarketSkillDemand"]] = relationship(cascade="all, delete-orphan", back_populates="snapshot")
    locations: Mapped[list["MarketLocation"]] = relationship(cascade="all, delete-orphan", back_populates="snapshot")
    companies: Mapped[list["MarketCompany"]] = relationship(cascade="all, delete-orphan", back_populates="snapshot")


class MarketSkillDemand(Base):
    __tablename__ = "market_skill_demands"
    id: Mapped[int] = mapped_column(primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("market_snapshots.id", ondelete="CASCADE"), index=True)
    skill: Mapped[str] = mapped_column(String(120), nullable=False)
    demand_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[MarketSnapshot] = relationship(back_populates="skills")


class MarketLocation(Base):
    __tablename__ = "market_locations"
    id: Mapped[int] = mapped_column(primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("market_snapshots.id", ondelete="CASCADE"), index=True)
    location: Mapped[str] = mapped_column(String(120), nullable=False)
    demand_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[MarketSnapshot] = relationship(back_populates="locations")


class MarketCompany(Base):
    __tablename__ = "market_companies"
    id: Mapped[int] = mapped_column(primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("market_snapshots.id", ondelete="CASCADE"), index=True)
    company: Mapped[str] = mapped_column(String(160), nullable=False)
    demand_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[MarketSnapshot] = relationship(back_populates="companies")
