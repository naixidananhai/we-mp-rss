<script setup lang="ts">
import { computed } from 'vue'
import type { Category } from '@/types/category'
import { UNCATEGORIZED_CATEGORY_ID } from '@/api/categorySubscriptions'

const ALL_CATEGORY_ID = '__all__'

const props = defineProps<{
  categories: Category[]
  modelValue: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const treeData = computed(() => [{
  key: 'mp-category-root',
  title: '分类',
  selectable: false,
  children: [
    { key: ALL_CATEGORY_ID, title: '全部分类' },
    { key: UNCATEGORIZED_CATEGORY_ID, title: '未分类' },
    ...props.categories.map(category => ({
      key: category.id,
      title: `${category.name} (${category.mp_count})`
    }))
  ]
}])

const selectedKeys = computed(() => [props.modelValue || ALL_CATEGORY_ID])

const handleSelect = (keys: Array<string | number>) => {
  const key = String(keys[0] || ALL_CATEGORY_ID)
  emit('update:modelValue', key === ALL_CATEGORY_ID ? '' : key)
}
</script>

<template>
  <div v-if="categories.length > 0" class="mp-category-filter">
    <a-tree
      :data="treeData"
      :selected-keys="selectedKeys"
      :default-expanded-keys="['mp-category-root']"
      default-expand-all
      block-node
      show-line
      action-on-node-click="expand"
      @select="handleSelect"
    />
  </div>
</template>

<style scoped>
.mp-category-filter {
  max-height: 220px;
  margin: 8px 0;
  overflow: auto;
  padding: 0 8px;
}
</style>
