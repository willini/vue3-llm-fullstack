import { defineStore } from 'pinia';
import { ref } from 'vue';

/** 应用级全局状态 */
export const useAppStore = defineStore('app', () => {
  const sidebarCollapsed = ref(false);
  const theme = ref<'light' | 'dark'>('light');

  function toggleSidebar() {
    sidebarCollapsed.value = !sidebarCollapsed.value;
  }

  function setTheme(t: 'light' | 'dark') {
    theme.value = t;
    document.documentElement.classList.toggle('dark', t === 'dark');
  }

  return { sidebarCollapsed, theme, toggleSidebar, setTheme };
});
