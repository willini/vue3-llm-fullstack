<template>
  <div class="flex h-screen overflow-hidden">
    <Sidebar :collapsed="appStore.sidebarCollapsed" @toggle="appStore.toggleSidebar" />
    <main class="flex flex-1 flex-col overflow-hidden bg-gray-50">
      <div class="flex-1 overflow-y-auto p-6">
        <slot />
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { useAppStore } from '@/stores/app';
import Sidebar from './Sidebar.vue';

const appStore = useAppStore();
</script>
