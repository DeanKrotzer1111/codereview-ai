"""Authentication endpoints (GitHub OAuth flow)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    exchange_code_for_token,
    get_github_user,
)
from app.models.models import User
from app.schemas.schemas import TokenResponse, UserLogin, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/login")
async def github_login(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    """Return the GitHub OAuth authorization URL."""
    url = (
        f"https://github.com/login/oauth/authorize"
        f"?client_id={settings.github_client_id}"
        f"&scope=repo,read:user,user:email"
    )
    return {"url": url}


@router.post("/callback", response_model=TokenResponse)
async def github_callback(
    payload: UserLogin,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    """Exchange GitHub OAuth code for a JWT access token."""
    # Exchange code for GitHub token
    token_data = await exchange_code_for_token(payload.code, settings)
    gh_access_token = token_data.get("access_token")
    if not gh_access_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to obtain GitHub access token",
        )

    # Fetch GitHub user profile
    gh_user = await get_github_user(gh_access_token)

    # Find or create user
    stmt = select(User).where(User.github_id == gh_user["id"])
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            github_id=gh_user["id"],
            username=gh_user["login"],
            email=gh_user.get("email"),
            avatar_url=gh_user.get("avatar_url"),
            access_token=gh_access_token,
        )
        db.add(user)
        await db.flush()
    else:
        user.access_token = gh_access_token
        user.avatar_url = gh_user.get("avatar_url")
        if gh_user.get("email"):
            user.email = gh_user["email"]

    # Create our JWT
    jwt_token = create_access_token(
        data={"sub": str(user.id), "username": user.username, "github_id": user.github_id},
        settings=settings,
    )

    return TokenResponse(
        access_token=jwt_token,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: dict = Depends(
        __import__("app.core.security", fromlist=["get_current_user"]).get_current_user
    ),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Return the authenticated user's profile."""
    user = await db.get(User, int(current_user["sub"]))
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserResponse.model_validate(user)
