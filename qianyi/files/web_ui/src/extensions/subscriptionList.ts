/**
 * 订阅列表扩展注册面。
 * 上游订阅页面只从这里获取本地扩展，具体分类实现位于 extensions/categories。
 */
export {
  SubscriptionCategoryFilter,
  useCategorySubscriptionExtension as useSubscriptionListExtension
} from './categories/subscription'

export { default as SubscriptionCategoryBadge } from './categories/SubscriptionCategoryBadge.vue'
