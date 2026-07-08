<template>
  <div
    ref="containerRef"
    class="markdown-body"
    v-html="renderedHtml"
  ></div>
</template>

<script setup lang="ts">
import { ref, watch, computed, nextTick } from 'vue';
import { marked } from 'marked';
import hljs from 'highlight.js';
import katex from 'katex';

const props = defineProps<{ content: string }>();

const containerRef = ref<HTMLElement | null>(null);

/** 渲染 Markdown + LaTeX → HTML */
const renderedHtml = computed(() => {
  let raw = props.content;

  // 1. 提取块级 LaTeX $$...$$
  const blockLatexMap = new Map<string, string>();
  raw = raw.replace(/\$\$([\s\S]*?)\$\$/g, (_, code: string) => {
    const key = `__BLOCK_LATEX_${blockLatexMap.size}__`;
    try {
      const html = katex.renderToString(code.trim(), {
        displayMode: true,
        throwOnError: false,
      });
      blockLatexMap.set(key, html);
    } catch {
      blockLatexMap.set(key, `<div class="katex-error">${code.trim()}</div>`);
    }
    return key;
  });

  // 2. 提取行内 LaTeX $...$
  const inlineLatexMap = new Map<string, string>();
  raw = raw.replace(/\$([^$\n]+?)\$/g, (_, code: string) => {
    const key = `__INLINE_LATEX_${inlineLatexMap.size}__`;
    try {
      const html = katex.renderToString(code.trim(), {
        displayMode: false,
        throwOnError: false,
      });
      inlineLatexMap.set(key, html);
    } catch {
      inlineLatexMap.set(key, `<span class="katex-error">${code.trim()}</span>`);
    }
    return key;
  });

  // 3. Markdown → HTML（marked v15 同步返回 string）
  let html = marked.parse(raw) as string;

  // 4. 还原 LaTeX 占位符
  for (const [key, val] of blockLatexMap) {
    html = html.replace(key, () => val);
  }
  for (const [key, val] of inlineLatexMap) {
    html = html.replace(key, () => val);
  }

  return html;
});

/** DOM 更新后高亮代码块 */
watch(
  () => props.content,
  async () => {
    await nextTick();
    if (!containerRef.value) return;
    containerRef.value.querySelectorAll('pre code').forEach((block) => {
      hljs.highlightElement(block as HTMLElement);
    });
  },
  { immediate: false },
);
</script>

<style scoped>
/* Markdown 基础排版 */
.markdown-body :deep(p) {
  margin: 0.5em 0;
  line-height: 1.75;
}
.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  padding-left: 1.5em;
  margin: 0.5em 0;
}
.markdown-body :deep(li) {
  margin: 0.25em 0;
}
.markdown-body :deep(blockquote) {
  border-left: 3px solid #e5e7eb;
  padding-left: 1em;
  margin: 0.5em 0;
  color: #6b7280;
}
.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3),
.markdown-body :deep(h4) {
  margin: 1em 0 0.5em;
  font-weight: 600;
  line-height: 1.4;
}
.markdown-body :deep(h1) { font-size: 1.4em; }
.markdown-body :deep(h2) { font-size: 1.2em; }
.markdown-body :deep(h3) { font-size: 1.1em; }
.markdown-body :deep(a) {
  color: #2563eb;
  text-decoration: underline;
}
.markdown-body :deep(table) {
  border-collapse: collapse;
  width: 100%;
  margin: 0.5em 0;
}
.markdown-body :deep(th),
.markdown-body :deep(td) {
  border: 1px solid #e5e7eb;
  padding: 0.5em 0.75em;
  text-align: left;
}
.markdown-body :deep(th) {
  background: #f9fafb;
  font-weight: 600;
}

/* 代码块 */
.markdown-body :deep(pre) {
  position: relative;
  border-radius: 8px;
  overflow-x: auto;
  margin: 0.75em 0;
  font-size: 0.875em;
  line-height: 1.6;
}
.markdown-body :deep(pre code) {
  display: block;
  padding: 1em;
  background: #1e293b;
  color: #e2e8f0;
  border-radius: 8px;
  font-family: 'SF Mono', 'Fira Code', monospace;
}
.markdown-body :deep(code:not(pre code)) {
  background: #f1f5f9;
  padding: 0.15em 0.4em;
  border-radius: 4px;
  font-size: 0.9em;
  color: #dc2626;
}

/* KaTeX 公式 */
.markdown-body :deep(.katex) {
  font-size: 1.05em;
}
.markdown-body :deep(.katex-error) {
  color: #dc2626;
  font-style: italic;
}
</style>
