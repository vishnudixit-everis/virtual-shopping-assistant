"""
Product Endpoints
"""
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query, Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.schemas.product import (
    ProductCreate, ProductUpdate, ProductResponse, ProductListResponse,
    ProductSearchRequest, ProductDetailResponse,
    CategoryCreate, CategoryResponse
)
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/products", tags=["Products"])


@router.get("", response_model=ProductListResponse)
async def list_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category_id: Optional[int] = None,
    brand: Optional[str] = None,
    gender: Optional[str] = None,
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    in_stock: Optional[bool] = None,
    sort_by: str = Query("newest", regex="^(newest|price_asc|price_desc|rating|popular)$"),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    List products with filtering and pagination.
    """
    from app.models.product import Product, ProductStatus
    
    # Build query
    query = select(Product).where(Product.status == ProductStatus.ACTIVE)
    
    if category_id:
        query = query.where(Product.category_id == category_id)
    if brand:
        query = query.where(Product.brand.ilike(f"%{brand}%"))
    if gender:
        query = query.where(Product.gender == gender)
    if min_price is not None:
        query = query.where(Product.price >= min_price)
    if max_price is not None:
        query = query.where(Product.price <= max_price)
    if in_stock:
        query = query.where(Product.stock_quantity > 0)
    
    # Sorting
    if sort_by == "newest":
        query = query.order_by(Product.created_at.desc())
    elif sort_by == "price_asc":
        query = query.order_by(Product.price.asc())
    elif sort_by == "price_desc":
        query = query.order_by(Product.price.desc())
    elif sort_by == "rating":
        query = query.order_by(Product.rating.desc())
    elif sort_by == "popular":
        query = query.order_by(Product.view_count.desc())
    
    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    
    result = await db.execute(query)
    products = result.scalars().all()
    
    return ProductListResponse(
        items=[ProductResponse.model_validate(p) for p in products],
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.get("/{product_id}", response_model=ProductDetailResponse)
async def get_product(
    product_id: int = Path(..., ge=1),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Get product details.
    """
    from app.models.product import Product
    
    result = await db.execute(
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    # Increment view count
    product.view_count += 1
    await db.commit()
    
    return product


@router.post("/search", response_model=ProductListResponse)
async def search_products(
    request: ProductSearchRequest,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Search products with advanced filters.
    """
    from app.models.product import Product, ProductStatus
    
    query = select(Product).where(Product.status == ProductStatus.ACTIVE)
    
    # Text search
    if request.query:
        search_term = f"%{request.query}%"
        query = query.where(
            (Product.name.ilike(search_term)) |
            (Product.description.ilike(search_term)) |
            (Product.brand.ilike(search_term))
        )
    
    # Apply filters
    if request.category_id:
        query = query.where(Product.category_id == request.category_id)
    if request.brand:
        query = query.where(Product.brand == request.brand)
    if request.gender:
        query = query.where(Product.gender == request.gender)
    if request.min_price is not None:
        query = query.where(Product.price >= request.min_price)
    if request.max_price is not None:
        query = query.where(Product.price <= request.max_price)
    if request.in_stock:
        query = query.where(Product.stock_quantity > 0)
    if request.supports_tryon:
        query = query.where(Product.supports_virtual_tryon == True)
    if request.is_sustainable:
        query = query.where(Product.is_sustainable == True)
    
    # Pagination
    offset = (request.page - 1) * request.page_size
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    query = query.offset(offset).limit(request.page_size)
    
    result = await db.execute(query)
    products = result.scalars().all()
    
    return ProductListResponse(
        items=[ProductResponse.model_validate(p) for p in products],
        total=total,
        page=request.page,
        page_size=request.page_size,
        pages=(total + request.page_size - 1) // request.page_size,
    )


@router.get("/categories", response_model=List[CategoryResponse])
async def list_categories(
    parent_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    List product categories.
    """
    from app.models.product import ProductCategory
    
    query = select(ProductCategory).where(ProductCategory.is_active == True)
    
    if parent_id is not None:
        query = query.where(ProductCategory.parent_id == parent_id)
    else:
        query = query.where(ProductCategory.parent_id == None)
    
    query = query.order_by(ProductCategory.display_order)
    
    result = await db.execute(query)
    categories = result.scalars().all()
    
    return categories


@router.get("/{product_id}/similar")
async def get_similar_products(
    product_id: int = Path(..., ge=1),
    limit: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Get products similar to the specified product.
    """
    # In production, use embeddings and vector search
    from app.models.product import Product
    
    result = await db.execute(
        select(Product).where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    # Find similar products (same category, different product)
    similar_query = select(Product).where(
        (Product.category_id == product.category_id) &
        (Product.id != product_id) &
        (Product.status == "active")
    ).limit(limit)
    
    similar_result = await db.execute(similar_query)
    similar_products = similar_result.scalars().all()
    
    return {
        "source_product_id": product_id,
        "similar_products": [
            {"id": p.id, "name": p.name, "price": p.price}
            for p in similar_products
        ]
    }
