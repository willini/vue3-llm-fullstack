<template>
  <aside
    class="flex flex-col border-r border-gray-200 bg-gray-50 transition-all duration-300"
    :class="collapsed ? 'w-12' : 'w-60'"
  >
    <!-- 顶部：新建对话 -->
    <div class="flex items-center border-b border-gray-200 px-3 py-3">
      <button
        class="flex items-center justify-center rounded-lg text-gray-500 hover:bg-gray-200 hover:text-gray-700"
        :class="collapsed ? 'h-8 w-8' : 'h-8 flex-1 gap-2 px-3'"
        @click="$emit('create')"
        :title="'新建对话'"
      >
        <svg class="h-4 w-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
        </svg>
        <span v-if="!collapsed" class="text-sm font-medium">新建对话</span>
      </button>
    </div>

    <!-- 会话列表 -->
    <div class="flex-1 overflow-y-auto p-2 space-y-1">
      <button
        v-for="s in sessions"
        :key="s.id"
        class="group flex w-full items-center rounded-lg px-3 py-2.5 text-left text-sm transition-colors"
        :class="
          s.id === currentId
            ? 'bg-primary-50 text-primary-700'
            : 'text-gray-700 hover:bg-gray-100'
        "
        @click="$emit('select', s.id)"
      >
        <!-- 折叠态只显示图标 -->
        <template v-if="collapsed">
          <span
            class="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded text-xs font-bold"
            :class="s.id === currentId ? 'bg-primary-200 text-primary-700' : 'bg-gray-200 text-gray-500'"
          >
            {{ s.title.charAt(0) }}
          </span>
        </template>

        <!-- 展开态显示完整内容 -->
        <template v-else>
          <div class="flex-1 overflow-hidden">
            <div class="flex items-center gap-2">
              <span class="truncate font-medium">{{ s.title }}</span>
            </div>
            <div class="mt-0.5 truncate text-xs text-gray-400">
              {{ lastMessage(s) || '暂无消息' }}
            </div>
          </div>
          <button
            class="ml-2 hidden shrink-0 rounded p-1 text-gray-400 hover:bg-gray-200 hover:text-red-500 group-hover:block"
            title="删除会话"
            @click.stop="$emit('delete', s.id)"
          >
            <svg class="h-3.5 w-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
            </svg>
          </button>
        </template>
      </button>

      <!-- 空状态 -->
      <div
        v-if="sessions.length === 0"
        class="px-3 py-6 text-center text-xs text-gray-400"
      >
        暂无会话
      </div>
    </div>

    <!-- 底部折叠按钮 -->
    <div class="border-t border-gray-200 p-2">
      <button
        class="flex w-full items-center justify-center rounded-lg px-2 py-2 text-gray-500 hover:bg-gray-200"
        @click="$emit('toggle')"
        :title="collapsed ? '展开侧边栏' : '折叠侧边栏'"
      >
        <svg
          class="h-4 w-4 transition-transform"
          :class="collapsed ? 'rotate-180' : ''"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 19l-7-7 7-7m8 14l-7-7 7-7" />
        </svg>
      </button>
    </div>
  </aside>
</template>

<script setup lang="ts">
import type { Session } from '@/stores/chat';

defineProps<{
  sessions: Session[];
  currentId: string | null;
  collapsed: boolean;
}>();

defineEmits<{
  select: [id: string];
  create: [];
  delete: [id: string];
  toggle: [];
}>();

/** 获取最后一条消息预览 */
function lastMessage(session: Session): string {
  const msgs = session.messages;
  if (msgs.length === 0) return '';
  const last = msgs[msgs.length - 1];
  const text = last.content.replace(/[#*`~>\[\]]/g, '').trim();
  return text.length > 50 ? text.slice(0, 50) + '…' : text;
}
</script>
