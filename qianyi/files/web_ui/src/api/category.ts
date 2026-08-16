import http from './http'
import type { Category, CategoryCreate, CategoryMp } from '@/types/category'

/** 获取分类列表（每个分类附带 mp_count 公众号数量） */
export const listCategories = () => {
  return http.get<{ list: Category[]; total: number }>('/wx/categories')
}

/** 创建分类 */
export const createCategory = (data: CategoryCreate) => {
  return http.post('/wx/categories', data)
}

/** 更新分类 */
export const updateCategory = (id: string, data: CategoryCreate) => {
  return http.put(`/wx/categories/${id}`, data)
}

/** 删除分类 */
export const deleteCategory = (id: string) => {
  return http.delete(`/wx/categories/${id}`)
}

/** 获取分类下的公众号列表 */
export const getCategoryMps = (id: string) => {
  return http.get<CategoryMp[]>(`/wx/categories/${id}/mps`)
}

/** 批量绑定公众号到分类（单选语义：公众号会自动移出旧分类） */
export const bindCategoryMps = (id: string, mp_ids: string[]) => {
  return http.put(`/wx/categories/${id}/mps`, { mp_ids })
}

/** 解绑单个公众号 */
export const unbindCategoryMp = (categoryId: string, mpId: string) => {
  return http.delete(`/wx/categories/${categoryId}/mps/${mpId}`)
}
