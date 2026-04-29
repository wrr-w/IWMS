# IWMS - 库存管理系统

## 项目结构

```
IWMS/
├── backend/          # 后端 (FastAPI + SQLite)
│   ├── venv/        # Python 虚拟环境 (自动创建)
│   ├── static/      # 前端静态文件 (打包后自动生成)
│   ├── main.py      # 主应用
│   ├── models.py    # 数据模型
│   ├── database.py  # 数据库配置
│   └── requirements.txt
├── frontend/         # 前端 (React + Vite)
│   ├── src/
│   ├── node_modules/ (自动创建)
│   ├── dist/        # 构建输出 (打包后生成)
│   └── package.json
├── dist/            # 打包输出目录
│   └── IWMS.exe     # 打包后的可执行文件
├── build.spec       # PyInstaller 配置
├── build.bat        # 打包脚本 (CMD)
├── build.ps1        # 打包脚本 (PowerShell)
├── setup-env.bat    # 环境设置脚本 (CMD)
├── setup-env.ps1    # 环境设置脚本 (PowerShell)
├── start.bat        # 开发启动脚本 (CMD)
├── start.ps1        # 开发启动脚本 (PowerShell)
├── run-dist.bat     # 运行打包后的程序
└── SPEC.md          # 项目需求文档
```

## 打包成 EXE

### 方式一：PowerShell（推荐）

```powershell
.\build.ps1
```

### 方式二：CMD

```cmd
build.bat
```

打包完成后，可执行文件位于 `dist\IWMS.exe`

### 运行打包后的程序

```cmd
run-dist.bat
```

或直接运行 `dist\IWMS.exe`

## 开发模式

### PowerShell

```powershell
# 设置环境
.\setup-env.ps1

# 启动应用
.\start.ps1
```

### CMD

```cmd
# 设置环境
setup-env.bat

# 启动应用
start.bat
```

### 手动命令

#### 后端
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn main:app --host localhost --port 8000
```

#### 前端
```bash
cd frontend
npm install
npm run dev
```

## 访问地址

- **打包程序**: http://localhost:8000
- **开发前端**: http://localhost:3000
- **开发后端**: http://localhost:8000
- **API 文档**: http://localhost:8000/docs

## 功能说明

### 库存视图
- 按品牌展示库存层级（品牌 → 商品 → 日期明细）
- 可展开/收起查看详情
- 实时计算当前库存
- 显示最新单价和库存金额
- 按库存数量排序

### 记录管理
- 新增出入库记录（含单价）
- 编辑已有记录（同步更新汇总表单价）
- 软删除记录（可恢复）
- 查看所有记录列表（显示更新时间）
- 底部统计：入库/出库数量与金额、库存金额

### 变化趋势
- 三级钻取：品牌 → 商品 → 生产日期
- 支持日/周/月维度切换
- 累计库存计算，使用最新单价计算库存金额

## 技术栈

- **后端**: Python + FastAPI + SQLAlchemy + SQLite
- **前端**: React + Vite + Recharts
- **打包**: PyInstaller
