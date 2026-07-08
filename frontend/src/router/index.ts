import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router';

/** 基础路由表 */
const routes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/chat',
  },
  {
    path: '/chat',
    name: 'Chat',
    component: () => import('@/views/chat/index.vue'),
    meta: { title: '对话', icon: 'chat' },
  },
  {
    path: '/knowledge',
    name: 'Knowledge',
    component: () => import('@/views/knowledge/index.vue'),
    meta: { title: '知识库', icon: 'knowledge' },
  },
  {
    path: '/exercise',
    name: 'Exercise',
    component: () => import('@/views/exercise/index.vue'),
    meta: { title: '手写答题', icon: 'exercise' },
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('@/views/settings/index.vue'),
    meta: { title: '系统设置', icon: 'settings' },
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

export default router;
