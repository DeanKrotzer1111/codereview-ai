"""RuleSet API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import RuleSet
from app.schemas.schemas import RuleSetCreate, RuleSetResponse, RuleSetUpdate

router = APIRouter(prefix="/rulesets", tags=["rulesets"])


@router.get("", response_model=list[RuleSetResponse])
async def list_rulesets(
    db: AsyncSession = Depends(get_db),
    _current_user: dict = Depends(get_current_user),
) -> list[RuleSetResponse]:
    """List all available rulesets."""
    result = await db.execute(select(RuleSet).order_by(RuleSet.name))
    rulesets = result.scalars().all()
    return [RuleSetResponse.model_validate(r) for r in rulesets]


@router.post("", response_model=RuleSetResponse, status_code=status.HTTP_201_CREATED)
async def create_ruleset(
    payload: RuleSetCreate,
    db: AsyncSession = Depends(get_db),
    _current_user: dict = Depends(get_current_user),
) -> RuleSetResponse:
    """Create a new review ruleset."""
    # Check name uniqueness
    existing = await db.execute(select(RuleSet).where(RuleSet.name == payload.name))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ruleset with name '{payload.name}' already exists",
        )

    ruleset = RuleSet(
        name=payload.name,
        description=payload.description,
        is_default=payload.is_default,
        categories=payload.categories,
        rules=payload.rules,
        severity_threshold=payload.severity_threshold,
        max_comments_per_file=payload.max_comments_per_file,
        max_comments_per_review=payload.max_comments_per_review,
        custom_instructions=payload.custom_instructions,
    )
    db.add(ruleset)
    await db.flush()
    return RuleSetResponse.model_validate(ruleset)


@router.get("/{ruleset_id}", response_model=RuleSetResponse)
async def get_ruleset(
    ruleset_id: int,
    db: AsyncSession = Depends(get_db),
    _current_user: dict = Depends(get_current_user),
) -> RuleSetResponse:
    """Get a single ruleset by ID."""
    ruleset = await db.get(RuleSet, ruleset_id)
    if ruleset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ruleset not found")
    return RuleSetResponse.model_validate(ruleset)


@router.patch("/{ruleset_id}", response_model=RuleSetResponse)
async def update_ruleset(
    ruleset_id: int,
    payload: RuleSetUpdate,
    db: AsyncSession = Depends(get_db),
    _current_user: dict = Depends(get_current_user),
) -> RuleSetResponse:
    """Update an existing ruleset."""
    ruleset = await db.get(RuleSet, ruleset_id)
    if ruleset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ruleset not found")

    update_data = payload.model_dump(exclude_unset=True)

    # Check name uniqueness if being changed
    if "name" in update_data and update_data["name"] != ruleset.name:
        existing = await db.execute(
            select(RuleSet).where(RuleSet.name == update_data["name"])
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Ruleset with name '{update_data['name']}' already exists",
            )

    for field, value in update_data.items():
        setattr(ruleset, field, value)

    await db.flush()
    return RuleSetResponse.model_validate(ruleset)


@router.delete("/{ruleset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_ruleset(
    ruleset_id: int,
    db: AsyncSession = Depends(get_db),
    _current_user: dict = Depends(get_current_user),
) -> None:
    """Delete a ruleset."""
    ruleset = await db.get(RuleSet, ruleset_id)
    if ruleset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ruleset not found")
    await db.delete(ruleset)
