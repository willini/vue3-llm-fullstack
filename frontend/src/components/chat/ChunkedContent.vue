<template>
  <div ref="containerRef">
    <!-- 已渲染的分片 -->
    <template v-for="i in renderedCount" :key="i">
      <MarkdownRenderer :content="chunks[i - 1]" />
    </template>

    <!-- 哨兵元素：当它进入视口时加载更多分片 -->
    <div
      v-if="renderedCount < chunks.length"
      ref="sentinelRef"
      class="h-4"
    ></div>

    <!-- 全部加载完成提示 -->
    <div
      v-if="renderedCount >= chunks.length && chunks.length > 1"
      class="mt-2 text-center text-xs text-gray-400 select-none"
    >
      已加载全部内容（共 {{ chunks.length }} 段）
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, watch, nextTick } from 'vue';
import MarkdownRenderer from './MarkdownRenderer.vue';

const props = defineProps<{ content: string }>();

/** 每批渲染的分片数（控制 DOM 量，降低 LCP/FCP） */
const CHUNK_SIZE = 5;

const containerRef = ref<HTMLElement | null>(null);
const sentinelRef = ref<HTMLElement | null>(null);
const renderedCount = ref(CHUNK_SIZE);

/** 按段落拆分内容 */
const chunks = computed(() => {
  const text = props.content;
  if (!text) return [];

  // 先按 Markdown 标题/空行/代码块边界拆分
  const parts: string[] = [];
  const lines = text.split('\n');

  let current = '';
  for (const line of lines) {
    const isBoundary =
      line.startsWith('##') ||
      line.startsWith('---') ||
      line.startsWith('```') ||
      line.trim() === '';

    if (isBoundary && current.length > 0) {
      parts.push(current.trim());
      current = '';
    }
    current += line + '\n';
  }
  if (current.trim()) {
    parts.push(current.trim());
  }

  // 如果分段太少，按固定字符数拆分（长文本兜底）
  if (parts.length <= 3 && text.length > 2000) {
    const rawChunks: string[] = [];
    for (let i = 0; i < text.length; i += 2000) {
      rawChunks.push(text.slice(i, i + 2000));
    }
    return rawChunks;
  }

  return parts.length > 1 ? parts : [text];
});

/** 加载更多分片 */
function loadMore() {
  if (renderedCount.value >= chunks.value.length) return;
  renderedCount.value = Math.min(
    renderedCount.value + CHUNK_SIZE,
    chunks.value.length,
  );
}

/** IntersectionObserver 监听哨兵 */
let observer: IntersectionObserver | null = null;

onMounted(() => {
  observer = new IntersectionObserver(
    (entries) => {
      if (entries[0]?.isIntersecting) {
        loadMore();
      }
    },
    { rootMargin: '200px' },
  );
  if (sentinelRef.value) {
    observer.observe(sentinelRef.value);
  }
});

onBeforeUnmount(() => {
  observer?.disconnect();
});

/** 内容变化时重置分片计数 */
watch(
  () => props.content,
  () => {
    renderedCount.value = CHUNK_SIZE;
    // 重新 attach 哨兵
    nextTick(() => {
      observer?.disconnect();
      if (sentinelRef.value) {
        observer?.observe(sentinelRef.value);
      }
    });
  },
);
</script>
