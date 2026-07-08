import { defineConfig } from '@rsbuild/core';
import { pluginVue } from '@rsbuild/plugin-vue';

export default defineConfig({
  plugins: [pluginVue()],
  source: {
    entry: { index: './src/main.ts' },
  },
  resolve: {
    alias: { '@': './src' },
  },
  html: {
    template: './index.html',
  },
  server: {
    port: 3000,
    proxy: {
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true },
    },
  },
  output: {
    // 分包策略：按路由懒加载拆分
    filenameHash: true,
  },
  performance: {
    // 关闭默认的懒加载提示
    chunkSplit: {
      strategy: 'split-by-experience',
    },
  },
});
