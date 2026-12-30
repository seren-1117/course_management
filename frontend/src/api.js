import axios from 'axios'
const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api', timeout: 12000 })
api.interceptors.request.use(config => { const token = localStorage.getItem('course-token'); if (token) config.headers.Authorization = `Bearer ${token}`; return config })
api.interceptors.response.use(r => r, e => { if (e.response?.status === 401) { localStorage.removeItem('course-token'); localStorage.removeItem('course-user'); location.reload() } return Promise.reject(e) })
export default api
