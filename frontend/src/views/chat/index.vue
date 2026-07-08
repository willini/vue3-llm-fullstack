<template>
  <div class="flex h-full overflow-hidden">
    <!-- ========== 会话侧边栏 ========== -->
    <SessionSidebar
      :sessions="chatStore.sortedSessions"
      :current-id="chatStore.currentSessionId"
      :collapsed="sessionCollapsed"
      @select="chatStore.switchSession"
      @create="chatStore.createSession"
      @delete="chatStore.deleteSession"
      @toggle="sessionCollapsed = !sessionCollapsed"
    />

    <!-- ========== 主聊天区域 ========== -->
    <div class="flex flex-1 flex-col overflow-hidden">
      <!-- 消息列表 -->
      <div
        ref="messageListRef"
        class="flex-1 overflow-y-auto px-4 py-6"
        @scroll="onScroll"
      >
        <div class="mx-auto max-w-3xl space-y-6">
          <!-- 空状态 -->
          <div
            v-if="chatStore.currentMessages.length === 0"
            class="mt-20 flex flex-col items-center gap-3 text-center text-gray-400 select-none"
          >
            <svg class="h-12 w-12 opacity-30" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
            </svg>
            <p class="text-lg font-medium">开始一段新对话</p>
            <p class="text-sm">输入问题，AI 将为您解答</p>
          </div>

          <!-- 消息气泡 -->
          <div
            v-for="msg in chatStore.currentMessages"
            :key="msg.id"
            class="flex"
            :class="msg.role === 'user' ? 'justify-end' : 'justify-start'"
          >
            <!-- 用户消息 -->
            <div
              v-if="msg.role === 'user'"
              class="max-w-[75%] rounded-2xl bg-primary-600 px-4 py-3 text-sm leading-relaxed text-white"
            >
              <div class="whitespace-pre-wrap">{{ msg.content }}</div>
            </div>

            <!-- 助手消息 -->
            <div
              v-else
              class="max-w-[85%] rounded-2xl bg-white px-5 py-4 shadow-sm ring-1 ring-gray-100"
            >
              <div class="mb-1.5 flex items-center gap-2">
                <span class="inline-flex h-5 w-5 items-center justify-center rounded-full bg-primary-100 text-xs font-bold text-primary-600">AI</span>
                <span class="text-xs font-medium text-gray-500">{{ msg.role === 'system' ? '系统' : '助手' }}</span>
              </div>
              <!-- 空内容：闪烁光标模拟打字 -->
              <div v-if="!msg.content && chatStore.generating" class="h-5 w-2 animate-pulse rounded bg-primary-400"></div>
              <!-- 有内容：分片渲染 -->
              <ChunkedContent v-else-if="msg.content" :content="msg.content" />
            </div>
          </div>

          <!-- 底部锚点用于自动滚动 -->
          <div ref="scrollAnchorRef" class="h-px"></div>
        </div>
      </div>

      <!-- ========== 输入区域 ========== -->
      <div class="border-t border-gray-200 bg-white px-4 py-4">
        <div class="mx-auto max-w-3xl">
          <div class="flex items-end gap-3">
            <textarea
              ref="textareaRef"
              v-model="inputText"
              rows="1"
              placeholder="输入问题，Enter 发送 · Shift+Enter 换行"
              class="max-h-32 min-h-[44px] flex-1 resize-none rounded-xl border border-gray-300 px-4 py-2.5 text-sm outline-none transition-colors focus:border-primary-500 focus:ring-2 focus:ring-primary-100"
              @keydown.enter.exact="handleSend($event)"
              @keydown.shift.enter="handleShiftEnter"
              @input="autoResizeTextarea"
            />
            <!-- 清空按钮 -->
            <button
              v-if="inputText"
              class="flex h-10 w-10 items-center justify-center rounded-lg text-gray-400 hover:bg-gray-100 hover:text-gray-600"
              title="清空输入"
              @click="inputText = ''"
            >
              <svg class="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
              </svg>
            </button>
            <!-- 停止生成按钮 -->
            <button
              v-if="chatStore.generating"
              class="flex h-10 items-center gap-1.5 rounded-xl bg-red-600 px-4 text-sm font-medium text-white transition-colors hover:bg-red-700"
              @click="chatStore.stopGeneration()"
            >
              <svg class="h-4 w-4" fill="currentColor" viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="1" /></svg>
              停止
            </button>
            <!-- 发送按钮 -->
            <button
              v-else
              class="flex h-10 items-center gap-1.5 rounded-xl bg-primary-600 px-4 text-sm font-medium text-white transition-colors hover:bg-primary-700 disabled:opacity-50"
              :disabled="!inputText.trim()"
              @click="handleSend"
            >
              <svg class="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 19V5m0 0l-7 7m7-7l7 7" />
              </svg>
              发送
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, nextTick } from 'vue';
import { useChatStore } from '@/stores/chat';
import ChunkedContent from '@/components/chat/ChunkedContent.vue';
import SessionSidebar from './SessionSidebar.vue';

const chatStore = useChatStore();
const sessionCollapsed = ref(false);

/* ---- DOM 引用 ---- */
const messageListRef = ref<HTMLElement | null>(null);
const scrollAnchorRef = ref<HTMLElement | null>(null);
const textareaRef = ref<HTMLTextAreaElement | null>(null);

const inputText = ref('');

/* ---- 初始化 ---- */
onMounted(() => {
  chatStore.loadSessions();
  // 注册滚动更新回调（流式收到内容时自动滚到底）
  chatStore.onUpdate(scrollToBottom);
});

onBeforeUnmount(() => {
  chatStore.offUpdate(scrollToBottom);
});

/* ---- 输入框 ---- */

function handleSend(event?: KeyboardEvent | MouseEvent) {
  event?.preventDefault();
  const text = inputText.value.trim();
  if (!text) return;
  inputText.value = '';
  resetTextareaHeight();
  chatStore.sendMessage(text);
}

function handleShiftEnter(event: KeyboardEvent) {
  // 允许 Shift+Enter 换行，不做提交
  const textarea = textareaRef.value;
  if (textarea) {
    const start = textarea.selectionStart;
    textarea.value = inputText.value.slice(0, start) + '\n' + inputText.value.slice(textarea.selectionEnd);
    inputText.value = textarea.value;
    textarea.selectionStart = textarea.selectionEnd = start + 1;
    autoResizeTextarea();
  }
  event.preventDefault();
}

function autoResizeTextarea() {
  const el = textareaRef.value;
  if (!el) return;
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 128) + 'px';
}

function resetTextareaHeight() {
  const el = textareaRef.value;
  if (!el) return;
  el.style.height = 'auto';
}

/* ---- 自动滚动 ---- */

let userScrolling = false;
let scrollTimer: ReturnType<typeof setTimeout> | null = null;

function scrollToBottom() {
  if (userScrolling) return; // 用户手动滚动时不抢占
  nextTick(() => {
    scrollAnchorRef.value?.scrollIntoView({ behavior: 'smooth' });
  });
}

/** 检测用户是否正在手动滚动 */
function onScroll() {
  const el = messageListRef.value;
  if (!el) return;
  // 如果用户滚到接近底部，视为"不锁定滚动"
  const isNearBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 100;
  if (isNearBottom) {
    userScrolling = false;
  } else {
    userScrolling = true;
    // 5 秒无操作后自动恢复跟随
    if (scrollTimer) clearTimeout(scrollTimer);
    scrollTimer = setTimeout(() => {
      userScrolling = false;
    }, 5000);
  }
}
</script>
