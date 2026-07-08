<template>
  <div class="mx-auto max-w-4xl">
    <div class="mb-6 flex items-center justify-between">
      <h1 class="text-2xl font-bold text-gray-900">知识库管理</h1>
      <button class="rounded-xl bg-primary-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-primary-700">
        上传文档
      </button>
    </div>

    <!-- 知识库列表（占位） -->
    <div class="space-y-3">
      <div
        v-for="i in 3"
        :key="i"
        class="rounded-xl border border-gray-200 bg-white p-4 transition-shadow hover:shadow-sm"
      >
        <div class="flex items-center justify-between">
          <div>
            <h3 class="font-medium text-gray-900">示例文档 {{ i }}</h3>
            <p class="mt-1 text-xs text-gray-500">PDF · 2.3 MB · 上传于 2024-01-01</p>
          </div>
          <span class="rounded-full bg-green-50 px-2.5 py-0.5 text-xs font-medium text-green-700">
            已索引
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
// TODO: 对接知识库 CRUD 接口
</script>
