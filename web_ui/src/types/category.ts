export interface Category {
  id: string
  name: string
  sort_order: number
  mp_count: number
  created_at: string
  updated_at: string
}

export interface CategoryCreate {
  name: string
  sort_order?: number
}

/** 分类下的公众号（字段对齐 /wx/mps 接口） */
export interface CategoryMp {
  id: string
  mp_id: string
  mp_name: string
  mp_cover: string
  mp_intro: string
  status: number
  category_id: string
}
