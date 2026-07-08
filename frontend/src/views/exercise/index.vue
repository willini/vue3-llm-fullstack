<template>
  <div class="mx-auto max-w-4xl">
    <h1 class="mb-6 text-2xl font-bold text-gray-900">手写答题</h1>

    <!-- Canvas 手写区域（占位） -->
    <div class="mb-6 rounded-xl border-2 border-dashed border-gray-300 bg-white p-6">
      <canvas
        ref="canvasRef"
        class="h-64 w-full rounded-lg border border-gray-200"
        @mousedown="startDraw"
        @mousemove="drawing"
        @mouseup="endDraw"
        @mouseleave="endDraw"
      ></canvas>
      <div class="mt-3 flex gap-2">
        <button class="rounded-lg border border-gray-300 px-3 py-1.5 text-sm text-gray-600 hover:bg-gray-50" @click="clearCanvas">
          清空
        </button>
        <button class="rounded-lg bg-primary-600 px-3 py-1.5 text-sm text-white hover:bg-primary-700">
          识别
        </button>
      </div>
    </div>

    <!-- 题目列表占位 -->
    <div class="space-y-4">
      <div v-for="i in 2" :key="i" class="rounded-xl border border-gray-200 bg-white p-4">
        <p class="text-sm text-gray-800">第 {{ i }} 题：示例题目描述</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';

const canvasRef = ref<HTMLCanvasElement | null>(null);
const ctx = ref<CanvasRenderingContext2D | null>(null);
let isDrawing = false;

onMounted(() => {
  if (canvasRef.value) {
    canvasRef.value.width = canvasRef.value.offsetWidth;
    canvasRef.value.height = canvasRef.value.offsetHeight;
    ctx.value = canvasRef.value.getContext('2d');
    if (ctx.value) {
      ctx.value.strokeStyle = '#333';
      ctx.value.lineWidth = 3;
      ctx.value.lineCap = 'round';
      ctx.value.lineJoin = 'round';
    }
  }
});

function startDraw(e: MouseEvent) {
  isDrawing = true;
  const rect = canvasRef.value!.getBoundingClientRect();
  ctx.value?.beginPath();
  ctx.value?.moveTo(e.clientX - rect.left, e.clientY - rect.top);
}

function drawing(e: MouseEvent) {
  if (!isDrawing) return;
  const rect = canvasRef.value!.getBoundingClientRect();
  ctx.value?.lineTo(e.clientX - rect.left, e.clientY - rect.top);
  ctx.value?.stroke();
}

function endDraw() {
  isDrawing = false;
}

function clearCanvas() {
  if (canvasRef.value && ctx.value) {
    ctx.value.clearRect(0, 0, canvasRef.value.width, canvasRef.value.height);
  }
}
</script>
