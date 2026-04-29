import { useState, useEffect } from 'react'
import axios from 'axios'

const API_BASE = '/api'

const STORAGE_KEY = 'iwms_user_data'

function loadUserData() {
  try {
    const data = localStorage.getItem(STORAGE_KEY)
    return data ? JSON.parse(data) : { brand: '', product_name: '', production_date: '' }
  } catch {
    return { brand: '', product_name: '', production_date: '' }
  }
}

function saveUserData(data) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data))
  } catch (e) {
    console.error('保存用户数据失败:', e)
  }
}

export function useUserData() {
  const [userData, setUserData] = useState(loadUserData)

  const updateUserData = (newData) => {
    const merged = { ...userData, ...newData }
    setUserData(merged)
    saveUserData(merged)
  }

  return { userData, updateUserData }
}

export function useRecords() {
  const [records, setRecords] = useState([])
  const [loading, setLoading] = useState(true)

  const fetchRecords = async () => {
    try {
      setLoading(true)
      const res = await axios.get(`${API_BASE}/records`, { params: { include_deleted: true } })
      setRecords(res.data)
    } catch (err) {
      console.error('获取记录失败:', err)
    } finally {
      setLoading(false)
    }
  }

  const createRecord = async (data) => {
    try {
      await axios.post(`${API_BASE}/records`, data)
      await fetchRecords()
      return true
    } catch (err) {
      const msg = err.response?.data?.detail || '创建记录失败'
      alert(msg)
      return false
    }
  }

  const updateRecord = async (id, data) => {
    try {
      await axios.put(`${API_BASE}/records/${id}`, data)
      await fetchRecords()
      return true
    } catch (err) {
      const msg = err.response?.data?.detail || '更新记录失败'
      alert(msg)
      return false
    }
  }

  const deleteRecord = async (id) => {
    try {
      await axios.delete(`${API_BASE}/records/${id}`)
      await fetchRecords()
      return true
    } catch (err) {
      console.error('删除记录失败:', err)
      return false
    }
  }

  const restoreRecord = async (id) => {
    try {
      await axios.post(`${API_BASE}/records/${id}/restore`)
      await fetchRecords()
      return true
    } catch (err) {
      console.error('恢复记录失败:', err)
      return false
    }
  }

  useEffect(() => {
    fetchRecords()
  }, [])

  return { records, loading, createRecord, updateRecord, deleteRecord, restoreRecord }
}

export function useInventory() {
  const [brands, setBrands] = useState([])
  const [loading, setLoading] = useState(true)

  const fetchInventory = async () => {
    try {
      setLoading(true)
      const res = await axios.get(`${API_BASE}/inventory/brand`)
      setBrands(res.data)
    } catch (err) {
      console.error('获取库存失败:', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchInventory()
  }, [])

  return { brands, loading, refresh: fetchInventory }
}

export function useProductDates(brand, product) {
  const [dates, setDates] = useState([])
  const [loading, setLoading] = useState(false)

  const fetchDates = async () => {
    if (!brand || !product) return
    try {
      setLoading(true)
      const res = await axios.get(`${API_BASE}/inventory/brand/${encodeURIComponent(brand)}/product/${encodeURIComponent(product)}`)
      setDates(res.data)
    } catch (err) {
      console.error('获取日期明细失败:', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchDates()
  }, [brand, product])

  return { dates, loading, refresh: fetchDates }
}

export function useBrandTrends(dimension = 'day', days = 30) {
  const [brands, setBrands] = useState([])
  const [loading, setLoading] = useState(true)

  const fetchTrends = async () => {
    try {
      setLoading(true)
      const res = await axios.post(`${API_BASE}/trends/brand`, { dimension, days })
      setBrands(res.data)
    } catch (err) {
      console.error('获取品牌趋势失败:', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchTrends()
  }, [dimension, days])

  return { brands, loading, refresh: fetchTrends }
}

export function useProductTrends(brand, dimension = 'day', days = 30) {
  const [products, setProducts] = useState([])
  const [loading, setLoading] = useState(true)

  const fetchTrends = async () => {
    if (!brand) return
    try {
      setLoading(true)
      const res = await axios.post(`${API_BASE}/trends/brand/${encodeURIComponent(brand)}`, { dimension, days })
      setProducts(res.data)
    } catch (err) {
      console.error('获取商品趋势失败:', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchTrends()
  }, [brand, dimension, days])

  return { products, loading, refresh: fetchTrends }
}

export function useProductionDateTrend(brand, product, productionDate) {
  const [trend, setTrend] = useState([])
  const [loading, setLoading] = useState(false)

  const fetchTrend = async () => {
    if (!brand || !product) return
    try {
      setLoading(true)
      const res = await axios.post(
        `${API_BASE}/trends/brand/${encodeURIComponent(brand)}/product/${encodeURIComponent(product)}/date/${encodeURIComponent(productionDate)}`
      )
      setTrend(res.data)
    } catch (err) {
      console.error('获取生产日期趋势失败:', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchTrend()
  }, [brand, product, productionDate])

  return { trend, loading, refresh: fetchTrend }
}

export function useProductionDates(brand, product) {
  const [dates, setDates] = useState([])
  const [loading, setLoading] = useState(true)

  const fetchDates = async () => {
    if (!brand || !product) return
    try {
      setLoading(true)
      const res = await axios.post(
        `${API_BASE}/trends/brand/${encodeURIComponent(brand)}/product/${encodeURIComponent(product)}/dates`
      )
      setDates(res.data)
    } catch (err) {
      console.error('获取生产日期列表失败:', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchDates()
  }, [brand, product])

  return { dates, loading, refresh: fetchDates }
}

export function useTotalTrends(dimension = 'day', days = 30) {
  const [trend, setTrend] = useState({ data: [] })
  const [loading, setLoading] = useState(true)

  const fetchTrend = async () => {
    try {
      setLoading(true)
      const res = await axios.post(`${API_BASE}/trends/total`, { dimension, days })
      setTrend(res.data)
    } catch (err) {
      console.error('获取总趋势失败:', err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchTrend()
  }, [dimension, days])

  return { trend, loading, refresh: fetchTrend }
}