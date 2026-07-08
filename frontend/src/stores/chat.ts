/**
 * 【对话状态管理】
 * 多会话管理、SSE 流式对话、本地 + 后端双存储
 */
import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import { get, post, del, postStream, type StreamHandle } from '@/utils/request';

/* ========== 类型定义 ========== */

export interface Message {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  createdAt: number;
}

export interface Session {
  id: string;
  title: string;
  messages: Message[];
  createdAt: number;
  updatedAt: number;
}

/* ========== localStorage 键名 ========== */
const STORAGE_KEY = 'chat_sessions';

export const useChatStore = defineStore('chat', () => {
  /* ---- 状态 ---- */
  const sessions = ref<Session[]>([]);
  const currentSessionId = ref<string | null>(null);
  const loading = ref(false);
  const generating = ref(false);
  const error = ref<string | null>(null);
  const temperature = ref(0.7);   // 生成温度
  const topK = ref(3);            // RAG 检索条数

  let currentStream: StreamHandle | null = null;

  /* ---- 计算属性 ---- */

  /** 当前会话对象 */
  const currentSession = computed(() =>
    sessions.value.find((s) => s.id === currentSessionId.value),
  );

  /** 会话列表（按更新时间倒序） */
  const sortedSessions = computed(() =>
    [...sessions.value].sort((a, b) => b.updatedAt - a.updatedAt),
  );

  /** 当前会话的消息列表 */
  const currentMessages = computed(() => currentSession.value?.messages ?? []);

  /* ========== 本地存储 ========== */

  function _saveToLocal() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(sessions.value));
    } catch {
      // localStorage 满时静默失败
    }
  }

  function _loadFromLocal(): Session[] {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  }

  /* ========== 会话 CRUD ========== */

  /** 初始化：从后端加载会话，回退到 localStorage */
  async function loadSessions() {
    try {
      const list: any[] = await get('/chat/sessions');
      sessions.value = list.map(mapSessionFromApi);
    } catch {
      // 后端不可用时从 localStorage 恢复
      sessions.value = _loadFromLocal();
    }
    // 默认选中第一个会话或新建
    if (sessions.value.length === 0) {
      createSession();
    } else {
      currentSessionId.value = sessions.value[0].id;
    }
  }

  /** 创建新会话，同时持久化到后端和本地 */
  async function createSession(): Promise<Session> {
    let id = Date.now().toString();
    let title = '新对话';

    // 尝试在后端创建
    try {
      const res: any = await post('/chat/sessions');
      id = String(res.id);
      title = res.title || title;
    } catch {
      // 离线模式使用本地 ID
    }

    const session: Session = {
      id,
      title,
      messages: [],
      createdAt: Date.now(),
      updatedAt: Date.now(),
    };
    sessions.value.unshift(session);
    currentSessionId.value = session.id;
    _saveToLocal();
    return session;
  }

  /** 删除会话 */
  async function deleteSession(sessionId: string) {
    sessions.value = sessions.value.filter((s) => s.id !== sessionId);
    if (currentSessionId.value === sessionId) {
      currentSessionId.value = sessions.value[0]?.id ?? null;
    }
    _saveToLocal();
    // 异步删除后端数据
    del(`/chat/sessions/${sessionId}`).catch(() => {});
  }

  /** 切换当前会话 */
  function switchSession(sessionId: string) {
    if (generating.value) stopGeneration();
    currentSessionId.value = sessionId;
  }

  /* ========== 发送消息（SSE 流式） ========== */

  async function sendMessage(content: string) {
    if (!content.trim() || generating.value) return;

    let session = currentSession.value;
    if (!session) {
      session = await createSession();
    }
    error.value = null;

    // 添加用户消息
    const userMsg: Message = {
      id: `user_${Date.now()}`,
      role: 'user',
      content,
      createdAt: Date.now(),
    };
    session.messages.push(userMsg);
    session.updatedAt = Date.now();
    _saveToLocal();

    // 创建占位的助手消息（流式填充）
    const assistantMsg: Message = {
      id: `assistant_${Date.now()}`,
      role: 'assistant',
      content: '',
      createdAt: Date.now(),
    };
    session.messages.push(assistantMsg);

    loading.value = true;
    generating.value = true;

    // 发起 SSE 流式请求
    currentStream = postStream(
      '/chat/completions',
      {
        sessionId: session.id,
        content,
        useRag: true,
        temperature: temperature.value,
        topK: topK.value,
      },
      (chunk) => {
        if (chunk.done) return;
        assistantMsg.content += chunk.content;
        _saveToLocal();
        // 通知外部（用于触发滚动更新）
        onUpdateCallbacks.forEach((fn) => fn());
      },
      () => {
        generating.value = false;
        loading.value = false;
        session!.updatedAt = Date.now();
        _saveToLocal();
        currentStream = null;
        onUpdateCallbacks.forEach((fn) => fn());
      },
    );

    // 等待流结束（自动捕获错误）
    try {
      await currentStream.done;
    } catch (err: any) {
      // 如果是用户中止则静默处理
      if (err?.name === 'AbortError') return;
      error.value = err?.message ?? '请求失败';
      assistantMsg.content += `\n\n> ❌ ${error.value}`;
    } finally {
      generating.value = false;
      loading.value = false;
      currentStream = null;
      _saveToLocal();
    }
  }

  /** 停止生成 */
  function stopGeneration() {
    currentStream?.abort();
    generating.value = false;
    loading.value = false;
    currentStream = null;
  }

  /* ========== 滚动更新回调 ========== */

  const onUpdateCallbacks: Array<() => void> = [];

  function onUpdate(fn: () => void) {
    onUpdateCallbacks.push(fn);
  }

  function offUpdate(fn: () => void) {
    const idx = onUpdateCallbacks.indexOf(fn);
    if (idx >= 0) onUpdateCallbacks.splice(idx, 1);
  }

  /* ========== 工具 ========== */

  return {
    // 状态
    sessions,
    currentSessionId,
    loading,
    generating,
    error,
    temperature,
    topK,
    // 计算属性
    currentSession,
    sortedSessions,
    currentMessages,
    // 会话管理
    loadSessions,
    createSession,
    deleteSession,
    switchSession,
    // 消息
    sendMessage,
    stopGeneration,
    // 滚动回调
    onUpdate,
    offUpdate,
  };
});

/* ========== API 数据映射 ========== */

function mapSessionFromApi(data: any): Session {
  return {
    id: String(data.id),
    title: data.title ?? '新对话',
    messages: (data.messages ?? []).map((m: any) => ({
      id: m.id ?? `${m.role}_${Date.now()}`,
      role: m.role,
      content: m.content ?? '',
      createdAt: m.createdAt ?? Date.now(),
    })),
    createdAt: data.createdAt ? new Date(data.createdAt).getTime() : Date.now(),
    updatedAt: data.updatedAt ? new Date(data.updatedAt).getTime() : Date.now(),
  };
}
