import MpCategoryFilter from '@/components/MpCategoryFilter.vue'
import { getCategorizedSubscriptions } from '@/api/categorySubscriptions'
import type { CategorizedSubscription } from '@/api/categorySubscriptions'
import { useCategory } from '@/composables/useCategory'

export const SubscriptionCategoryFilter = MpCategoryFilter

/**
 * 分类扩展给订阅列表提供统一接入面。
 * 订阅列表页面不直接依赖分类 API 或分类状态，便于后续合并上游页面。
 */
export function useCategorySubscriptionExtension() {
  const category = useCategory()

  const fetchSubscriptionMps = (params?: {
    page?: number
    pageSize?: number
    kw?: string
    status?: number
  }) => getCategorizedSubscriptions({
    ...params,
    categoryId: category.activeCategoryId.value || undefined
  })

  const decorateSubscription = (item: CategorizedSubscription) => ({
    category_id: item.category_id || '',
    category_name: item.category_name || ''
  })

  const shouldShowSystemEntries = (filterType: string, searchKeyword: string) => (
    !category.activeCategoryId.value && filterType === 'all' && !searchKeyword
  )

  return {
    ...category,
    fetchSubscriptionMps,
    decorateSubscription,
    shouldShowSystemEntries
  }
}
