import { useState } from 'react'
import { useRecords, useInventory, useProductDates, useBrandTrends, useProductTrends, useProductionDateTrend, useProductionDates, useUserData, useTotalTrends } from './api'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import './index.css'

function App() {
  const [activeTab, setActiveTab] = useState('inventory')

  return (
    <div className="container">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <div className="header" style={{ marginBottom: 0, flexShrink: 0 }}>
          <div className="bg-decor"></div>
          <h1 style={{ fontSize: '30px' }}>o(=•ェ•=)m  喵 🐱 汪 🐶 小 小 仓 🏠  U•ェ•*U</h1>
        </div>

        <div className="tabs" style={{ marginBottom: 0 }}>
          <button
            className={`tab ${activeTab === 'inventory' ? 'active' : ''}`}
            onClick={() => setActiveTab('inventory')}
          >
            库存视图
          </button>
          <button
            className={`tab ${activeTab === 'trends' ? 'active' : ''}`}
            onClick={() => setActiveTab('trends')}
          >
            变化趋势
          </button>
          <button
            className={`tab ${activeTab === 'records' ? 'active' : ''}`}
            onClick={() => setActiveTab('records')}
          >
            记录管理
          </button>
        </div>
      </div>

      {activeTab === 'inventory' ? <InventoryView /> :
       activeTab === 'trends' ? <TrendView /> :
       <RecordsView />}
    </div>
  )
}

function InventoryView() {
  const { brands, loading, refresh } = useInventory()
  const [expanded, setExpanded] = useState({})
  const [selectedProduct, setSelectedProduct] = useState(null)
  const { dates } = useProductDates(selectedProduct?.brand, selectedProduct?.product)

  // 小动物表情数组
  const animals = ['🐱', '🐶', '🐭', '🐹', '🐰', '🦊', '🐻', '🐼', '🐨', '🐯', '🦁', '🐮', '🐷', '🐸', '🐵', '🐔', '🐧', '🐦', '🦆', '🦅']
  
  // 根据商品名称生成固定的随机动物
  const getAnimalEmoji = (productName) => {
    let hash = 0
    for (let i = 0; i < productName.length; i++) {
      hash = productName.charCodeAt(i) + ((hash << 5) - hash)
    }
    return animals[Math.abs(hash) % animals.length]
  }

  const toggleBrand = (brand) => {
    setExpanded(prev => ({
      ...prev,
      [brand]: !prev[brand],
      [`${brand}_product`]: false
    }))
  }

  const toggleProduct = (brand, product) => {
    if (selectedProduct?.brand === brand && selectedProduct?.product === product) {
      setSelectedProduct(null)
    } else {
      setSelectedProduct({ brand, product })
    }
    setExpanded(prev => ({
      ...prev,
      [`${brand}_${product}`]: !prev[`${brand}_${product}`]
    }))
  }

  if (loading) return <div className="empty">加载中...</div>
  if (!brands.length) return <div className="empty">暂无库存数据</div>

  // 计算总统计
  const totalStock = brands.reduce((sum, b) => sum + (b.total_stock || 0), 0)
  const totalValue = brands.reduce((sum, b) => sum + (b.total_stock_value || 0), 0)

  return (
    <div className="card">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
        <button className="btn btn-secondary" onClick={refresh}>
          刷新
        </button>
        <div style={{ fontSize: '14px', fontWeight: 500, color: '#1976d2' }}>
          总库存: {totalStock} | 总金额: {totalValue.toFixed(2)}
        </div>
      </div>

       {brands.map(item => (
        <div key={item.brand}>
          <div className="tree-item">
            <div className="tree-header" onClick={() => toggleBrand(item.brand)}>
              <span className="expand">{expanded[item.brand] ? '▼' : '▶'}</span>
              <span className="name">📦 {item.brand}</span>
              <span className="value" className={item.total_stock < 0 ? 'value negative' : 'value'}>
                库存: {item.total_stock}
              </span>
              <span className="value">
                金额: {item.total_stock_value?.toFixed(2) || 0}
              </span>
            </div>
            {expanded[item.brand] && (
              <div className="tree-children">
                {item.products.map(product => (
                  <div key={product.product_name}>
                    <div className="tree-item">
                      <div
                        className="tree-header"
                        onClick={() => toggleProduct(item.brand, product.product_name)}
                      >
                        <span className="expand">
                          {selectedProduct?.brand === item.brand && selectedProduct?.product === product.product_name
                            ? '▼' : '▶'}
                        </span>
                        <span className="name">{getAnimalEmoji(product.product_name)} {product.product_name}</span>
                        <span className="value" className={product.current_stock < 0 ? 'value negative' : 'value'}>
                          库存: {product.current_stock}
                        </span>
                        <span className="value">
                           金额: {product.stock_value?.toFixed(2) || 0}
                         </span>
                         <span className="value">
                           单价: {product.latest_unit_price || 0}
                         </span>
                      </div>
                      {selectedProduct?.brand === item.brand && selectedProduct?.product === product.product_name && (
                        <div className="tree-children">
                          {dates.length > 0 ? (
                             dates.map(date => (
                               <div key={date.production_date} className="date-detail">
                                 <span>{date.production_date}</span>
                                 <span>入库: {date.stock_in}</span>
                                 <span>出库: {date.stock_out}</span>
                                 <span className={date.current_stock >= 0 ? 'stock-positive' : 'stock-negative'}>
                                   当前: {date.current_stock}
                                 </span>
                                 <span>单价: {date.latest_unit_price || 0}</span>
                               </div>
                             ))
                          ) : (
                            <div className="date-detail">无日期明细</div>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}

function TrendView() {
  const [trendTab, setTrendTab] = useState('total')
  const [dimension, setDimension] = useState('day')
  const [days, setDays] = useState(30)
  const [selectedBrand, setSelectedBrand] = useState(null)
  const [selectedProduct, setSelectedProduct] = useState(null)
  const [selectedProductionDate, setSelectedProductionDate] = useState(null)
  const { brands, loading: brandsLoading, refresh: refreshBrandTrends } = useBrandTrends(dimension, days)
  const { products, loading: productsLoading } = useProductTrends(selectedBrand, dimension, days)
  const { dates: productionDates, loading: datesLoading } = useProductionDates(selectedBrand, selectedProduct?.product_name)
  const { trend: productDateTrend, loading: dateTrendLoading } = useProductionDateTrend(selectedBrand, selectedProduct?.product_name, selectedProductionDate)
  const { trend: totalTrend, loading: totalLoading } = useTotalTrends(dimension, days)

  const handleBack = () => {
    if (selectedProductionDate) {
      setSelectedProductionDate(null)
    } else if (selectedProduct) {
      setSelectedProduct(null)
    } else if (selectedBrand) {
      setSelectedBrand(null)
    }
  }

  const getBreadcrumb = () => {
    const items = [<span key="home" onClick={() => { setSelectedBrand(null); setSelectedProduct(null); setSelectedProductionDate(null) }} style={{ cursor: 'pointer', color: '#1976d2' }}>品牌趋势</span>]
    if (selectedBrand) {
      items.push(<span key="brand"> &gt; {selectedBrand}</span>)
      if (selectedProduct) {
        items.push(<span key="product"> &gt; {selectedProduct.product_name}</span>)
        if (selectedProductionDate) {
          items.push(<span key="date"> &gt; {selectedProductionDate}</span>)
        }
      }
    }
    return items
  }

  return (
    <div className="card">
      <div className="form" style={{ marginBottom: '20px' }}>
        <div className="form-group">
          <label>时间维度</label>
          <select value={dimension} onChange={e => setDimension(e.target.value)} style={{ width: '100%', padding: '8px' }}>
            <option value="day">按日</option>
            <option value="week">按周</option>
            <option value="month">按月</option>
          </select>
        </div>
        <div className="form-group">
          <label>查询天数</label>
          <input
            type="number"
            min="7"
            max="365"
            value={days}
            onChange={e => setDays(parseInt(e.target.value))}
            style={{ width: '100%', padding: '8px' }}
          />
        </div>
        <button className="btn btn-secondary" onClick={() => {
          refreshBrandTrends()
        }}>刷新</button>
      </div>

      {brandsLoading ? (
        <div className="empty">加载中...</div>
      ) : !brands.length ? (
        <div className="empty">暂无趋势数据</div>
      ) : (
        <div>
          <div style={{ marginBottom: '15px' }}>{getBreadcrumb()}</div>

          {totalLoading ? null : totalTrend.data?.length > 0 && (
            <div style={{ marginBottom: '40px' }}>
              <h3 style={{ marginBottom: '15px' }}>总趋势</h3>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={totalTrend.data}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="current_stock" name="总库存" stroke="#1976d2" strokeWidth={2} />
                  <Line type="monotone" dataKey="stock_value" name="库存金额" stroke="#ff9800" />
                  <Line type="monotone" dataKey="stock_in" name="入库" stroke="#4caf50" />
                  <Line type="monotone" dataKey="stock_in_value" name="入库金额" stroke="#8bc34a" />
                  <Line type="monotone" dataKey="stock_out" name="出库" stroke="#f44336" />
                  <Line type="monotone" dataKey="stock_out_value" name="出库金额" stroke="#e91e63" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
          
          {selectedProductionDate ? (
            <div>
              <button className="btn btn-secondary" onClick={handleBack} style={{ marginBottom: '15px' }}>
                返回生产日期列表
              </button>
              <h3 style={{ marginBottom: '15px' }}>{selectedBrand} - {selectedProduct.product_name} - {selectedProductionDate} 趋势</h3>
              {dateTrendLoading ? (
                <div className="empty">加载中...</div>
              ) : !productDateTrend.length ? (
                <div className="empty">暂无生产日期趋势数据</div>
              ) : (
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={productDateTrend}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="date" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="current_stock" name="当前库存" stroke="#1976d2" strokeWidth={2} />
                    <Line type="monotone" dataKey="stock_in" name="入库" stroke="#4caf50" />
                    <Line type="monotone" dataKey="stock_out" name="出库" stroke="#f44336" />
                  </LineChart>
                </ResponsiveContainer>
              )}
            </div>
          ) : selectedProduct ? (
            <div>
              <button className="btn btn-secondary" onClick={handleBack} style={{ marginBottom: '15px' }}>
                返回商品列表
              </button>
              <h3 style={{ marginBottom: '15px' }}>{selectedBrand} - {selectedProduct.product_name} - 生产日期列表</h3>
              {datesLoading ? (
                <div className="empty">加载中...</div>
              ) : !productionDates.length ? (
                <div className="empty">暂无生产日期数据</div>
              ) : (
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px' }}>
                  {productionDates.map(date => (
                    <button
                      key={date}
                      className="btn btn-primary"
                      onClick={() => setSelectedProductionDate(date)}
                    >
                      {date}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ) : selectedBrand ? (
            <div>
              <button className="btn btn-secondary" onClick={handleBack} style={{ marginBottom: '15px' }}>
                返回品牌列表
              </button>
              <h3 style={{ marginBottom: '15px' }}>{selectedBrand} - 商品趋势</h3>
              {productsLoading ? (
                <div className="empty">加载中...</div>
              ) : !products.length ? (
                <div className="empty">暂无商品数据</div>
              ) : (
                products.map(product => (
                  <div key={product.product_name} style={{ marginBottom: '30px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                      <h4 style={{ margin: 0 }}>{product.product_name}</h4>
                      <button className="btn btn-primary" onClick={() => setSelectedProduct(product)}>
                        查看生产日期详情
                      </button>
                    </div>
                    <ResponsiveContainer width="100%" height={250}>
                      <LineChart data={product.data}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="date" />
                        <YAxis />
                        <Tooltip />
                        <Legend />
                        <Line type="monotone" dataKey="current_stock" name="当前库存" stroke="#1976d2" strokeWidth={2} />
                        <Line type="monotone" dataKey="stock_in" name="入库" stroke="#4caf50" />
                        <Line type="monotone" dataKey="stock_in_value" name="入库金额" stroke="#8bc34a" />
                        <Line type="monotone" dataKey="stock_out" name="出库" stroke="#f44336" />
                        <Line type="monotone" dataKey="stock_out_value" name="出库金额" stroke="#e91e63" />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                ))
              )}
            </div>
          ) : (
            brands.map(brand => (
              <div key={brand.brand} style={{ marginBottom: '30px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                  <h3 style={{ margin: 0 }}>{brand.brand}</h3>
                  <button className="btn btn-primary" onClick={() => setSelectedBrand(brand.brand)}>
                    查看商品详情
                  </button>
                </div>
                <ResponsiveContainer width="100%" height={250}>
                  <LineChart data={brand.data}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="date" />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="current_stock" name="当前库存" stroke="#1976d2" strokeWidth={2} />
                    <Line type="monotone" dataKey="stock_value" name="库存金额" stroke="#ff9800" />
                    <Line type="monotone" dataKey="stock_in" name="入库" stroke="#4caf50" />
                    <Line type="monotone" dataKey="stock_in_value" name="入库金额" stroke="#8bc34a" />
                    <Line type="monotone" dataKey="stock_out" name="出库" stroke="#f44336" />
                    <Line type="monotone" dataKey="stock_out_value" name="出库金额" stroke="#e91e63" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  )
}

function RecordsView() {
  const {
    records,
    loading,
    createRecord,
    updateRecord,
    deleteRecord,
    restoreRecord
  } = useRecords()

  const { brands: inventoryBrands } = useInventory()

  const { userData, updateUserData } = useUserData()

  const [formData, setFormData] = useState({
    brand: userData.brand || '',
    product_name: userData.product_name || '',
    production_date: userData.production_date || '',
    stock_in: 0,
    stock_out: 0,
    unit_price: 0
  })
  const [editingId, setEditingId] = useState(null)

  // 筛选和排序状态
  const [filterBrand, setFilterBrand] = useState('')
  const [filterProduct, setFilterProduct] = useState('')
  const [showDeleted, setShowDeleted] = useState(false)
  const [showModified, setShowModified] = useState(false)
  const [sortField, setSortField] = useState('id')
  const [sortOrder, setSortOrder] = useState('desc')

  // 获取所有品牌和商品用于筛选
  const brands = [...new Set(records.map(r => r.brand))].sort()
  const products = [...new Set(records.filter(r => !filterBrand || r.brand === filterBrand).map(r => r.product_name))].sort()

  // 筛选和排序逻辑
  const filteredRecords = records
    .filter(r => !filterBrand || r.brand.includes(filterBrand))
    .filter(r => !filterProduct || r.product_name.includes(filterProduct))
    .filter(r => showDeleted || !r.is_deleted)
    .filter(r => !showModified || r.is_modified)
    .sort((a, b) => {
      let aVal, bVal
      switch(sortField) {
        case 'stock_in': aVal = a.stock_in; bVal = b.stock_in; break
        case 'stock_out': aVal = a.stock_out; bVal = b.stock_out; break
        case 'stock_in_value': aVal = a.stock_in_value || 0; bVal = b.stock_in_value || 0; break
        case 'stock_out_value': aVal = a.stock_out_value || 0; bVal = b.stock_out_value || 0; break
        case 'unit_price': aVal = a.unit_price || 0; bVal = b.unit_price || 0; break
        case 'production_date':
          aVal = a.production_date || '0000-00-00'
          bVal = b.production_date || '0000-00-00'
          break
        case 'created_at':
        case 'updated_at':
          aVal = new Date(a[sortField]).getTime()
          bVal = new Date(b[sortField]).getTime()
          break
        default:
          aVal = a[sortField]
          bVal = b[sortField]
      }
      if (sortOrder === 'asc') {
        return aVal > bVal ? 1 : -1
      } else {
        return aVal < bVal ? 1 : -1
      }
    })

  // 计算统计信息
  const stats = filteredRecords.reduce((acc, r) => {
    acc.totalStockIn += r.stock_in || 0
    acc.totalStockOut += r.stock_out || 0
    acc.totalStockInValue += r.stock_in_value || 0
    acc.totalStockOutValue += r.stock_out_value || 0
    return acc
  }, { totalStockIn: 0, totalStockOut: 0, totalStockInValue: 0, totalStockOutValue: 0 })

  // 计算筛选条件下的库存总金额
  const filteredBrands = filterBrand ? [inventoryBrands.find(b => b.brand === filterBrand)] : inventoryBrands
  const inventoryTotalValue = (filteredBrands || []).reduce((sum, brand) => {
    if (!brand) return sum
    if (filterProduct) {
      const product = brand.products?.find(p => p.product_name.includes(filterProduct))
      return sum + (product?.stock_value || 0)
    }
    return sum + (brand.total_stock_value || 0)
  }, 0)

  const handleSubmit = async (e) => {
    e.preventDefault()

    updateUserData({
      brand: formData.brand,
      product_name: formData.product_name,
      production_date: formData.production_date
    })

    // 检查库存是否为负数
    const stockIn = parseInt(formData.stock_in) || 0
    const stockOut = parseInt(formData.stock_out) || 0

    if (stockOut > stockIn) {
      // 获取当前该商品组合的库存
      const existingRecords = records.filter(
        r => r.brand === formData.brand &&
             r.product_name === formData.product_name &&
             r.production_date === formData.production_date &&
             r.id !== editingId &&
             !r.is_deleted
      )
      const currentStock = existingRecords.reduce(
        (sum, r) => sum + (r.stock_in - r.stock_out), 0
      )

      const newStock = currentStock + stockIn - stockOut
      if (newStock < 0) {
        alert(`库存不能为负数！\n当前库存: ${currentStock}\n本次入库: ${stockIn}\n本次出库: ${stockOut}\n剩余库存: ${newStock}`)
        return
      }
    }

    if (editingId) {
      await updateRecord(editingId, formData)
      setEditingId(null)
    } else {
      await createRecord(formData)
    }
    setFormData({ brand: userData.brand || '', product_name: userData.product_name || '', production_date: userData.production_date || '', stock_in: 0, stock_out: 0, unit_price: 0 })
  }

  const handleEdit = (record) => {
    setFormData({
      brand: record.brand,
      product_name: record.product_name,
      production_date: record.production_date || '',
      stock_in: record.stock_in,
      stock_out: record.stock_out,
      unit_price: record.unit_price || 0
    })
    setEditingId(record.id)
  }

  const handleFill = (record) => {
    setFormData({
      brand: record.brand,
      product_name: record.product_name,
      production_date: record.production_date || '',
      stock_in: 0,
      stock_out: 0,
      unit_price: record.unit_price || 0
    })
    setEditingId(null)
  }

  const handleDelete = async (id) => {
    if (window.confirm('确认删除此记录？')) {
      await deleteRecord(id)
    }
  }

  const handleRestore = async (id) => {
    if (window.confirm('确认恢复此记录？')) {
      await restoreRecord(id)
    }
  }

  const resetForm = () => {
    setFormData({ brand: userData.brand || '', product_name: userData.product_name || '', production_date: userData.production_date || '', stock_in: 0, stock_out: 0, unit_price: 0 })
    setEditingId(null)
  }

  if (loading) return <div className="empty">加载中...</div>

  return (
    <div className="card" style={{ height: 'calc(100vh - 180px)', display: 'flex', flexDirection: 'column' }}>
      <div style={{ flexShrink: 0 }}>
        <form className="form" onSubmit={handleSubmit} style={{ marginBottom: '15px' }}>
          <div className="form-group">
            <label>品牌 *</label>
            <input
              value={formData.brand}
              onChange={e => setFormData({ ...formData, brand: e.target.value })}
              required
            />
          </div>
          <div className="form-group">
            <label>商品名称 *</label>
            <input
              value={formData.product_name}
              onChange={e => setFormData({ ...formData, product_name: e.target.value })}
              required
            />
          </div>
          <div className="form-group">
            <label>生产日期 (YYYY-MM-DD)</label>
            <input
              type="date"
              value={formData.production_date}
              onChange={e => setFormData({ ...formData, production_date: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label>入库数量</label>
            <input
              type="number"
              min="0"
              value={formData.stock_in}
              onChange={e => setFormData({ ...formData, stock_in: parseInt(e.target.value) || 0 })}
            />
          </div>
          <div className="form-group">
            <label>出库数量</label>
            <input
              type="number"
              min="0"
              value={formData.stock_out}
              onChange={e => setFormData({ ...formData, stock_out: parseInt(e.target.value) || 0 })}
            />
          </div>
          <div className="form-group">
            <label>单价</label>
            <input
              type="number"
              min="0"
              step="0.01"
              value={formData.unit_price}
              onChange={e => setFormData({ ...formData, unit_price: parseFloat(e.target.value) || 0 })}
            />
          </div>
          <div style={{ display: 'flex', gap: '10px', alignItems: 'flex-end' }}>
            <button type="submit" className="btn btn-primary">
              {editingId ? '更新' : '新增'}
            </button>
            {editingId && <button type="button" className="btn btn-secondary" onClick={resetForm}>取消</button>}
          </div>
        </form>
      </div>

      <div style={{ flexShrink: 0, padding: '10px 0' }}>
        <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', alignItems: 'center' }}>
          <input
            type="text"
            placeholder="筛选品牌..."
            value={filterBrand}
            onChange={e => setFilterBrand(e.target.value)}
            style={{ padding: '6px 10px', border: '1px solid #ddd', borderRadius: '4px', fontSize: '13px' }}
          />
          <input
            type="text"
            placeholder="筛选商品..."
            value={filterProduct}
            onChange={e => setFilterProduct(e.target.value)}
            style={{ padding: '6px 10px', border: '1px solid #ddd', borderRadius: '4px', fontSize: '13px' }}
          />
          <label style={{ fontSize: '13px', display: 'flex', alignItems: 'center', gap: '5px' }}>
            <input type="checkbox" checked={showDeleted} onChange={e => setShowDeleted(e.target.checked)} />
            显示已删除
          </label>
          <label style={{ fontSize: '13px', display: 'flex', alignItems: 'center', gap: '5px' }}>
            <input type="checkbox" checked={showModified} onChange={e => setShowModified(e.target.checked)} />
            仅显示修改
          </label>
          <select value={sortField} onChange={e => setSortField(e.target.value)} style={{ padding: '6px 10px', border: '1px solid #ddd', borderRadius: '4px', fontSize: '13px' }}>
            <option value="id">按ID</option>
            <option value="created_at">按创建时间</option>
            <option value="updated_at">按更新时间</option>
            <option value="brand">按品牌</option>
            <option value="product_name">按商品</option>
            <option value="production_date">按生产日期</option>
            <option value="stock_in">按入库数量</option>
            <option value="stock_out">按出库数量</option>
            <option value="stock_in_value">按入库金额</option>
            <option value="stock_out_value">按出库金额</option>
            <option value="unit_price">按单价</option>
          </select>
          <select value={sortOrder} onChange={e => setSortOrder(e.target.value)} style={{ padding: '6px 10px', border: '1px solid #ddd', borderRadius: '4px', fontSize: '13px' }}>
            <option value="desc">降序</option>
            <option value="asc">升序</option>
          </select>
          <button className="btn btn-secondary" onClick={() => { setFilterBrand(''); setFilterProduct(''); setShowDeleted(false); setShowModified(false); setSortField('id'); setSortOrder('desc') }}>
            重置
          </button>
        </div>
      </div>

      <div style={{ flex: 1, overflow: 'auto' }}>
        <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>品牌</th>
            <th>商品名称</th>
            <th>生产日期</th>
            <th>入库</th>
            <th>入库金额</th>
            <th>出库</th>
            <th>出库金额</th>
            <th>单价</th>
            <th>更新时间</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          {filteredRecords.map(record => (
            <tr
              key={record.id}
              className={
                record.is_deleted ? 'deleted-row' : 
                record.is_modified ? 'modified-row' : ''
              }
              onClick={(e) => {
                if (!e.target.closest('button')) {
                  handleFill(record)
                }
              }}
              style={{ cursor: 'pointer' }}
            >
              <td>{record.id}</td>
              <td>{record.brand}</td>
              <td>{record.product_name}</td>
              <td>{record.production_date || '-'}</td>
              <td>{record.stock_in}</td>
              <td>{record.stock_in_value?.toFixed(2) || 0}</td>
              <td>{record.stock_out}</td>
              <td>{record.stock_out_value?.toFixed(2) || 0}</td>
              <td>{record.unit_price || 0}</td>
              <td>{record.updated_at}</td>
              <td>
                <div className="actions">
                  {record.is_deleted ? (
                    <button className="btn btn-success" onClick={(e) => { e.stopPropagation(); handleRestore(record.id); }}>恢复</button>
                  ) : (
                    <>
                      <button className="btn btn-primary" onClick={(e) => { e.stopPropagation(); handleEdit(record); }}>编辑</button>
                      <button className="btn btn-secondary" onClick={(e) => { e.stopPropagation(); handleFill(record); }}>填充</button>
                      <button className="btn btn-danger" onClick={(e) => { e.stopPropagation(); handleDelete(record.id); }}>删除</button>
                    </>
                  )}
                </div>
              </td>
            </tr>
          ))}
          </tbody>
        </table>

        {!records.length && <div className="empty">暂无记录</div>}
      </div>

      {/* 统计信息 - 固定在底部 */}
      <div style={{ flexShrink: 0, padding: '10px 12px', borderTop: '1px solid #e0e0e0', fontWeight: 600, display: 'flex', justifyContent: 'space-around', flexWrap: 'wrap', gap: '10px', backgroundColor: '#fafafa' }}>
        <span>统计: {filteredRecords.length} 条记录</span>
        <span>入库数: {stats.totalStockIn}</span>
        <span>入库金额: {stats.totalStockInValue.toFixed(2)}</span>
        <span>出库数: {stats.totalStockOut}</span>
        <span>出库金额: {stats.totalStockOutValue.toFixed(2)}</span>
        <span>库存金额: {inventoryTotalValue.toFixed(2)}</span>
      </div>
    </div>
  )
}

export default App
