"""
Search Endpoints - Visual & Text Search
"""
from typing import Any, Optional
import base64

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user_id
from app.core.logging import get_logger
from app.ml.vision import ImageProcessor

logger = get_logger(__name__)
router = APIRouter(prefix="/search", tags=["Search"])

image_processor = ImageProcessor()


@router.post("/visual")
async def visual_search(
    image: UploadFile = File(...),
    limit: int = Form(20),
    category: Optional[str] = Form(None),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Search products by image similarity using CLIP embeddings.
    """
    import time
    start_time = time.time()
    
    # Read image
    contents = await image.read()
    img = image_processor.load_from_bytes(contents)
    
    if img is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to process image"
        )
    
    try:
        # Generate embedding
        from app.ml.embeddings import CLIPEmbedder
        embedder = CLIPEmbedder()
        embedding = embedder.embed_image(img)
        
        # In production, search vector database (Qdrant/Pinecone)
        # For now, return mock results
        results = [
            {
                "product_id": 101,
                "name": "Blue Summer Dress",
                "price": 79.99,
                "similarity_score": 0.94,
                "image_url": "/products/101/thumb.jpg",
            },
            {
                "product_id": 102,
                "name": "Navy Floral Midi",
                "price": 89.99,
                "similarity_score": 0.89,
                "image_url": "/products/102/thumb.jpg",
            },
            {
                "product_id": 103,
                "name": "Casual Blue Shift",
                "price": 69.99,
                "similarity_score": 0.85,
                "image_url": "/products/103/thumb.jpg",
            },
        ]
        
        return {
            "results": results[:limit],
            "total": len(results),
            "detected_category": category or "dress",
            "detected_colors": ["blue", "navy"],
            "detected_style": "casual",
            "search_time_ms": int((time.time() - start_time) * 1000),
        }
        
    except Exception as e:
        logger.error(f"Visual search failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Visual search failed"
        )


@router.get("/text")
async def text_search(
    q: str = Query(..., min_length=1, max_length=200),
    category: Optional[str] = None,
    brand: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Search products by text query.
    """
    from app.models.product import Product, ProductStatus
    from sqlalchemy import select, func, or_
    
    # Build search query
    search_term = f"%{q}%"
    query = select(Product).where(
        (Product.status == ProductStatus.ACTIVE) &
        (
            or_(
                Product.name.ilike(search_term),
                Product.description.ilike(search_term),
                Product.brand.ilike(search_term)
            )
        )
    )
    
    # Apply filters
    if category:
        query = query.where(Product.category.has(name=category))
    if brand:
        query = query.where(Product.brand.ilike(f"%{brand}%"))
    if min_price is not None:
        query = query.where(Product.price >= min_price)
    if max_price is not None:
        query = query.where(Product.price <= max_price)
    
    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    
    result = await db.execute(query)
    products = result.scalars().all()
    
    return {
        "query": q,
        "results": [
            {
                "id": p.id,
                "name": p.name,
                "brand": p.brand,
                "price": float(p.price or 0),
                "image_url": p.thumbnail_url,
            }
            for p in products
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size if total > 0 else 0,
    }


@router.get("/suggestions")
async def get_search_suggestions(
    q: str = Query(..., min_length=1, max_length=100),
    limit: int = Query(10, ge=1, le=20),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Get search suggestions/autocomplete.
    """
    from app.models.product import Product
    from sqlalchemy import select
    
    search_term = f"{q}%"
    
    # Get product name suggestions
    query = select(Product.name).where(
        Product.name.ilike(search_term)
    ).distinct().limit(limit)
    
    result = await db.execute(query)
    product_suggestions = [row[0] for row in result.all()]
    
    # Get brand suggestions
    brand_query = select(Product.brand).where(
        Product.brand.ilike(search_term)
    ).distinct().limit(5)
    
    brand_result = await db.execute(brand_query)
    brand_suggestions = [row[0] for row in brand_result.all() if row[0]]
    
    return {
        "query": q,
        "suggestions": product_suggestions[:limit],
        "brands": brand_suggestions,
        "categories": [],  # Would come from category table
    }


@router.post("/hybrid")
async def hybrid_search(
    query: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    filters: Optional[str] = Form(None),
    limit: int = Form(20),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    Hybrid search combining text and visual search.
    """
    import time
    import json
    start_time = time.time()
    
    text_results = []
    visual_results = []
    
    # Text search
    if query:
        from app.models.product import Product
        from sqlalchemy import select, or_
        
        search_term = f"%{query}%"
        text_query = select(Product).where(
            or_(
                Product.name.ilike(search_term),
                Product.description.ilike(search_term)
            )
        ).limit(limit)
        
        result = await db.execute(text_query)
        text_products = result.scalars().all()
        text_results = [
            {"id": p.id, "name": p.name, "score": 0.9 - i * 0.05, "source": "text"}
            for i, p in enumerate(text_products)
        ]
    
    # Visual search
    if image:
        contents = await image.read()
        img = image_processor.load_from_bytes(contents)
        
        if img is not None:
            # Mock visual results
            visual_results = [
                {"id": 101, "name": "Visual Match 1", "score": 0.92, "source": "visual"},
                {"id": 102, "name": "Visual Match 2", "score": 0.87, "source": "visual"},
            ]
    
    # Combine and rank results
    all_results = {}
    for r in text_results + visual_results:
        product_id = r["id"]
        if product_id in all_results:
            # Average scores for products appearing in both
            all_results[product_id]["score"] = (all_results[product_id]["score"] + r["score"]) / 2
            all_results[product_id]["source"] = "hybrid"
        else:
            all_results[product_id] = r
    
    # Sort by score
    sorted_results = sorted(all_results.values(), key=lambda x: x["score"], reverse=True)
    
    return {
        "query": query,
        "has_image": image is not None,
        "results": sorted_results[:limit],
        "total": len(sorted_results),
        "search_time_ms": int((time.time() - start_time) * 1000),
    }


@router.get("/trending")
async def get_trending_searches(
    limit: int = Query(10, ge=1, le=50),
) -> Any:
    """
    Get trending search terms.
    """
    # In production, this would come from analytics
    return {
        "trending": [
            {"term": "summer dress", "count": 15420},
            {"term": "white sneakers", "count": 12350},
            {"term": "linen pants", "count": 9870},
            {"term": "maxi skirt", "count": 8540},
            {"term": "oversized blazer", "count": 7230},
        ][:limit]
    }
