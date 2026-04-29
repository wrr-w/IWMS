"""
数据库模型
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class StockRecordBase(BaseModel):
    brand: str = Field(..., description="品牌")
    product_name: str = Field(..., description="商品名称")
    production_date: Optional[str] = Field(None, description="生产日期 (YYYY-MM-DD)")
    stock_in: int = Field(0, description="入库数量")
    stock_out: int = Field(0, description="出库数量")
    unit_price: float = Field(0, description="单价")


class StockRecordCreate(StockRecordBase):
    pass


class StockRecordUpdate(StockRecordBase):
    pass


class StockRecord(StockRecordBase):
    id: int
    created_at: str
    updated_at: str
    is_deleted: int = 0
    is_modified: int = 0
    stock_in_value: float = 0
    stock_out_value: float = 0

    class Config:
        from_attributes = True

    def __init__(self, **data):
        super().__init__(**data)
        self.stock_in_value = self.stock_in * self.unit_price
        self.stock_out_value = self.stock_out * self.unit_price


class InventoryItem(BaseModel):
    brand: str
    product_name: str
    current_stock: int
    stock_value: float
    latest_unit_price: float = 0
    latest_production_date: Optional[str] = None


class InventoryByBrand(BaseModel):
    brand: str
    total_stock: int
    total_stock_value: float
    products: list[InventoryItem]


class ProductDateDetail(BaseModel):
    production_date: str
    stock_in: int
    stock_out: int
    current_stock: int
    latest_unit_price: float = 0


class TrendDataPoint(BaseModel):
    date: str
    current_stock: int
    stock_value: float
    stock_in: int
    stock_in_value: float
    stock_out: int
    stock_out_value: float


class BrandTrend(BaseModel):
    brand: str
    data: list[TrendDataPoint]


class ProductTrend(BaseModel):
    product_name: str
    data: list[TrendDataPoint]


class TotalTrend(BaseModel):
    data: list[TrendDataPoint]


class TrendQuery(BaseModel):
    dimension: str = Field("day", description="时间维度: day, week, month")
    days: int = Field(30, description="查询天数", ge=1, le=365)


class BrandQuery(TrendQuery):
    brand: str = Field(..., description="品牌")


class ProductQuery(TrendQuery):
    pass


class ProductTrendQuery(BrandQuery):
    pass


class ProductionDateQuery(BrandQuery):
    product: str = Field(..., description="商品名称")
    production_date: Optional[str] = Field(None, description="生产日期")
