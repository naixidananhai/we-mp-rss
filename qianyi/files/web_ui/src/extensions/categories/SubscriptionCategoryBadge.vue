<script setup lang="ts">
interface SubscriptionItem {
  id?: string
  category_name?: string | null
}

defineProps<{
  item: SubscriptionItem
  featuredId: string
}>()
</script>

<template>
  <a-tag v-if="item.category_name" size="small" color="arcoblue">
    {{ item.category_name }}
  </a-tag>
  <a-tag v-else-if="item.id && item.id !== featuredId" size="small" color="gray">
    未分类
  </a-tag>
</template>
