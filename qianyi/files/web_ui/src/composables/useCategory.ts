import { ref } from 'vue'
import { listCategories } from '@/api/category'
import type { Category } from '@/types/category'

/**
 * 公众号分类筛选（本地扩展，与上游解耦）
 *
 * 供公众号选择抽屉使用：加载分类 chips、记录当前选中分类。
 * 页面侧只需 watch activeCategoryId 后自行刷新公众号列表。
 */
export function useCategory() {
  const categories = ref<Category[]>([])
  const loading = ref(false)
  /** 当前选中分类 id，'' 表示全部 */
  const activeCategoryId = ref('')

  const fetchCategories = async () => {
    loading.value = true
    try {
      const res = await listCategories()
      categories.value = res.list || []
    } catch (error) {
      console.error('获取分类列表错误:', error)
      categories.value = []
    } finally {
      loading.value = false
    }
  }

  /** 切换分类选中（点击已选中的分类则取消） */
  const toggleCategory = (id: string) => {
    activeCategoryId.value = activeCategoryId.value === id ? '' : id
  }

  /** 重置选中 */
  const resetCategory = () => {
    activeCategoryId.value = ''
  }

  return {
    categories,
    loading,
    activeCategoryId,
    fetchCategories,
    toggleCategory,
    resetCategory,
  }
}
