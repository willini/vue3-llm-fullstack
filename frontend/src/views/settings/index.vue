<template>
  <div class="mx-auto max-w-2xl">
    <h1 class="mb-6 text-2xl font-bold text-gray-900">系统设置</h1>

    <div class="space-y-6">
      <!-- LLM 模型配置 -->
      <section class="rounded-xl border border-gray-200 bg-white p-5">
        <h2 class="mb-4 text-base font-semibold text-gray-900">LLM 模型配置</h2>
        <div class="space-y-4">
          <div>
            <label class="block text-sm font-medium text-gray-700">AI 供应商</label>
            <select class="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-primary-500 focus:ring-2 focus:ring-primary-100">
              <option>通义千问</option>
              <option>DeepSeek</option>
              <option>GLM</option>
              <option>Ollama（本地）</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700">API Key</label>
            <input type="password" class="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-primary-500 focus:ring-2 focus:ring-primary-100" placeholder="sk-..." />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700">Ollama 地址</label>
            <input type="text" class="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-primary-500 focus:ring-2 focus:ring-primary-100" placeholder="http://localhost:11434" value="http://localhost:11434" />
          </div>

          <!-- 生成温度 -->
          <div>
            <label class="block text-sm font-medium text-gray-700">
              生成温度: <span class="font-mono text-primary-600">{{ chatStore.temperature }}</span>
            </label>
            <input
              type="range"
              min="0"
              max="2"
              step="0.1"
              :value="chatStore.temperature"
              class="mt-1 w-full accent-primary-600"
              @input="chatStore.temperature = Number(($event.target as HTMLInputElement).value)"
            />
            <div class="mt-0.5 flex justify-between text-xs text-gray-400">
              <span>精确 (0)</span>
              <span>平衡 (1)</span>
              <span>创意 (2)</span>
            </div>
          </div>
        </div>
      </section>

      <!-- RAG 检索配置 -->
      <section class="rounded-xl border border-gray-200 bg-white p-5">
        <h2 class="mb-4 text-base font-semibold text-gray-900">RAG 检索配置</h2>
        <div class="space-y-4">
          <div>
            <label class="block text-sm font-medium text-gray-700">Top-K 检索数量</label>
            <input
              type="number"
              min="1"
              max="20"
              :value="chatStore.topK"
              class="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-primary-500 focus:ring-2 focus:ring-primary-100"
              @input="chatStore.topK = Math.max(1, Math.min(20, Number(($event.target as HTMLInputElement).value) || 3))"
            />
            <p class="mt-1 text-xs text-gray-400">检索相关文档的数量，越大上下文越丰富</p>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useChatStore } from '@/stores/chat';

const chatStore = useChatStore();
</script>
