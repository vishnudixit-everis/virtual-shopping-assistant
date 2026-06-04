"""
User Endpoints
"""
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user_id, RoleChecker
from app.schemas.user import (
    UserResponse, UserUpdate, UserPreferenceCreate, UserPreferenceResponse,
    UserActivityResponse
)
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
async def get_me(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Get current user profile.
    """
    from app.models.user import User
    
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user


@router.put("/me", response_model=UserResponse)
async def update_me(
    user_update: UserUpdate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Update current user profile.
    """
    from app.models.user import User
    
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Update fields
    update_data = user_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)
    
    await db.commit()
    await db.refresh(user)
    
    return user


@router.get("/me/preferences", response_model=UserPreferenceResponse)
async def get_preferences(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Get user style preferences.
    """
    from app.models.user import UserPreference
    
    result = await db.execute(
        select(UserPreference).where(UserPreference.user_id == user_id)
    )
    preferences = result.scalar_one_or_none()
    
    if not preferences:
        # Return default preferences
        return UserPreferenceResponse(
            id=0,
            user_id=user_id,
            preferred_styles=[],
            preferred_colors=[],
            preferred_brands=[],
            size_top="M",
            size_bottom="32",
            size_shoe="10",
            price_range_min=0,
            price_range_max=500,
            sustainability_preference=False,
        )
    
    return preferences


@router.put("/me/preferences", response_model=UserPreferenceResponse)
async def update_preferences(
    preferences_update: UserPreferenceCreate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Update user style preferences.
    """
    from app.models.user import UserPreference
    
    result = await db.execute(
        select(UserPreference).where(UserPreference.user_id == user_id)
    )
    preferences = result.scalar_one_or_none()
    
    if not preferences:
        # Create new preferences
        preferences = UserPreference(
            user_id=user_id,
            **preferences_update.model_dump()
        )
        db.add(preferences)
    else:
        # Update existing
        update_data = preferences_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(preferences, field, value)
    
    await db.commit()
    await db.refresh(preferences)
    
    return preferences


@router.get("/me/activity", response_model=List[UserActivityResponse])
async def get_activity(
    activity_type: Optional[str] = None,
    limit: int = 50,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Get user activity history.
    """
    from app.models.user import UserActivity
    
    query = select(UserActivity).where(UserActivity.user_id == user_id)
    
    if activity_type:
        query = query.where(UserActivity.activity_type == activity_type)
    
    query = query.order_by(UserActivity.created_at.desc()).limit(limit)
    
    result = await db.execute(query)
    activities = result.scalars().all()
    
    return activities


@router.get("/me/favorites")
async def get_favorites(
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Get user's favorite products.
    """
    from app.models.user import UserActivity
    from app.models.product import Product
    
    # Get favorited product IDs
    result = await db.execute(
        select(UserActivity.product_id).where(
            (UserActivity.user_id == user_id) &
            (UserActivity.activity_type == "favorite")
        )
    )
    product_ids = [row[0] for row in result.all() if row[0]]
    
    if not product_ids:
        return {"favorites": []}
    
    # Get products
    products_result = await db.execute(
        select(Product).where(Product.id.in_(product_ids))
    )
    products = products_result.scalars().all()
    
    return {
        "favorites": [
            {"id": p.id, "name": p.name, "price": p.price, "image_url": p.thumbnail_url}
            for p in products
        ]
    }


@router.post("/me/favorites/{product_id}")
async def add_favorite(
    product_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Add product to favorites.
    """
    from app.models.user import UserActivity
    
    activity = UserActivity(
        user_id=user_id,
        activity_type="favorite",
        product_id=product_id,
    )
    db.add(activity)
    await db.commit()
    
    return {"message": "Added to favorites"}


@router.delete("/me/favorites/{product_id}")
async def remove_favorite(
    product_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Remove product from favorites.
    """
    from app.models.user import UserActivity
    from sqlalchemy import delete
    
    await db.execute(
        delete(UserActivity).where(
            (UserActivity.user_id == user_id) &
            (UserActivity.activity_type == "favorite") &
            (UserActivity.product_id == product_id)
        )
    )
    await db.commit()
    
    return {"message": "Removed from favorites"}


@router.get("/{user_id}", response_model=UserResponse, dependencies=[Depends(RoleChecker(["admin"]))])
async def get_user(
    user_id: int,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Get user by ID (admin only).
    """
    from app.models.user import User
    
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user
