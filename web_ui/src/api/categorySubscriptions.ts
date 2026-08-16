import http from './http'

export const UNCATEGORIZED_CATEGORY_ID = '__uncategorized__'

export interface CategorizedSubscription {
  id: string
  mp_id: string
  mp_name: string
  mp_cover: string
  mp_intro: string
  status: number
  created_at?: string | null
  category_id?: string | null
  category_name?: string | null
}

export interface CategorizedSubscriptionList {
  list: CategorizedSubscription[]
  total: number
  page: { limit: number; offset: number }
}

/** 分类扩展接口，独立于上游 /wx/mps。 */
export const getCategorizedSubscriptions = (params?: {
  page?: number
  pageSize?: number
  kw?: string
  status?: number
  categoryId?: string
}) => {
  const pageSize = params?.pageSize || 10
  return http.get<CategorizedSubscriptionList>('/wx/categories/mps', {
    params: {
      offset: (params?.page || 0) * pageSize,
      limit: pageSize,
      kw: params?.kw || '',
      ...(params?.status !== undefined ? { status: params.status } : {}),
      ...(params?.categoryId ? { category_id: params.categoryId } : {})
    }
  })
}
