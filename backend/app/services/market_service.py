from datetime import datetime, timedelta, timezone
from typing import Protocol

import httpx
from fastapi import HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models.market import MarketCompany, MarketLocation, MarketSkillDemand, MarketSnapshot
from app.schemas.resume import MarketInsight, MarketSkill

CACHE_TTL = timedelta(hours=24)


class ProviderMarketData(BaseModel):
    open_positions: int = Field(ge=0)
    trend: str
    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str = "USD"
    locations: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    companies: list[str] = Field(default_factory=list)
    entry_share: int | None = None
    senior_share: int | None = None
    source: str
    estimated: bool


class JobMarketProvider(Protocol):
    def get_role_market(self, role: str, region: str) -> ProviderMarketData: ...


class HttpJobMarketProvider:
    """Adapter for an operator-configured jobs API returning ProviderMarketData JSON."""
    def __init__(self, url: str, api_key: str):
        self.url = url
        self.api_key = api_key

    def get_role_market(self, role: str, region: str) -> ProviderMarketData:
        try:
            response = httpx.get(
                self.url,
                params={"role": role, "region": region},
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=5.0,
            )
            response.raise_for_status()
            return ProviderMarketData.model_validate(response.json())
        except (httpx.HTTPError, ValueError):
            raise HTTPException(503, "Job market provider is unavailable.")


class EstimatedSampleProvider:
    """Small illustrative dataset, explicitly not a live job count or hiring feed."""
    def get_role_market(self, role: str, region: str) -> ProviderMarketData:
        role_text = role.casefold()
        if any(term in role_text for term in ("finance", "account", "analyst")):
            skills = ["Excel", "Financial Modeling", "Data Analysis", "Forecasting", "Communication"]
            salary = (52000, 108000)
        elif any(term in role_text for term in ("hr", "human resource", "recruit")):
            skills = ["Recruiting", "Talent Acquisition", "Employee Relations", "Communication", "Excel"]
            salary = (45000, 92000)
        elif any(term in role_text for term in ("market", "sales", "customer")):
            skills = ["Communication", "Data Analysis", "CRM", "Campaign Management", "Negotiation"]
            salary = (48000, 105000)
        elif any(term in role_text for term in ("design", "ux", "ui")):
            skills = ["Figma", "User Research", "UI/UX", "Communication", "Data Analysis"]
            salary = (55000, 115000)
        elif any(term in role_text for term in ("health", "nurs", "clinical")):
            skills = ["Patient Care", "Clinical Documentation", "Communication", "HIPAA", "Leadership"]
            salary = (50000, 110000)
        elif any(term in role_text for term in ("operation", "supply", "project")):
            skills = ["Project Management", "Operations", "Excel", "Data Analysis", "Leadership"]
            salary = (50000, 108000)
        else:
            skills = ["Python", "SQL", "Communication", "Project Management", "Data Analysis"]
            salary = (60000, 125000)
        return ProviderMarketData(
            open_positions=1250,
            trend="stable",
            salary_min=salary[0],
            salary_max=salary[1],
            salary_currency="USD",
            locations=[region if region != "Global" else "North America", "Europe", "Asia-Pacific"],
            skills=skills,
            companies=[],
            entry_share=38,
            senior_share=62,
            source="AI-KLARITY illustrative sample dataset (estimated; not live)",
            estimated=True,
        )


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def _make_provider() -> JobMarketProvider:
    if settings.JOB_MARKET_API_KEY and settings.JOB_MARKET_API_URL:
        return HttpJobMarketProvider(settings.JOB_MARKET_API_URL, settings.JOB_MARKET_API_KEY)
    return EstimatedSampleProvider()


def get_market_insight(db: Session, role: str, region: str = "Global") -> MarketInsight:
    role = " ".join(role.strip().split())[:160]
    region = " ".join(region.strip().split())[:100] or "Global"
    if not role:
        raise HTTPException(422, "Target role is required.")
    key = role.casefold()
    snapshot = (
        db.query(MarketSnapshot)
        .options(joinedload(MarketSnapshot.skills), joinedload(MarketSnapshot.locations), joinedload(MarketSnapshot.companies))
        .filter(MarketSnapshot.role_key == key, MarketSnapshot.region == region)
        .first()
    )
    now = datetime.now(timezone.utc)
    if snapshot and _utc(snapshot.expires_at) > now:
        return _to_insight(snapshot)

    provider = _make_provider()
    try:
        data = provider.get_role_market(role, region)
    except HTTPException:
        if snapshot:
            # Stale cached data is still labeled estimated/source with original timestamp.
            return _to_insight(snapshot)
        data = EstimatedSampleProvider().get_role_market(role, region)

    if snapshot:
        snapshot.source = data.source
        snapshot.estimated = data.estimated
        snapshot.open_positions = data.open_positions
        snapshot.trend = data.trend
        snapshot.salary_min = data.salary_min
        snapshot.salary_max = data.salary_max
        snapshot.salary_currency = data.salary_currency
        snapshot.entry_share = data.entry_share
        snapshot.senior_share = data.senior_share
        snapshot.last_updated = now
        snapshot.expires_at = now + CACHE_TTL
        snapshot.skills.clear()
        snapshot.locations.clear()
        snapshot.companies.clear()
    else:
        snapshot = MarketSnapshot(
            role_key=key, region=region, source=data.source, estimated=data.estimated,
            open_positions=data.open_positions, trend=data.trend,
            salary_min=data.salary_min, salary_max=data.salary_max,
            salary_currency=data.salary_currency, entry_share=data.entry_share,
            senior_share=data.senior_share, last_updated=now, expires_at=now + CACHE_TTL,
        )
        db.add(snapshot)
    snapshot.skills = [MarketSkillDemand(skill=name, demand_rank=index + 1) for index, name in enumerate(data.skills[:10])]
    snapshot.locations = [MarketLocation(location=name, demand_rank=index + 1) for index, name in enumerate(data.locations[:10])]
    snapshot.companies = [MarketCompany(company=name, demand_rank=index + 1) for index, name in enumerate(data.companies[:10])]
    db.commit()
    db.refresh(snapshot)
    db.query(MarketSnapshot).options(joinedload(MarketSnapshot.skills), joinedload(MarketSnapshot.locations), joinedload(MarketSnapshot.companies)).filter(
        MarketSnapshot.id == snapshot.id
    ).populate_existing().first()
    return MarketInsight(
        role=role, region=region, source=data.source, estimated=data.estimated,
        last_updated=now, open_positions=data.open_positions, trend=data.trend,
        salary_min=data.salary_min, salary_max=data.salary_max,
        salary_currency=data.salary_currency,
        top_locations=data.locations,
        most_requested_skills=[MarketSkill(skill=name, demand_rank=i + 1) for i, name in enumerate(data.skills[:10])],
        top_companies=data.companies,
        companies_note="No company-level hiring data is included in this sample/provider response." if not data.companies else "Company names returned by configured provider.",
        entry_share=data.entry_share, senior_share=data.senior_share,
    )


def _to_insight(snapshot: MarketSnapshot) -> MarketInsight:
    return MarketInsight(
        role=snapshot.role_key.title(), region=snapshot.region, source=snapshot.source,
        estimated=snapshot.estimated, last_updated=_utc(snapshot.last_updated),
        open_positions=snapshot.open_positions, trend=snapshot.trend,
        salary_min=snapshot.salary_min, salary_max=snapshot.salary_max,
        salary_currency=snapshot.salary_currency,
        top_locations=[item.location for item in sorted(snapshot.locations, key=lambda row: row.demand_rank)],
        most_requested_skills=[MarketSkill(skill=item.skill, demand_rank=item.demand_rank)
                               for item in sorted(snapshot.skills, key=lambda row: row.demand_rank)],
        top_companies=[item.company for item in sorted(snapshot.companies, key=lambda row: row.demand_rank)],
        companies_note="No company-level hiring data is included in this cached response.",
        entry_share=snapshot.entry_share, senior_share=snapshot.senior_share,
    )
