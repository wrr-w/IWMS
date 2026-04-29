"""
IWMS 库存管理系统 - FastAPI 后端
"""
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func

from database import engine, get_db, init_db, StockRecordDB, InventorySummaryDB, update_summary, Base
from models import (
    StockRecordCreate, StockRecordUpdate, StockRecord,
    InventoryByBrand, InventoryItem, ProductDateDetail,
    TrendDataPoint, BrandTrend, ProductTrend, TotalTrend,
    TrendQuery, BrandQuery, ProductQuery, ProductTrendQuery, ProductionDateQuery
)

# 初始化数据库
init_db()

app = FastAPI(title="IWMS 库存管理系统")

# 获取静态文件目录（支持开发和打包模式）
if getattr(sys, 'frozen', False):
    # 打包后运行
    base_path = Path(sys._MEIPASS)
    STATIC_DIR = base_path / "static"
else:
    # 开发时运行
    base_path = Path(__file__).parent
    STATIC_DIR = base_path / "static"
    if not STATIC_DIR.exists():
        STATIC_DIR = base_path.parent / "frontend" / "dist"

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件（如果存在）
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def get_current_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@app.get("/")
def read_root():
    if STATIC_DIR.exists() and (STATIC_DIR / "index.html").exists():
        return FileResponse(str(STATIC_DIR / "index.html"))
    return {"message": "IWMS 库存管理系统 API", "docs": "/docs"}


@app.post("/api/records", response_model=StockRecord)
def create_record(record: StockRecordCreate, db: Session = Depends(get_db)):
    # 检查库存是否为负数（仅当出库大于入库时）
    if record.stock_out > record.stock_in:
        # 获取当前该组合的库存
        from sqlalchemy import func
        current = db.query(
            func.sum(StockRecordDB.stock_in - StockRecordDB.stock_out).label("stock")
        ).filter(
            StockRecordDB.brand == record.brand,
            StockRecordDB.product_name == record.product_name,
            StockRecordDB.production_date == record.production_date,
            StockRecordDB.is_deleted == 0
        ).first()

        current_stock = int(current.stock or 0)
        new_stock = current_stock + record.stock_in - record.stock_out

        if new_stock < 0:
            raise HTTPException(
                status_code=400,
                detail=f"库存不能为负数。当前库存: {current_stock}, 出库后剩余: {new_stock}"
            )

    db_record = StockRecordDB(**record.model_dump())
    db.add(db_record)
    db.commit()
    db.refresh(db_record)
    # 更新汇总表
    update_summary(db, db_record.brand, db_record.product_name, db_record.production_date or "")
    return StockRecord(
        id=db_record.id,
        brand=db_record.brand,
        product_name=db_record.product_name,
        production_date=db_record.production_date,
        stock_in=db_record.stock_in,
        stock_out=db_record.stock_out,
        unit_price=db_record.unit_price,
        stock_in_value=db_record.stock_in * db_record.unit_price,
        stock_out_value=db_record.stock_out * db_record.unit_price,
        created_at=db_record.created_at,
        updated_at=db_record.updated_at,
        is_deleted=db_record.is_deleted
    )


@app.get("/api/records", response_model=List[StockRecord])
def get_records(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    include_deleted: bool = Query(False),
    db: Session = Depends(get_db)
):
    query = db.query(StockRecordDB)
    if not include_deleted:
        query = query.filter(StockRecordDB.is_deleted == 0)
    records = query.offset(skip).limit(limit).all()
    
    result = []
    for r in records:
        record_dict = {
            "id": r.id,
            "brand": r.brand,
            "product_name": r.product_name,
            "production_date": r.production_date,
            "stock_in": r.stock_in,
            "stock_out": r.stock_out,
            "unit_price": r.unit_price,
            "stock_in_value": r.stock_in * r.unit_price,
            "stock_out_value": r.stock_out * r.unit_price,
            "created_at": r.created_at,
            "updated_at": r.updated_at,
            "is_deleted": r.is_deleted,
            "is_modified": r.is_modified
        }
        result.append(StockRecord(**record_dict))
    return result


@app.get("/api/records/{record_id}", response_model=StockRecord)
def get_record(record_id: int, db: Session = Depends(get_db)):
    record = db.query(StockRecordDB).filter(
        StockRecordDB.id == record_id,
        StockRecordDB.is_deleted == 0
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    return StockRecord(
        id=record.id,
        brand=record.brand,
        product_name=record.product_name,
        production_date=record.production_date,
        stock_in=record.stock_in,
        stock_out=record.stock_out,
        unit_price=record.unit_price,
        stock_in_value=record.stock_in * record.unit_price,
        stock_out_value=record.stock_out * record.unit_price,
        created_at=record.created_at,
        updated_at=record.updated_at,
        is_deleted=record.is_deleted,
        is_modified=record.is_modified
    )


@app.put("/api/records/{record_id}", response_model=StockRecord)
def update_record(record_id: int, record: StockRecordUpdate, db: Session = Depends(get_db)):
    db_record = db.query(StockRecordDB).filter(
        StockRecordDB.id == record_id
    ).first()
    if not db_record:
        raise HTTPException(status_code=404, detail="记录不存在")

    # 检查库存是否为负数（如果增加了出库或减少了入库）
    if record.stock_out is not None and record.stock_out > db_record.stock_out:
        # 获取当前该组合的库存
        from sqlalchemy import func
        current = db.query(
            func.sum(StockRecordDB.stock_in - StockRecordDB.stock_out).label("stock")
        ).filter(
            StockRecordDB.brand == db_record.brand,
            StockRecordDB.product_name == db_record.product_name,
            StockRecordDB.production_date == db_record.production_date,
            StockRecordDB.id != record_id,
            StockRecordDB.is_deleted == 0
        ).first()

        current_stock = int(current.stock or 0)
        new_stock = current_stock + (record.stock_in or db_record.stock_in) - record.stock_out

        if new_stock < 0:
            raise HTTPException(
                status_code=400,
                detail=f"库存不能为负数。当前库存: {current_stock + (db_record.stock_in - db_record.stock_out)}, 出库后剩余: {new_stock}"
            )

    # 保存旧值用于更新汇总
    old_brand = db_record.brand
    old_product = db_record.product_name
    old_date = db_record.production_date or ""

    for key, value in record.model_dump().items():
        setattr(db_record, key, value)
    db_record.updated_at = get_current_time()
    db_record.is_modified = 1

    db.commit()
    db.refresh(db_record)

    # 更新汇总表（新旧组合都需要更新）
    new_date = db_record.production_date or ""
    update_summary(db, old_brand, old_product, old_date)
    if old_brand != db_record.brand or old_product != db_record.product_name or old_date != new_date:
        update_summary(db, db_record.brand, db_record.product_name, new_date)

    return db_record


@app.delete("/api/records/{record_id}")
def delete_record(record_id: int, db: Session = Depends(get_db)):
    db_record = db.query(StockRecordDB).filter(
        StockRecordDB.id == record_id
    ).first()
    if not db_record:
        raise HTTPException(status_code=404, detail="记录不存在")

    db_record.is_deleted = 1
    db_record.updated_at = get_current_time()
    db.commit()
    # 更新汇总表
    update_summary(db, db_record.brand, db_record.product_name, db_record.production_date or "")
    return {"message": "记录已删除", "id": record_id}


@app.post("/api/records/{record_id}/restore", response_model=StockRecord)
def restore_record(record_id: int, db: Session = Depends(get_db)):
    db_record = db.query(StockRecordDB).filter(
        StockRecordDB.id == record_id,
        StockRecordDB.is_deleted == 1
    ).first()
    if not db_record:
        raise HTTPException(status_code=404, detail="记录不存在或未被删除")

    db_record.is_deleted = 0
    db_record.updated_at = get_current_time()
    db.commit()
    db.refresh(db_record)
    # 更新汇总表
    update_summary(db, db_record.brand, db_record.product_name, db_record.production_date or "")
    return db_record


@app.get("/api/inventory/brand", response_model=List[InventoryByBrand])
def get_inventory_by_brand(db: Session = Depends(get_db)):
    """获取按品牌分组的库存视图（品牌按总库存降序，商品按库存降序）"""
    from sqlalchemy import case

    # 品牌按总库存降序排序
    result = db.query(
        InventorySummaryDB.brand,
        func.sum(InventorySummaryDB.current_stock).label("total_stock")
    ).group_by(InventorySummaryDB.brand)\
     .order_by(func.sum(InventorySummaryDB.current_stock).desc()).all()

    brands = []
    for brand, total_stock in result:
        # 商品按当前库存降序排序，过滤掉库存<=0的商品
        products = db.query(
            InventorySummaryDB.product_name,
            func.sum(InventorySummaryDB.current_stock).label("current_stock"),
            func.max(InventorySummaryDB.production_date).label("latest_production_date")
        ).filter(
            InventorySummaryDB.brand == brand
        ).group_by(
            InventorySummaryDB.product_name
        ).having(func.sum(InventorySummaryDB.current_stock) > 0)\
         .order_by(func.sum(InventorySummaryDB.current_stock).desc()).all()

        # 计算该品牌每个商品的库存金额
        product_items = []
        for pname, cstock, lpdate in products:
            # 从汇总表获取最新单价
            summary = db.query(InventorySummaryDB).filter(
                InventorySummaryDB.brand == brand,
                InventorySummaryDB.product_name == pname
            ).first()
            unit_price = summary.latest_unit_price if summary else 0
            stock_value = cstock * unit_price

            product_items.append(InventoryItem(
                brand=brand,
                product_name=pname,
                current_stock=cstock or 0,
                stock_value=stock_value,
                latest_unit_price=unit_price,
                latest_production_date=lpdate if lpdate else None
            ))

        # 计算品牌总库存金额
        total_stock_value = sum(p.stock_value for p in product_items)

        brands.append(InventoryByBrand(
            brand=brand,
            total_stock=total_stock or 0,
            total_stock_value=total_stock_value,
            products=product_items
        ))

    return brands


@app.get("/api/inventory/brand/{brand}", response_model=List[InventoryItem])
def get_products_by_brand(brand: str, db: Session = Depends(get_db)):
    """获取某品牌下的商品库存（按库存降序，过滤库存<=0）"""
    # 商品按当前库存降序排序，过滤掉库存<=0的商品
    products = db.query(
        InventorySummaryDB.product_name,
        func.sum(InventorySummaryDB.current_stock).label("current_stock"),
        func.max(InventorySummaryDB.production_date).label("latest_production_date")
    ).filter(
        InventorySummaryDB.brand == brand
    ).group_by(
        InventorySummaryDB.product_name
    ).having(func.sum(InventorySummaryDB.current_stock) > 0)\
     .order_by(func.sum(InventorySummaryDB.current_stock).desc()).all()

    result = []
    for pname, cstock, lpdate in products:
        # 从汇总表获取最新单价
        summary = db.query(InventorySummaryDB).filter(
            InventorySummaryDB.brand == brand,
            InventorySummaryDB.product_name == pname
        ).first()
        unit_price = summary.latest_unit_price if summary else 0
        stock_value = cstock * unit_price

        result.append(InventoryItem(
            brand=brand,
            product_name=pname,
            current_stock=cstock or 0,
            stock_value=stock_value,
            latest_unit_price=unit_price,
            latest_production_date=lpdate if lpdate else None
        ))
    return result


@app.get("/api/inventory/brand/{brand}/product/{product}", response_model=List[ProductDateDetail])
def get_dates_by_product(brand: str, product: str, db: Session = Depends(get_db)):
    """获取某商品下的日期库存明细"""
    summaries = db.query(InventorySummaryDB).filter(
        InventorySummaryDB.brand == brand,
        InventorySummaryDB.product_name == product
    ).all()

    return [
        ProductDateDetail(
            production_date=s.production_date or "未填写",
            stock_in=s.total_stock_in,
            stock_out=s.total_stock_out,
            current_stock=s.current_stock,
            latest_unit_price=s.latest_unit_price or 0
        )
        for s in sorted(summaries, key=lambda x: x.production_date or "")
    ]


@app.post("/api/trends/brand", response_model=List[BrandTrend])
def get_brand_trends(query: TrendQuery, db: Session = Depends(get_db)):
    """获取所有品牌的库存变化趋势（按记录创建时间）"""
    from datetime import datetime, timedelta

    dimension = query.dimension
    days = query.days
    cutoff_date = datetime.now() - timedelta(days=days)

    # 获取每个品牌的最新单价（从汇总表）
    brand_prices = {}
    brands_summary = db.query(
        InventorySummaryDB.brand,
        func.max(InventorySummaryDB.latest_unit_price).label("latest_price")
    ).group_by(InventorySummaryDB.brand).all()
    for brand, price in brands_summary:
        brand_prices[brand] = price or 0

    # 获取每个品牌在 cutoff_date 之前的累计库存（作为初始库存）
    initial_stocks = {}
    for brand, _ in brands_summary:
        initial = db.query(
            func.sum(StockRecordDB.stock_in - StockRecordDB.stock_out)
        ).filter(
            StockRecordDB.brand == brand,
            StockRecordDB.is_deleted == 0,
            StockRecordDB.created_at < cutoff_date
        ).scalar()
        initial_stocks[brand] = int(initial or 0)

    if dimension == "month":
        records = db.query(
            StockRecordDB.brand,
            func.strftime("%Y-%m", StockRecordDB.created_at).label("date"),
            func.sum(StockRecordDB.stock_in).label("stock_in"),
            func.sum(StockRecordDB.stock_out).label("stock_out")
        ).filter(
            StockRecordDB.is_deleted == 0,
            StockRecordDB.created_at >= cutoff_date
        ).group_by(
            StockRecordDB.brand,
            func.strftime("%Y-%m", StockRecordDB.created_at)
        ).order_by("date").all()

        # 按品牌分组处理，计算累计库存
        brand_data = {}
        for brand, date, stock_in, stock_out in records:
            if brand not in brand_data:
                brand_data[brand] = {
                    'cumulative_stock': initial_stocks.get(brand, 0),
                    'points': []
                }
            unit_price = brand_prices.get(brand, 0)
            stock_in = int(stock_in or 0)
            stock_out = int(stock_out or 0)
            brand_data[brand]['cumulative_stock'] += (stock_in - stock_out)
            current_stock = brand_data[brand]['cumulative_stock']
            brand_data[brand]['points'].append(TrendDataPoint(
                date=date,
                stock_in=stock_in,
                stock_in_value=stock_in * unit_price,
                stock_out=stock_out,
                stock_out_value=stock_out * unit_price,
                current_stock=current_stock,
                stock_value=current_stock * unit_price
            ))

        return [
            BrandTrend(brand=brand, data=brand_data[brand]['points'])
            for brand in sorted(brand_data.keys())
        ]
    else:
        records = db.query(
            StockRecordDB.brand,
            func.strftime("%Y-%m-%d", StockRecordDB.created_at).label("date"),
            func.sum(StockRecordDB.stock_in).label("stock_in"),
            func.sum(StockRecordDB.stock_out).label("stock_out")
        ).filter(
            StockRecordDB.is_deleted == 0,
            StockRecordDB.created_at >= cutoff_date
        ).group_by(
            StockRecordDB.brand,
            func.strftime("%Y-%m-%d", StockRecordDB.created_at)
        ).order_by("date").all()

        # 按品牌分组处理，计算累计库存
        brand_data = {}
        for brand, date, stock_in, stock_out in records:
            if brand not in brand_data:
                brand_data[brand] = {
                    'cumulative_stock': initial_stocks.get(brand, 0),
                    'points': []
                }
            unit_price = brand_prices.get(brand, 0)
            stock_in = int(stock_in or 0)
            stock_out = int(stock_out or 0)
            brand_data[brand]['cumulative_stock'] += (stock_in - stock_out)
            current_stock = brand_data[brand]['cumulative_stock']
            brand_data[brand]['points'].append(TrendDataPoint(
                date=date,
                stock_in=stock_in,
                stock_in_value=stock_in * unit_price,
                stock_out=stock_out,
                stock_out_value=stock_out * unit_price,
                current_stock=current_stock,
                stock_value=current_stock * unit_price
            ))

        return [
            BrandTrend(brand=brand, data=brand_data[brand]['points'])
            for brand in sorted(brand_data.keys())
        ]


@app.post("/api/trends/brand/{brand}", response_model=List[ProductTrend])
def get_product_trends(brand: str, query: TrendQuery, db: Session = Depends(get_db)):
    """获取某品牌下各商品的库存变化趋势"""
    from datetime import datetime, timedelta

    dimension = query.dimension
    days = query.days
    cutoff_date = datetime.now() - timedelta(days=days)

    # 获取该品牌下每个商品的最新单价（从汇总表）
    product_prices = {}
    products_summary = db.query(
        InventorySummaryDB.product_name,
        func.max(InventorySummaryDB.latest_unit_price).label("latest_price")
    ).filter(
        InventorySummaryDB.brand == brand
    ).group_by(InventorySummaryDB.product_name).all()
    for pname, price in products_summary:
        product_prices[pname] = price or 0

    # 获取每个商品在 cutoff_date 之前的累计库存（作为初始库存）
    initial_stocks = {}
    for pname, _ in products_summary:
        initial = db.query(
            func.sum(StockRecordDB.stock_in - StockRecordDB.stock_out)
        ).filter(
            StockRecordDB.brand == brand,
            StockRecordDB.product_name == pname,
            StockRecordDB.is_deleted == 0,
            StockRecordDB.created_at < cutoff_date
        ).scalar()
        initial_stocks[pname] = int(initial or 0)

    if dimension == "month":
        records = db.query(
            StockRecordDB.product_name,
            func.strftime("%Y-%m", StockRecordDB.created_at).label("date"),
            func.sum(StockRecordDB.stock_in).label("stock_in"),
            func.sum(StockRecordDB.stock_out).label("stock_out")
        ).filter(
            StockRecordDB.brand == brand,
            StockRecordDB.is_deleted == 0,
            StockRecordDB.created_at >= cutoff_date
        ).group_by(
            StockRecordDB.product_name,
            func.strftime("%Y-%m", StockRecordDB.created_at)
        ).order_by("date").all()

        # 按商品分组处理，计算累计库存
        product_data = {}
        for product, date, stock_in, stock_out in records:
            if product not in product_data:
                product_data[product] = {
                    'cumulative_stock': initial_stocks.get(product, 0),
                    'points': []
                }
            unit_price = product_prices.get(product, 0)
            stock_in = int(stock_in or 0)
            stock_out = int(stock_out or 0)
            product_data[product]['cumulative_stock'] += (stock_in - stock_out)
            current_stock = product_data[product]['cumulative_stock']
            product_data[product]['points'].append(TrendDataPoint(
                date=date,
                stock_in=stock_in,
                stock_in_value=stock_in * unit_price,
                stock_out=stock_out,
                stock_out_value=stock_out * unit_price,
                current_stock=current_stock,
                stock_value=current_stock * unit_price
            ))

        return [
            ProductTrend(product_name=product, data=product_data[product]['points'])
            for product in sorted(product_data.keys())
        ]
    else:
        records = db.query(
            StockRecordDB.product_name,
            func.strftime("%Y-%m-%d", StockRecordDB.created_at).label("date"),
            func.sum(StockRecordDB.stock_in).label("stock_in"),
            func.sum(StockRecordDB.stock_out).label("stock_out")
        ).filter(
            StockRecordDB.brand == brand,
            StockRecordDB.is_deleted == 0,
            StockRecordDB.created_at >= cutoff_date
        ).group_by(
            StockRecordDB.product_name,
            func.strftime("%Y-%m-%d", StockRecordDB.created_at)
        ).order_by("date").all()

        # 按商品分组处理，计算累计库存
        product_data = {}
        for product, date, stock_in, stock_out in records:
            if product not in product_data:
                product_data[product] = {
                    'cumulative_stock': initial_stocks.get(product, 0),
                    'points': []
                }
            unit_price = product_prices.get(product, 0)
            stock_in = int(stock_in or 0)
            stock_out = int(stock_out or 0)
            product_data[product]['cumulative_stock'] += (stock_in - stock_out)
            current_stock = product_data[product]['cumulative_stock']
            product_data[product]['points'].append(TrendDataPoint(
                date=date,
                stock_in=stock_in,
                stock_in_value=stock_in * unit_price,
                stock_out=stock_out,
                stock_out_value=stock_out * unit_price,
                current_stock=current_stock,
                stock_value=current_stock * unit_price
            ))

        return [
            ProductTrend(product_name=product, data=product_data[product]['points'])
            for product in sorted(product_data.keys())
        ]


@app.post("/api/trends/brand/{brand}/product/{product}", response_model=List[TrendDataPoint])
def get_product_trend_detail(brand: str, product: str, query: TrendQuery, db: Session = Depends(get_db)):
    """获取某商品的库存变化趋势详情"""
    from datetime import datetime, timedelta

    dimension = query.dimension
    days = query.days
    cutoff_date = datetime.now() - timedelta(days=days)

    # 从汇总表获取该商品的最新单价
    summary = db.query(InventorySummaryDB).filter(
        InventorySummaryDB.brand == brand,
        InventorySummaryDB.product_name == product
    ).first()
    unit_price = summary.latest_unit_price if summary else 0

    # 计算 cutoff_date 之前的初始累计库存
    initial_stock = db.query(
        func.sum(StockRecordDB.stock_in - StockRecordDB.stock_out)
    ).filter(
        StockRecordDB.brand == brand,
        StockRecordDB.product_name == product,
        StockRecordDB.is_deleted == 0,
        StockRecordDB.created_at < cutoff_date
    ).scalar()
    initial_stock = int(initial_stock or 0)

    if dimension == "month":
        records = db.query(
            func.strftime("%Y-%m", StockRecordDB.created_at).label("date"),
            func.sum(StockRecordDB.stock_in).label("stock_in"),
            func.sum(StockRecordDB.stock_out).label("stock_out")
        ).filter(
            StockRecordDB.brand == brand,
            StockRecordDB.product_name == product,
            StockRecordDB.is_deleted == 0,
            StockRecordDB.created_at >= cutoff_date
        ).group_by(
            func.strftime("%Y-%m", StockRecordDB.created_at)
        ).order_by("date").all()
    else:
        records = db.query(
            func.strftime("%Y-%m-%d", StockRecordDB.created_at).label("date"),
            func.sum(StockRecordDB.stock_in).label("stock_in"),
            func.sum(StockRecordDB.stock_out).label("stock_out")
        ).filter(
            StockRecordDB.brand == brand,
            StockRecordDB.product_name == product,
            StockRecordDB.is_deleted == 0,
            StockRecordDB.created_at >= cutoff_date
        ).group_by(
            func.strftime("%Y-%m-%d", StockRecordDB.created_at)
        ).order_by("date").all()

    result = []
    cumulative_stock = initial_stock
    for date, stock_in, stock_out in records:
        stock_in = int(stock_in or 0)
        stock_out = int(stock_out or 0)
        cumulative_stock += (stock_in - stock_out)
        result.append(TrendDataPoint(
            date=date,
            stock_in=stock_in,
            stock_in_value=stock_in * unit_price,
            stock_out=stock_out,
            stock_out_value=stock_out * unit_price,
            current_stock=cumulative_stock,
            stock_value=cumulative_stock * unit_price
        ))
    return result


@app.post("/api/trends/brand/{brand}/product/{product}/date/{production_date}", response_model=List[TrendDataPoint])
def get_production_date_trend(brand: str, product: str, production_date: str, db: Session = Depends(get_db)):
    """获取某品牌商品特定生产日期的入库出库记录趋势（按记录创建时间）"""
    # 从汇总表获取该商品的最新单价
    summary = db.query(InventorySummaryDB).filter(
        InventorySummaryDB.brand == brand,
        InventorySummaryDB.product_name == product
    ).first()
    unit_price = summary.latest_unit_price if summary else 0

    records = db.query(
        StockRecordDB
    ).filter(
        StockRecordDB.brand == brand,
        StockRecordDB.product_name == product,
        StockRecordDB.production_date == production_date if production_date != "未填写" else None,
        StockRecordDB.is_deleted == 0
    ).order_by(StockRecordDB.created_at).all()

    trend_data = []
    cumulative_stock = 0

    for record in records:
        cumulative_stock += (record.stock_in - record.stock_out)
        trend_data.append(TrendDataPoint(
            date=record.created_at.split()[0],
            stock_in=record.stock_in,
            stock_in_value=record.stock_in * unit_price,
            stock_out=record.stock_out,
            stock_out_value=record.stock_out * unit_price,
            current_stock=cumulative_stock,
            stock_value=cumulative_stock * unit_price
        ))

    return trend_data


@app.post("/api/trends/brand/{brand}/product/{product}/dates", response_model=List[str])
def get_product_production_dates(brand: str, product: str, db: Session = Depends(get_db)):
    """获取某品牌商品下的生产日期列表"""
    dates = db.query(
        StockRecordDB.production_date
    ).filter(
        StockRecordDB.brand == brand,
        StockRecordDB.product_name == product,
        StockRecordDB.is_deleted == 0,
        StockRecordDB.production_date.isnot(None)
    ).distinct().order_by(StockRecordDB.production_date.desc()).all()

    return [d[0] for d in dates if d[0]]


@app.post("/api/trends/total", response_model=TotalTrend)
def get_total_trend(query: TrendQuery, db: Session = Depends(get_db)):
    """获取总的库存变化趋势"""
    from datetime import datetime, timedelta

    dimension = query.dimension
    days = query.days
    cutoff_date = datetime.now() - timedelta(days=days)

    # 计算 cutoff_date 之前的初始累计库存
    initial_stock = db.query(
        func.sum(StockRecordDB.stock_in - StockRecordDB.stock_out)
    ).filter(
        StockRecordDB.is_deleted == 0,
        StockRecordDB.created_at < cutoff_date
    ).scalar()
    initial_stock = int(initial_stock or 0)

    # 从汇总表获取所有商品的最新单价和库存，计算加权平均单价
    summaries = db.query(
        InventorySummaryDB.latest_unit_price,
        InventorySummaryDB.current_stock
    ).filter(
        InventorySummaryDB.current_stock > 0,
        InventorySummaryDB.latest_unit_price > 0
    ).all()

    # 计算加权平均单价
    total_stock = sum(s.current_stock for s in summaries)
    if total_stock > 0:
        weighted_price = sum(s.latest_unit_price * s.current_stock for s in summaries) / total_stock
    else:
        weighted_price = 0

    if dimension == "month":
        records = db.query(
            func.strftime("%Y-%m", StockRecordDB.created_at).label("date"),
            func.sum(StockRecordDB.stock_in).label("stock_in"),
            func.sum(StockRecordDB.stock_out).label("stock_out")
        ).filter(
            StockRecordDB.is_deleted == 0,
            StockRecordDB.created_at >= cutoff_date
        ).group_by(
            func.strftime("%Y-%m", StockRecordDB.created_at)
        ).order_by("date").all()

        data = []
        cumulative_stock = initial_stock
        for date, stock_in, stock_out in records:
            stock_in = int(stock_in or 0)
            stock_out = int(stock_out or 0)
            cumulative_stock += (stock_in - stock_out)
            data.append(TrendDataPoint(
                date=date,
                stock_in=stock_in,
                stock_in_value=stock_in * weighted_price,
                stock_out=stock_out,
                stock_out_value=stock_out * weighted_price,
                current_stock=cumulative_stock,
                stock_value=cumulative_stock * weighted_price
            ))
        return TotalTrend(data=data)
    else:
        records = db.query(
            func.strftime("%Y-%m-%d", StockRecordDB.created_at).label("date"),
            func.sum(StockRecordDB.stock_in).label("stock_in"),
            func.sum(StockRecordDB.stock_out).label("stock_out")
        ).filter(
            StockRecordDB.is_deleted == 0,
            StockRecordDB.created_at >= cutoff_date
        ).group_by(
            func.strftime("%Y-%m-%d", StockRecordDB.created_at)
        ).order_by("date").all()

        data = []
        cumulative_stock = initial_stock
        for date, stock_in, stock_out in records:
            stock_in = int(stock_in or 0)
            stock_out = int(stock_out or 0)
            cumulative_stock += (stock_in - stock_out)
            data.append(TrendDataPoint(
                date=date,
                stock_in=stock_in,
                stock_in_value=stock_in * weighted_price,
                stock_out=stock_out,
                stock_out_value=stock_out * weighted_price,
                current_stock=cumulative_stock,
                stock_value=cumulative_stock * weighted_price
            ))
        return TotalTrend(data=data)


# SPA 路由兜底（放在最后）
@app.get("/{full_path:path}")
def serve_spa(full_path: str):
    if STATIC_DIR.exists() and (STATIC_DIR / "index.html").exists():
        return FileResponse(str(STATIC_DIR / "index.html"))
    raise HTTPException(status_code=404, detail="Not found")


# 启动服务器（支持直接运行和打包后运行）
if getattr(sys, 'frozen', False) or __name__ == "__main__":
    import uvicorn
    import webbrowser
    import threading

    def open_browser():
        import time
        time.sleep(2)
        webbrowser.open('http://localhost:8000')

    print("Starting IWMS server...")
    print("Open browser at: http://localhost:8000")
    threading.Thread(target=open_browser, daemon=True).start()
    uvicorn.run(app, host="localhost", port=8000)
