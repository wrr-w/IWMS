"""
数据库连接和初始化
"""
from datetime import datetime

from sqlalchemy import create_engine, Column, Integer, String, Text, UniqueConstraint, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# SQLite 数据库文件
DATABASE_URL = "sqlite:///./iwms.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


class StockRecordDB(Base):
    __tablename__ = "stock_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    brand = Column(String(100), nullable=False)
    product_name = Column(String(200), nullable=False)
    production_date = Column(String(10), nullable=True)
    stock_in = Column(Integer, default=0)
    stock_out = Column(Integer, default=0)
    unit_price = Column(Float, default=0.0)
    created_at = Column(String(20), default=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    updated_at = Column(String(20), default=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    is_deleted = Column(Integer, default=0)
    is_modified = Column(Integer, default=0)

class InventorySummaryDB(Base):
    __tablename__ = "inventory_summary"

    brand = Column(String(100), primary_key=True)
    product_name = Column(String(200), primary_key=True)
    production_date = Column(String(10), primary_key=True)
    total_stock_in = Column(Integer, default=0)
    total_stock_out = Column(Integer, default=0)
    current_stock = Column(Integer, default=0)
    latest_unit_price = Column(Float, default=0.0)
    record_count = Column(Integer, default=0)
    last_updated = Column(String(20), default=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    __table_args__ = (
        UniqueConstraint("brand", "product_name", "production_date", name="uix_brand_product_date"),
    )


def init_db():
    """初始化数据库，创建所有表"""
    Base.metadata.create_all(bind=engine)


def get_db():
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def update_summary(db, brand: str, product_name: str, production_date: str):
    """更新汇总表"""
    from sqlalchemy import func

    # 处理 NULL 值
    date_value = production_date if production_date else None

    # 计算该组合的汇总数据
    filters = [
        StockRecordDB.brand == brand,
        StockRecordDB.product_name == product_name,
        StockRecordDB.is_deleted == 0
    ]

    if date_value is None:
        filters.append(StockRecordDB.production_date.is_(None))
    else:
        filters.append(StockRecordDB.production_date == date_value)

    query = db.query(
        func.sum(StockRecordDB.stock_in).label("stock_in"),
        func.sum(StockRecordDB.stock_out).label("stock_out"),
        func.count(StockRecordDB.id).label("count")
    ).filter(*filters).group_by(
        StockRecordDB.brand,
        StockRecordDB.product_name,
        StockRecordDB.production_date
    )

    result = query.first()

    # 查找或创建汇总记录
    summary_filters = [
        InventorySummaryDB.brand == brand,
        InventorySummaryDB.product_name == product_name
    ]

    if date_value is None:
        summary_filters.append(InventorySummaryDB.production_date.is_(None))
    else:
        summary_filters.append(InventorySummaryDB.production_date == date_value)

    summary = db.query(InventorySummaryDB).filter(*summary_filters).first()

    # 查询该组合的最新价格
    latest_price = db.query(StockRecordDB.unit_price).filter(
        StockRecordDB.brand == brand,
        StockRecordDB.product_name == product_name,
        StockRecordDB.production_date == date_value if date_value else StockRecordDB.production_date.is_(None),
        StockRecordDB.is_deleted == 0,
        StockRecordDB.unit_price > 0
    ).order_by(StockRecordDB.created_at.desc()).first()

    if result:
        stock_in = int(result.stock_in or 0)
        stock_out = int(result.stock_out or 0)
        count = int(result.count or 0)

        if summary:
            summary.total_stock_in = stock_in
            summary.total_stock_out = stock_out
            summary.current_stock = stock_in - stock_out
            summary.last_updated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        else:
            summary = InventorySummaryDB(
                brand=brand,
                product_name=product_name,
                production_date=date_value or "",
                total_stock_in=stock_in,
                total_stock_out=stock_out,
                current_stock=stock_in - stock_out
            )
            db.add(summary)

        # 更新最新价格
        if latest_price:
            summary.latest_unit_price = latest_price[0]
    elif summary:
        db.delete(summary)

    try:
        db.commit()
    except Exception:
        db.rollback()
        pass