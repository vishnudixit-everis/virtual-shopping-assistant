"""
Outfit Endpoints
"""
from typing import Any, List, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.schemas.outfit import (
    OutfitCreate, OutfitUpdate, OutfitResponse, OutfitDetailResponse,
    OutfitListResponse, OutfitItemCreate
)
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/outfits", tags=["Outfits"])


@router.get("", response_model=OutfitListResponse)
async def list_outfits(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    List user's saved outfits.
    """
    from app.models.outfit import Outfit
    
    query = select(Outfit).where(Outfit.user_id == user_id)
    
    if status:
        query = query.where(Outfit.status == status)
    
    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Pagination
    offset = (page - 1) * page_size
    query = query.order_by(Outfit.created_at.desc()).offset(offset).limit(page_size)
    
    result = await db.execute(query)
    outfits = result.scalars().all()
    
    return OutfitListResponse(
        items=[OutfitResponse.model_validate(o) for o in outfits],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=OutfitResponse, status_code=status.HTTP_201_CREATED)
async def create_outfit(
    outfit_data: OutfitCreate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Create a new outfit.
    """
    from app.models.outfit import Outfit, OutfitItem
    
    # Create outfit
    outfit = Outfit(
        user_id=user_id,
        name=outfit_data.name,
        description=outfit_data.description,
        occasion=outfit_data.occasion,
        season=outfit_data.season,
        is_public=outfit_data.is_public,
    )
    
    db.add(outfit)
    await db.flush()  # Get ID without committing
    
    # Add items
    total_price = 0.0
    for item_data in outfit_data.items:
        item = OutfitItem(
            outfit_id=outfit.id,
            product_id=item_data.product_id,
            item_type=item_data.item_type,
            position_order=item_data.position_order,
            notes=item_data.notes,
        )
        db.add(item)
        
        # Get product price (simplified)
        from app.models.product import Product
        product = await db.get(Product, item_data.product_id)
        if product:
            total_price += float(product.price or 0)
    
    outfit.total_price = total_price
    outfit.item_count = len(outfit_data.items)
    
    await db.commit()
    await db.refresh(outfit)
    
    logger.info(f"Outfit created: {outfit.id} by user {user_id}")
    
    return outfit


@router.get("/{outfit_id}", response_model=OutfitDetailResponse)
async def get_outfit(
    outfit_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Get outfit details with items.
    """
    from app.models.outfit import Outfit
    
    result = await db.execute(
        select(Outfit).where(
            (Outfit.id == outfit_id) &
            ((Outfit.user_id == user_id) | (Outfit.is_public == True))
        )
    )
    outfit = result.scalar_one_or_none()
    
    if not outfit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Outfit not found"
        )
    
    return outfit


@router.put("/{outfit_id}", response_model=OutfitResponse)
async def update_outfit(
    outfit_id: int,
    outfit_update: OutfitUpdate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Update outfit details.
    """
    from app.models.outfit import Outfit
    
    result = await db.execute(
        select(Outfit).where(
            (Outfit.id == outfit_id) &
            (Outfit.user_id == user_id)
        )
    )
    outfit = result.scalar_one_or_none()
    
    if not outfit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Outfit not found"
        )
    
    # Update fields
    update_data = outfit_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if field != "items":  # Handle items separately
            setattr(outfit, field, value)
    
    outfit.updated_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(outfit)
    
    return outfit


@router.delete("/{outfit_id}")
async def delete_outfit(
    outfit_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Delete an outfit.
    """
    from app.models.outfit import Outfit
    from sqlalchemy import delete
    
    result = await db.execute(
        select(Outfit).where(
            (Outfit.id == outfit_id) &
            (Outfit.user_id == user_id)
        )
    )
    outfit = result.scalar_one_or_none()
    
    if not outfit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Outfit not found"
        )
    
    await db.delete(outfit)
    await db.commit()
    
    return {"message": "Outfit deleted"}


@router.post("/{outfit_id}/items", response_model=OutfitResponse)
async def add_outfit_item(
    outfit_id: int,
    item_data: OutfitItemCreate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Add item to outfit.
    """
    from app.models.outfit import Outfit, OutfitItem
    
    result = await db.execute(
        select(Outfit).where(
            (Outfit.id == outfit_id) &
            (Outfit.user_id == user_id)
        )
    )
    outfit = result.scalar_one_or_none()
    
    if not outfit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Outfit not found"
        )
    
    item = OutfitItem(
        outfit_id=outfit_id,
        product_id=item_data.product_id,
        item_type=item_data.item_type,
        position_order=item_data.position_order,
        notes=item_data.notes,
    )
    db.add(item)
    
    outfit.item_count += 1
    outfit.updated_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(outfit)
    
    return outfit


@router.delete("/{outfit_id}/items/{item_id}")
async def remove_outfit_item(
    outfit_id: int,
    item_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Remove item from outfit.
    """
    from app.models.outfit import Outfit, OutfitItem
    
    result = await db.execute(
        select(Outfit).where(
            (Outfit.id == outfit_id) &
            (Outfit.user_id == user_id)
        )
    )
    outfit = result.scalar_one_or_none()
    
    if not outfit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Outfit not found"
        )
    
    item_result = await db.execute(
        select(OutfitItem).where(
            (OutfitItem.id == item_id) &
            (OutfitItem.outfit_id == outfit_id)
        )
    )
    item = item_result.scalar_one_or_none()
    
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item not found"
        )
    
    await db.delete(item)
    outfit.item_count = max(0, outfit.item_count - 1)
    outfit.updated_at = datetime.utcnow()
    
    await db.commit()
    
    return {"message": "Item removed"}


@router.get("/public/explore")
async def explore_outfits(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    occasion: Optional[str] = None,
    season: Optional[str] = None,
    style: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Explore public outfits.
    """
    from app.models.outfit import Outfit
    
    query = select(Outfit).where(Outfit.is_public == True)
    
    if occasion:
        query = query.where(Outfit.occasion == occasion)
    if season:
        query = query.where(Outfit.season == season)
    
    query = query.order_by(Outfit.created_at.desc())
    
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    
    result = await db.execute(query)
    outfits = result.scalars().all()
    
    return {
        "outfits": [
            {
                "id": o.id,
                "name": o.name,
                "occasion": o.occasion,
                "item_count": o.item_count,
                "thumbnail_url": o.thumbnail_url,
            }
            for o in outfits
        ],
        "page": page,
        "page_size": page_size,
    }
