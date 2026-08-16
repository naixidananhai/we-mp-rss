<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { Message } from '@arco-design/web-vue'
import { IconPlus } from '@arco-design/web-vue/es/icon'
import { listCategories, createCategory, updateCategory, deleteCategory, getCategoryMps, bindCategoryMps, unbindCategoryMp } from '@/api/category'
import type { Category, CategoryCreate, CategoryMp } from '@/types/category'
import { formatDateTime } from '@/utils/date'
import MpMultiSelect from '@/components/MpMultiSelect.vue'
import type { MpItem } from '@/types/subscription'

const loading = ref(false)
const categories = ref<Category[]>([])
const isMobile = ref(window.innerWidth < 768)

// 新建/编辑分类
const formVisible = ref(false)
const isEdit = ref(false)
const formLoading = ref(false)
const editingId = ref('')
const formModel = ref<CategoryCreate>({ name: '', sort_order: 0 })

// 管理分类公众号
const manageVisible = ref(false)
const manageCategory = ref<Category | null>(null)
const manageMps = ref<CategoryMp[]>([])
const selectedForBind = ref<MpItem[]>([])
const mpSelectorRef = ref<InstanceType<typeof MpMultiSelect> | null>(null)
const bindLoading = ref(false)

const rules = {
  name: [{ required: true, message: '请输入分类名称' }]
}

const fetchCategories = async () => {
  loading.value = true
  try {
    const res = await listCategories()
    categories.value = res.list || []
  } catch (error) {
    console.error('获取分类列表错误:', error)
    Message.error('获取分类列表失败')
  } finally {
    loading.value = false
  }
}

const openCreate = () => {
  isEdit.value = false
  editingId.value = ''
  formModel.value = { name: '', sort_order: 0 }
  formVisible.value = true
}

const openEdit = (cat: Category) => {
  isEdit.value = true
  editingId.value = cat.id
  formModel.value = { name: cat.name, sort_order: cat.sort_order || 0 }
  formVisible.value = true
}

const handleSubmit = async () => {
  if (!formModel.value.name?.trim()) {
    Message.warning('请输入分类名称')
    return false
  }
  formLoading.value = true
  try {
    if (isEdit.value) {
      await updateCategory(editingId.value, formModel.value)
      Message.success('更新成功')
    } else {
      await createCategory(formModel.value)
      Message.success('创建成功')
    }
    formVisible.value = false
    fetchCategories()
    return true
  } catch (error) {
    Message.error(isEdit.value ? '更新失败' : '创建失败')
    return false
  } finally {
    formLoading.value = false
  }
}

const handleDelete = async (id: string) => {
  try {
    await deleteCategory(id)
    Message.success('删除成功')
    fetchCategories()
  } catch (error) {
    Message.error('删除失败')
  }
}

const openManage = async (cat: Category) => {
  manageCategory.value = cat
  manageMps.value = []
  selectedForBind.value = []
  manageVisible.value = true
  try {
    const res = await getCategoryMps(cat.id)
    manageMps.value = res
    const items: MpItem[] = res.map(mp => ({
      id: mp.mp_id,
      mp_name: mp.mp_name,
      mp_cover: mp.mp_cover || ''
    }))
    selectedForBind.value = items
    // 等 MpMultiSelect 挂载后初始化已选列表
    setTimeout(() => {
      mpSelectorRef.value?.parseSelected(items)
    }, 0)
  } catch (error) {
    console.error('获取分类公众号错误:', error)
    Message.error('获取分类公众号失败')
  }
}

const handleUnbind = async (mp: CategoryMp) => {
  if (!manageCategory.value) return
  try {
    await unbindCategoryMp(manageCategory.value.id, mp.mp_id)
    Message.success('解绑成功')
    manageMps.value = manageMps.value.filter(m => m.mp_id !== mp.mp_id)
    selectedForBind.value = selectedForBind.value.filter(m => m.id !== mp.mp_id)
    fetchCategories()
  } catch (error) {
    Message.error('解绑失败')
  }
}

const submitBind = async () => {
  if (!manageCategory.value) return
  bindLoading.value = true
  try {
    const ids = selectedForBind.value.map(m => m.id)
    if (ids.length === 0) {
      Message.warning('请至少选择一个公众号')
      return
    }
    await bindCategoryMps(manageCategory.value.id, ids)
    Message.success('绑定成功')
    manageVisible.value = false
    fetchCategories()
  } catch (error) {
    Message.error('绑定失败')
  } finally {
    bindLoading.value = false
  }
}

onMounted(fetchCategories)
</script>

<template>
  <div class="category-list">
    <a-page-header title="公众号分类" subtitle="给公众号添加业务分类（如北京/上海），仅影响公众号列表筛选">
      <template #extra>
        <a-button type="primary" @click="openCreate">
          <template #icon><icon-plus /></template>
          添加分类
        </a-button>
      </template>
    </a-page-header>

    <a-card>
      <a-table
        v-if="!isMobile"
        :loading="loading"
        :data="categories"
        :pagination="false"
      >
        <template #columns>
          <a-table-column title="分类名称" data-index="name">
            <template #cell="{ record }">
              <a-tag color="arcoblue">{{ record.name }}</a-tag>
            </template>
          </a-table-column>
          <a-table-column title="公众号数" data-index="mp_count">
            <template #cell="{ record }">
              <a-typography-text :type="record.mp_count > 0 ? '' : 'secondary'">
                {{ record.mp_count }}
              </a-typography-text>
            </template>
          </a-table-column>
          <a-table-column title="排序" data-index="sort_order" />
          <a-table-column title="创建时间" data-index="created_at">
            <template #cell="{ record }">
              {{ formatDateTime(record.created_at) }}
            </template>
          </a-table-column>
          <a-table-column title="操作">
            <template #cell="{ record }">
              <a-space>
                <a-button type="text" @click="openManage(record)">管理公众号</a-button>
                <a-button type="text" @click="openEdit(record)">编辑</a-button>
                <a-popconfirm content="确认删除该分类？分类下的公众号不会被删除，仅解除归属。" @ok="handleDelete(record.id)">
                  <a-button type="text" status="danger">删除</a-button>
                </a-popconfirm>
              </a-space>
            </template>
          </a-table-column>
        </template>
        <template #empty>
          <a-empty description="还没有分类，点击右上角「添加分类」创建" />
        </template>
      </a-table>

      <a-list v-else :loading="loading" :data="categories">
        <template #empty>
          <a-empty description="还没有分类，点击右上角「添加分类」创建" />
        </template>
        <template #item="{ item }">
          <a-list-item>
            <a-list-item-meta>
              <template #title>
                <a-tag color="arcoblue">{{ item.name }}</a-tag>
                <span style="margin-left: 8px; color: var(--color-text-3);">
                  {{ item.mp_count }} 个公众号
                </span>
              </template>
              <template #description>
                创建时间: {{ formatDateTime(item.created_at) }}
              </template>
            </a-list-item-meta>
            <a-space>
              <a-button type="text" size="small" @click="openManage(item)">管理</a-button>
              <a-popconfirm content="确认删除该分类？" @ok="handleDelete(item.id)">
                <a-button type="text" status="danger" size="small">删除</a-button>
              </a-popconfirm>
            </a-space>
          </a-list-item>
        </template>
      </a-list>
    </a-card>

    <!-- 新建/编辑分类 -->
    <a-modal
      v-model:visible="formVisible"
      :title="isEdit ? '编辑分类' : '添加分类'"
      :on-before-ok="handleSubmit"
    >
      <a-form :model="formModel" :rules="rules" layout="vertical">
        <a-form-item label="分类名称" field="name">
          <a-input v-model="formModel.name" placeholder="如：北京、上海" />
        </a-form-item>
        <a-form-item label="排序" field="sort_order">
          <a-input-number v-model="formModel.sort_order" :min="0" style="width: 100%" placeholder="数字越小越靠前" />
        </a-form-item>
      </a-form>
    </a-modal>

    <!-- 管理分类公众号 -->
    <a-modal
      v-model:visible="manageVisible"
      :title="`管理「${manageCategory?.name || ''}」分类的公众号`"
      width="800px"
    >
      <template v-if="manageMps.length > 0">
        <a-divider orientation="left">当前分类下的公众号（{{ manageMps.length }}）</a-divider>
        <a-space wrap>
          <a-tag
            v-for="mp in manageMps"
            :key="mp.mp_id"
            closable
            @close="handleUnbind(mp)"
          >
            <a-avatar :size="20" :image-url="mp.mp_cover">
              <img v-if="mp.mp_cover" :src="mp.mp_cover" :alt="mp.mp_name" />
            </a-avatar>
            {{ mp.mp_name }}
          </a-tag>
        </a-space>
        <a-divider />
      </template>
      <a-divider orientation="left">选择公众号（单选语义：已属于其他分类的将自动移出）</a-divider>
      <MpMultiSelect ref="mpSelectorRef" v-model="selectedForBind" />
      <template #footer>
        <a-space>
          <a-button @click="manageVisible = false">取消</a-button>
          <a-button type="primary" :loading="bindLoading" @click="submitBind">保存</a-button>
        </a-space>
      </template>
    </a-modal>
  </div>
</template>

<style scoped>
.category-list {
  padding: 16px;
}
</style>
