# 库存管理系统 - SPEC

## 1. 项目概述

- **项目名称**: IWMS (Inventory Warehouse Management System)
- **类型**: Web 全栈应用 (可打包为 exe)
- **核心功能**: 记录商品出入库流水，支持追溯、回退、修改，实时展示库存视图，三级钻取趋势图
- **目标用户**: 仓库管理人员

## 2. 技术栈

- **后端**: Python + FastAPI + SQLite
- **前端**: React + Vite + Recharts
- **打包**: PyInstaller
- **API**: RESTful (POST + 请求体)

## 3. 数据模型

### 3.1 记录表 (stock_records) - 流水表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 主键，自增 |
| brand | TEXT NOT NULL | 品牌 |
| product_name | TEXT NOT NULL | 商品名称 |
| production_date | TEXT | 生产日期 (YYYY-MM-DD) |
| stock_in | INTEGER DEFAULT 0 | 入库数量 |
| stock_out | INTEGER DEFAULT 0 | 出库数量 |
| unit_price | FLOAT DEFAULT 0.0 | 单价（与品牌+商品+生产日期组合关联） |
| created_at | TEXT | 创建时间 |
| updated_at | TEXT | 更新时间 |
| is_deleted | INTEGER DEFAULT 0 | 软删除标记 |
| is_modified | INTEGER DEFAULT 0 | 修改标记 |

### 3.2 汇总表 (inventory_summary) - 库存快照表

| 字段 | 类型 | 说明 |
|------|------|------|
| brand | TEXT PK | 品牌 |
| product_name | TEXT PK | 商品名称 |
| production_date | TEXT PK | 生产日期 |
| total_stock_in | INTEGER DEFAULT 0 | 总入库数量 |
| total_stock_out | INTEGER DEFAULT 0 | 总出库数量 |
| current_stock | INTEGER DEFAULT 0 | 当前库存 |
| latest_unit_price | FLOAT DEFAULT 0.0 | 最新单价（按品牌+商品+生产日期组合） |
| record_count | INTEGER DEFAULT 0 | 关联流水记录数 |
| last_updated | TEXT | 最后更新时间 |

**设计说明**：
- 主键为 (brand, product_name, production_date) 组合键
- 库存查询直接从汇总表读取，无需实时聚合
- 流水记录的增删改会自动触发汇总表更新，同步更新 `latest_unit_price`
- **单价与组合关联**：单价按 (brand, product_name, production_date) 组合管理，更新记录时同步更新该组合的最新单价

## 4. 功能需求

### 4.1 记录管理

- **新增记录**: 品牌、商品、生产日期、入库数量、出库数量、单价
- **修改记录**: 可修改任意字段（更新单价后，汇总表的最新单价自动同步）
- **删除记录**: 软删除，可回退
- **回退记录**: 恢复软删除的记录
- **自动更新**: 以上操作自动同步更新汇总表（含最新单价）
- **用户数据缓存**: 品牌/商品/生产日期缓存到浏览器 localStorage
- **统计信息**: 表底显示入库数/金额、出库数/金额、库存金额（按筛选条件动态计算）
- **排序**: 按更新时间排序，支持多字段筛选/排序
- **显示**: 记录列表显示更新时间

### 4.2 库存视图

- 从汇总表快速读取
- 按品牌聚合（按总库存降序），展示每个商品:
  - 品牌、商品名称、当前库存、库存金额、**最新单价**
  - 展开商品后，生产日期明细显示：入库/出库/当前库存/**单价**
- 支持三层展开：品牌 -> 商品 -> 生产日期
- **排序**: 品牌按总库存降序，商品按当前库存降序（过滤库存≤0商品）

### 4.3 变化趋势（三级钻取）

- **时间维度**: 日/周/月
- **一级**: 品牌趋势图（点击进入二级）
- **二级**: 品牌+商品趋势图（点击进入三级）
- **三级**: 品牌+商品+生产日期趋势图
- **X轴**: record created_at（记录创建时间）
- **计算逻辑**:
  - 累计库存：基于历史记录按时间维度累加计算
  - 库存金额：累计库存 × 汇总表最新单价（最新价格视角，更新价格后曲线同步）

## 5. API 设计

| 方法 | 路径 | 请求体 | 说明 |
|------|------|-------|-------|
| POST | /api/records | StockRecordCreate | 新增记录（含单价） |
| GET | /api/records | - | 获取记录列表（返回更新时间） |
| GET | /api/records/{id} | - | 获取单条记录 |
| PUT | /api/records/{id} | StockRecordUpdate | 修改记录（同步更新汇总表单价） |
| DELETE | /api/records/{id} | - | 软删除记录 |
| POST | /api/records/{id}/restore | - | 回退记录 |
| GET | /api/inventory/brand | - | 品牌库存视图（含最新单价，按库存排序） |
| GET | /api/inventory/brand/{brand} | - | 某品牌下商品库存（按库存降序） |
| GET | /api/inventory/brand/{brand}/product/{product} | - | 某商品日期明细（含最新单价） |
| POST | /api/trends/brand | {dimension, days} | 品牌趋势（累计库存+最新单价计算） |
| POST | /api/trends/brand/{brand} | {dimension, days} | 商品趋势（累计库存+最新单价计算） |
| POST | /api/trends/brand/{brand}/product/{product} | {dimension, days} | 单商品趋势（累计库存+最新单价计算） |
| POST | /api/trends/total | {dimension, days} | 总趋势（累计库存+加权平均单价） |

**注意**:
- 趋势API使用POST+请求体
- 库存视图和趋势均使用汇总表的 `latest_unit_price` 作为最新单价

## 6. 页面设计

### 6.1 库存视图页面 (可展开树)

- 顶层: 品牌列表 + 总库存（按总库存降序）
- 二层: 品牌 -> 商品列表 + 当前库存 + **库存金额** + **最新单价**（按库存降序，过滤库存≤0）
- 三层: 商品 -> 生产日期明细 + 入库/出库/当前库存 + **单价**
- 点击商品行可展开生产日期明细

### 6.2 记录管理页面

- 表格展示所有记录（显示**更新时间**）
- 支持新增、编辑、删除、回退
- 预填充缓存的用户数据
- 筛选/排序：品牌、商品、时间、出入库数量/金额、单价
- 统计信息（flex布局均匀分布）: 入库数/金额、出库数/金额、**库存金额**

### 6.3 变化趋势页面

- 时间维度选择器：日/周/月
- 查询天数自定义（7-365天）
- 面包屑导航
- 三级钻取: 品牌 -> 商品 -> 生产日期
- 折线图: 当前库存、库存金额、入库、入库金额、出库、出库金额

## 7. 验收标准

- [x] 可新增出入库记录（含单价）
- [x] 可修改记录（含单价，汇总表同步更新）
- [x] 可软删除并回退
- [x] 库存视图按 品牌->商品->日期 层级展示
- [x] 库存视图显示最新单价（品牌级、生产日期级）
- [x] 库存视图按库存排序（品牌降序、商品降序）
- [x] 前端页面可访问
- [x] 汇总表自动同步更新（含 latest_unit_price）
- [x] 趋势曲线图展示（累计库存+最新单价计算）
- [x] 支持日/周/月维度切换
- [x] 三级钻取（品牌->商品->生产日期）
- [x] 用户数据缓存到浏览器
- [x] 可打包为exe
- [x] 记录管理显示更新时间（替代创建时间）
- [x] 记录管理底部统计含库存金额
- [x] 价格字段使用 Float 类型（支持小数）

## 8. 打包命令

```bash
# 安装 pyinstaller
pip install pyinstaller

# 打包
pyinstaller build.spec

# 运行
./dist/IWMS.exe
```