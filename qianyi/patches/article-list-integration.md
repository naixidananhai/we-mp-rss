# 订阅页面接入补丁说明

桌面和移动订阅页是上游变化最频繁的文件，不提供整文件 patch。按照下面的顺序在最新文件中接入：

1. 从页面的公众号列表区域找到搜索框和启用/停用筛选，在后面加入：

   ```vue
   <SubscriptionCategoryFilter v-model="activeCategoryId" :categories="categories" />
   ```

2. 从公众号名称模板找到名称节点，在名称下加入：

   ```vue
   <SubscriptionCategoryBadge :item="item" :featured-id="FEATURED_MP_ID" />
   ```

3. 引入：

   ```ts
   import {
     SubscriptionCategoryBadge,
     SubscriptionCategoryFilter,
     useSubscriptionListExtension
   } from '@/extensions/subscriptionList'
   ```

4. 在 setup 中取得 `categories`、`activeCategoryId`、`fetchCategories`、`fetchSubscriptionMps`、`decorateSubscription` 和 `shouldShowSystemEntries`。

5. 页面挂载时调用 `fetchCategories()`，监听 `activeCategoryId` 并重置分页后重新请求列表。

6. 将公众号列表请求从 `getSubscriptions` 替换为 `fetchSubscriptionMps`，映射列表项时展开 `...decorateSubscription(item)`。

7. 系统入口使用 `shouldShowSystemEntries(mpFilterType.value, mpSearchText.value)` 判断。

8. 移动端如果没有 `FEATURED_MP_ID`，补充：

   ```ts
   const FEATURED_MP_ID = 'MP_WXS_FEATURED_ARTICLES'
   ```

9. 移动端删除旧的分类 chips 和页面对 `getCategoryMps`、`useCategory` 的直接依赖。
