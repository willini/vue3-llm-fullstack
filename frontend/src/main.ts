import { createApp } from 'vue';
import { createPinia } from 'pinia';
import App from './App.vue';
import router from './router';
import './styles/global.css';

// KaTeX 公式样式 + highlight.js 代码高亮主题
import 'katex/dist/katex.min.css';
import 'highlight.js/styles/atom-one-dark.min.css';

const app = createApp(App);
app.use(createPinia());
app.use(router);
app.mount('#app');
