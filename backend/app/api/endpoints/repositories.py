"""Repository API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import Repository
from app.schemas.schemas import RepositoryCreate, RepositoryResponse, RepositoryUpdate

router = APIRouter(prefix="/repositories", tags=["repositories"])


@router.get("", response_model=list[RepositoryResponse])
async def list_repositories(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> list[RepositoryResponse]:
    """List repositories for the authenticated user."""
    user_id = int(current_user["sub"])
    stmt = (
        select(Repository)
        .where(Repository.owner_id == user_id)
        .order_by(Repository.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    result = await db.execute(stmt)
    repos = result.scalars().all()
    return [RepositoryResponse.model_validate(r) for r in repos]


@router.post("", response_model=RepositoryResponse, status_code=status.HTTP_201_CREATED)
async def create_repository(
    payload: RepositoryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> RepositoryResponse:
    """Register a new repository for review."""
    user_id = int(current_user["sub"])

    # Check for duplicate
    existing = await db.execute(
        select(Repository).where(Repository.github_id == payload.github_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Repository already registered",
        )

    repo = Repository(
        github_id=payload.github_id,
        full_name=payload.full_name,
        name=payload.name,
        description=payload.description,
        default_branch=payload.default_branch,
        language=payload.language,
        auto_review=payload.auto_review,
        owner_id=user_id,
        ruleset_id=payload.ruleset_id,
    )
    db.add(repo)
    await db.flush()
    return RepositoryResponse.model_validate(repo)


@router.get("/{repo_id}", response_model=RepositoryResponse)
async def get_repository(
    repo_id: int,
    db: AsyncSession = Depends(get_db),
    _current_user: dict = Depends(get_current_user),
) -> RepositoryResponse:
    """Get a single repository by ID."""
    repo = await db.get(Repository, repo_id)
    if repo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")
    return RepositoryResponse.model_validate(repo)


@router.patch("/{repo_id}", response_model=RepositoryResponse)
async def update_repository(
    repo_id: int,
    payload: RepositoryUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> RepositoryResponse:
    """Update repository settings."""
    repo = await db.get(Repository, repo_id)
    if repo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")

    user_id = int(current_user["sub"])
    if repo.owner_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(repo, field, value)

    await db.flush()
    return RepositoryResponse.model_validate(repo)


@router.delete("/{repo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_repository(
    repo_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> None:
    """Remove a repository from CodeReview AI."""
    repo = await db.get(Repository, repo_id)
    if repo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")

    user_id = int(current_user["sub"])
    if repo.owner_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")

    await db.delete(repo)
