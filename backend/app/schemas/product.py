"""
Product Schemas

Pydantic schemas for product-related operations.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, HttpUrl


class ProductImageBase(BaseModel):
    """Base product image schema."""
    url: str
    thumbnail_url: Optional[str] = None
    alt_text: Optional[str] = None
    image_type: str = "product"
    is_primary: bool = False
    display_order: int = 0


class ProductImageCreate(ProductImageBase):
    """Schema for creating a product image."""
    pass


class ProductImageResponse(ProductImageBase):
    """Schema for product image response."""
    id: int
    product_id: int
    width: Optional[int] = None
    height: Optional[int] = None
    
    class Config:
        from_attributes = True


class CategoryBase(BaseModel):
    """Base category schema."""
    name: str = Field(..., max_length=100)
    slug: str = Field(..., max_length=100)
    description: Optional[str] = None


class CategoryCreate(CategoryBase):
    """Schema for creating a category."""
    parent_id: Optional[int] = None
    icon_url: Optional[str] = None
    supports_tryon: bool = False
    tryon_type: Optional[str] = None


class CategoryResponse(CategoryBase):
    """Schema for category response."""
    id: int
    parent_id: Optional[int] = None
    level: int
    path: str
    is_active: bool
    supports_tryon: bool
    tryon_type: Optional[str] = None
    
    class Config:
        from_attributes = True


class CategoryTreeResponse(CategoryResponse):
    """Schema for category tree with children."""
    children: List["CategoryTreeResponse"] = Field(default_factory=list)


class ProductBase(BaseModel):
    """Base product schema."""
    sku: str = Field(..., max_length=100)
    name: str = Field(..., max_length=255)
    slug: str = Field(..., max_length=255)
    description: Optional[str] = None
    short_description: Optional[str] = Field(None, max_length=500)


class ProductCreate(ProductBase):
    """Schema for creating a product."""
    category_id: int
    gender: str = "unisex"
    brand: str = Field(..., max_length=100)
    price: float = Field(..., gt=0)
    sale_price: Optional[float] = Field(None, gt=0)
    currency: str = "USD"
    color: Optional[str] = None
    color_hex: Optional[str] = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")
    material: Optional[str] = None
    pattern: Optional[str] = None
    available_sizes: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    supports_virtual_tryon: bool = False
    is_sustainable: bool = False


class ProductUpdate(BaseModel):
    """Schema for updating a product."""
    name: Optional[str] = None
    description: Optional[str] = None
    short_description: Optional[str] = None
    price: Optional[float] = Field(None, gt=0)
    sale_price: Optional[float] = None
    status: Optional[str] = None
    stock_quantity: Optional[int] = Field(None, ge=0)
    color: Optional[str] = None
    material: Optional[str] = None
    available_sizes: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    supports_virtual_tryon: Optional[bool] = None


class ProductResponse(ProductBase):
    """Schema for product response."""
    id: int
    category_id: int
    gender: str
    brand: str
    price: float
    sale_price: Optional[float] = None
    currency: str
    status: str
    stock_quantity: int
    color: Optional[str] = None
    color_hex: Optional[str] = None
    material: Optional[str] = None
    pattern: Optional[str] = None
    available_sizes: List[str] = Field(default_factory=list)
    rating: float
    rating_count: int
    supports_virtual_tryon: bool
    is_sustainable: bool
    tags: List[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    
    # Computed fields
    current_price: float = 0
    discount_percentage: Optional[float] = None
    
    # Related
    images: List[ProductImageResponse] = Field(default_factory=list)
    
    class Config:
        from_attributes = True


class ProductListResponse(BaseModel):
    """Schema for paginated product list."""
    items: List[ProductResponse]
    total: int
    page: int
    page_size: int
    pages: int


class ProductSearchRequest(BaseModel):
    """Schema for product search."""
    query: Optional[str] = None
    category_id: Optional[int] = None
    brand: Optional[str] = None
    gender: Optional[str] = None
    min_price: Optional[float] = Field(None, ge=0)
    max_price: Optional[float] = Field(None, ge=0)
    colors: Optional[List[str]] = None
    sizes: Optional[List[str]] = None
    in_stock: Optional[bool] = None
    supports_tryon: Optional[bool] = None
    is_sustainable: Optional[bool] = None
    sort_by: str = "relevance"  # relevance, price_asc, price_desc, rating, newest
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class ProductDetailResponse(ProductResponse):
    """Schema for detailed product response."""
    size_chart: Optional[Dict[str, Any]] = None
    sustainability_info: Optional[Dict[str, Any]] = None
    related_products: List[int] = Field(default_factory=list)
    similar_products: List[int] = Field(default_factory=list)


class ProductAttributeCreate(BaseModel):
    """Schema for creating a product attribute."""
    name: str = Field(..., max_length=100)
    value: str = Field(..., max_length=255)
    numeric_value: Optional[float] = None
    unit: Optional[str] = None
    is_searchable: bool = True
    is_filterable: bool = True


class ProductAttributeResponse(BaseModel):
    """Schema for product attribute response."""
    id: int
    name: str
    value: str
    numeric_value: Optional[float] = None
    unit: Optional[str] = None
    
    class Config:
        from_attributes = True
