# WeRSS 分类功能迁移包

本目录用于把本地的公众号分类功能迁移到新的 `rachelos/we-mp-rss` 上游代码。

当前迁移包基于本地分支 `codex/2026-08-16` 整理。设计目标是：分类领域代码可以直接复制，原有上游文件只做少量接入，不要用本目录中的旧版页面覆盖上游最新页面。

## 目录约定

`qianyi/files/` 的目录结构与项目根目录一致。把它的内容复制到目标项目根目录即可：

```bash
cp -a qianyi/files/. /path/to/we-mp-rss/
```

Windows 或不支持 `cp` 的环境，使用文件管理器把 `qianyi/files/` 下的内容合并到项目根目录。

迁移包的机器可读清单在 [manifest.json](./manifest.json)，独立文件的 SHA256 校验在 [checksums.sha256](./checksums.sha256)。自动合并前先校验清单，避免混用不同版本的迁移文件。
当前 `manifest.json` 的 `source.commit` 为 `null`，因为 GitHub 压缩包不携带 Git 元数据；下次从带 Git 信息的上游工作树整理迁移包时，应补录具体 commit SHA。

## 可以直接复制的文件

以下文件在上游没有对应的分类实现，可以直接复制。若目标项目已有同名文件，应先确认是否已经迁移过本功能，不要盲目覆盖其他本地修改。

### 后端分类领域

- `files/apis/categories.py`
  - 分类 CRUD
  - 分类公众号绑定、解绑
  - `GET /api/v1/wx/categories/mps` 带分类信息的公众号列表
- `files/core/models/mp_category.py`
  - `mp_category` 分类表
  - `mp_category_member` 公众号归属关系表
- `files/schemas/categories.py`
- `files/verify_categories.py`

### 前端分类领域

- `files/web_ui/src/api/category.ts`
- `files/web_ui/src/api/categorySubscriptions.ts`
- `files/web_ui/src/types/category.ts`
- `files/web_ui/src/composables/useCategory.ts`
- `files/web_ui/src/components/MpCategoryFilter.vue`
- `files/web_ui/src/views/category/CategoryList.vue`

### 订阅列表扩展层

- `files/web_ui/src/extensions/subscriptionList.ts`
- `files/web_ui/src/extensions/categories/subscription.ts`
- `files/web_ui/src/extensions/categories/SubscriptionCategoryBadge.vue`

订阅页面只依赖 `extensions/subscriptionList.ts`。分类 API、分类状态、树状筛选和分类标签都在扩展目录中，后续上游更新时不应把这些逻辑重新写进订阅页面。

## 必须接入上游的文件

这些文件属于上游已有文件，不能直接用迁移包覆盖。请在上游最新版本中按搜索锚点重新应用改动。

### 1. 注册后端模型

文件：`core/models/__init__.py`

在模型导入区域增加：

```python
# 导入公众号分类模型（本地扩展，与上游解耦）
from .mp_category import MpCategory, MpCategoryMember
```

### 2. 注册后端路由

文件：`web.py`

在 API 导入区域增加：

```python
from apis.categories import router as categories_router
```

在 `api_router = APIRouter(...)` 的路由注册区域增加：

```python
api_router.include_router(categories_router)
```

不要修改上游已有的 `/wx/mps` 接口。分类列表使用独立的 `/wx/categories/mps` 接口。

### 3. 注册分类管理页面路由

文件：`web_ui/src/router/index.ts`

在登录后的管理页面路由 children 中增加：

```ts
{
  path: 'categories',
  name: 'CategoryList',
  component: () => import('@/views/category/CategoryList.vue'),
  meta: {
    requiresAuth: true,
    permissions: ['tag:view']
  }
}
```

如果上游的权限模型不同，只调整 `permissions`，不要改分类页面本身。

### 4. 增加导航菜单

文件：`web_ui/src/components/Layout/Navbar.vue`

在管理菜单中增加一个跳转 `/categories` 的菜单项：

```vue
<a-menu-item key="/categories">
  <template #icon>
    <icon-layers />
  </template>
  分类管理
</a-menu-item>
```

### 5. 接入桌面订阅列表

文件：`web_ui/src/views/article/ArticleListDesktop.vue`

不要替换整个文件。按下面的锚点合并：

1. 在公众号筛选区域放入：

```vue
<SubscriptionCategoryFilter v-model="activeCategoryId" :categories="categories" />
```

2. 在公众号名称下方放入：

```vue
<SubscriptionCategoryBadge :item="item" :featured-id="FEATURED_MP_ID" />
```

3. 移除页面对 `getSubscriptions` 的列表获取依赖，增加统一扩展入口：

```ts
import {
  SubscriptionCategoryBadge,
  SubscriptionCategoryFilter,
  useSubscriptionListExtension
} from '@/extensions/subscriptionList'
```

在 setup 中取得：

```ts
const {
  categories,
  activeCategoryId,
  fetchCategories,
  fetchSubscriptionMps,
  decorateSubscription,
  shouldShowSystemEntries
} = useSubscriptionListExtension()
```

4. 在页面挂载时调用 `fetchCategories()`。

5. 监听分类变化并刷新第一页：

```ts
watch(activeCategoryId, () => {
  mpPagination.value.current = 1
  fetchMpList()
})
```

6. `fetchMpList` 中使用扩展适配器：

```ts
const res = await fetchSubscriptionMps({
  page: mpPagination.value.current - 1,
  pageSize: mpPagination.value.pageSize,
  kw: mpSearchText.value,
  status: statusParam
})
```

将每一项映射为页面数据时合并分类字段：

```ts
...decorateSubscription(item)
```

插入“全部”和“精选文章”等系统入口时使用：

```ts
if (shouldShowSystemEntries(mpFilterType.value, mpSearchText.value)) {
  // 原有系统入口逻辑
}
```

### 6. 接入移动订阅列表

文件：`web_ui/src/views/article/ArticleListMobile.vue`

接入方式与桌面端相同：

- 分类树使用 `SubscriptionCategoryFilter`
- 分类标签使用 `SubscriptionCategoryBadge`
- setup 使用 `useSubscriptionListExtension`
- 列表请求使用 `fetchSubscriptionMps`
- 列表项合并 `decorateSubscription(item)`
- 如果上游移动页面没有该常量，增加 `const FEATURED_MP_ID = 'MP_WXS_FEATURED_ARTICLES'`
- 系统入口使用 `shouldShowSystemEntries(...)`
- 分类变化时重置分页并刷新列表

移动端原有的分类 chips 代码应删除，避免同时维护两种筛选 UI。不要保留页面对 `getCategoryMps` 和 `useCategory` 的直接依赖。

后端模型、路由、导航和前端路由的补丁参考位于 `qianyi/patches/`。桌面和移动订阅页不提供整文件补丁，只按 `qianyi/patches/article-list-integration.md` 的锚点合并。

## 不属于分类迁移包的本地修改

以下文件是本地开发或浏览器环境修改，不要当作分类功能复制到上游：

- `driver/playwright_driver.py`
  - 本地 Chrome 路径探测和浏览器启动配置
- `web_ui/.env.development`
  - 本地开发 API 配置：

```dotenv
VITE_API_BASE_URL=/
VITE_PROXY_TARGET=http://127.0.0.1:8001/
```

如果新项目需要本地前后端分离开发，确认 `web_ui/vite.config.ts` 的 `/api` 代理目标使用 `VITE_PROXY_TARGET`。这部分和公众号分类业务无关，应单独合并。

## 接入后的依赖关系

```text
core/models/__init__.py  ──>  core/models/mp_category.py
web.py                   ──>  apis/categories.py
                               ├─> schemas/categories.py
                               └─> MpCategory / MpCategoryMember

ArticleListDesktop.vue ─┐
                         ├─> extensions/subscriptionList.ts
ArticleListMobile.vue  ─┘          └─> extensions/categories/subscription.ts
                                      ├─> api/categorySubscriptions.ts
                                      ├─> composables/useCategory.ts
                                      ├─> components/MpCategoryFilter.vue
                                      └─> SubscriptionCategoryBadge.vue
```

## 合并原则

1. 先复制 `qianyi/files/` 下的独立文件。
2. 再注册后端模型和路由。
3. 再注册前端路由和导航菜单。
4. 最后按搜索锚点接入两个订阅列表页面。
5. 不要用旧版 `ArticleListDesktop.vue` 或 `ArticleListMobile.vue` 覆盖上游最新文件。
6. 上游页面结构发生变化时，只重新放入扩展组件、扩展 hook 和列表适配器，不要把分类查询逻辑写回页面。
7. `MpCategoryMember.mp_id` 是主键，一个公众号只能属于一个分类；重新绑定时后端会移除旧分类关系。

## 验证清单

合并前先确认目标项目没有未提交改动，或已经明确保存了这些改动：

```bash
git status --short
sha256sum -c qianyi/checksums.sha256
```

在目标项目根目录执行：

```bash
.venv/bin/python -m py_compile apis/categories.py
cd web_ui
npm run build
```

服务启动后，再使用专用测试账号执行分类接口验证。脚本不会创建公众号或触发公众号抓取任务：

```bash
WERSS_USERNAME='测试账号' \
WERSS_PASSWORD='测试密码' \
.venv/bin/python qianyi/files/verify_categories.py
```

如果已经把 `qianyi/files/` 内容复制到项目根目录，则改为执行 `./verify_categories.py`。测试脚本使用唯一分类名，并在 `finally` 中清理测试分类。
脚本通过 `WERSS_API_BASE`、`WERSS_USERNAME`、`WERSS_PASSWORD` 和可选的 `WERSS_HTTP_TIMEOUT` 配置目标服务，不再内置测试密码；运行环境需要已有 `requests` 依赖。

启动后确认：

1. 能打开 `/categories` 分类管理页面。
2. 能创建分类并绑定公众号。
3. 订阅管理页面显示折叠分类树。
4. 点击某个分类后，请求 `/api/v1/wx/categories/mps?category_id=...`。
5. 桌面端和移动端都能显示分类公众号及分类标签。
6. 选择“未分类”时请求 `category_id=__uncategorized__`。

## 当前迁移包边界

本目录只包含公众号分类功能和其最小前端接入说明，不包含运行时生成的 `static/weread_qrcode.png`、构建产物或其他本地调试文件。排除项详见 `qianyi/excluded/README.md`。

目录结构：

```text
qianyi/
  qianyi.md                 人类和大模型执行说明
  manifest.json             版本、文件清单和验证入口
  checksums.sha256          独立文件完整性校验
  files/                    可直接复制到项目根目录的代码
  patches/                  后端/入口补丁及订阅页接入锚点
  excluded/                 明确不能混入迁移的本地文件
```

## 交给大模型时可直接使用的任务说明

```text
请把 qianyi/files/ 下的代码迁移到当前上游项目根目录，并严格按照 qianyi/qianyi.md 执行。

要求：
1. 先阅读 qianyi/qianyi.md 和当前项目结构。
2. 读取 qianyi/manifest.json，并校验 qianyi/checksums.sha256。
3. 直接复制 qianyi/files/ 下的独立文件。
4. 优先尝试 qianyi/patches/ 下的后端和入口补丁；失败时按文档锚点手动合并。
5. 对上游已有文件只按文档中的搜索锚点做最小修改。
6. 不要用 qianyi/files/ 中的文件覆盖 ArticleListDesktop.vue、ArticleListMobile.vue、web.py、Navbar.vue、router/index.ts 或 core/models/__init__.py。
7. 不要撤销当前项目已有改动，不要合并 qianyi/excluded/ 中列出的 driver、环境配置或运行时文件。
8. 完成后执行文档中的 Python、前端构建和接口验证，并报告实际结果。
```
