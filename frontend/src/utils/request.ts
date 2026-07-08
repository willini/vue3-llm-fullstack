/**
 * 【统一请求工具】
 * 基于 fetch 封装，支持 JSON / SSE 流式请求
 * SSE 返回 StreamHandle，可外部中止
 */

const BASE_URL = '/api';

/* ========== 类型定义 ========== */

export interface StreamChunk {
  content: string;
  done: boolean;
}

export interface StreamHandle {
  /** 中止流式请求 */
  abort: () => void;
  /** 流结束后的 Promise（reject 表示出错） */
  done: Promise<void>;
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE';
  body?: unknown;
  headers?: Record<string, string>;
  streaming?: boolean;
  onStream?: (chunk: StreamChunk) => void;
  onStreamEnd?: () => void;
  signal?: AbortSignal;
}

/* ========== 核心请求方法 ========== */

export async function request<T = unknown>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const {
    method = 'GET',
    body,
    headers = {},
    streaming = false,
    onStream,
    onStreamEnd,
    signal,
  } = options;

  const fetchOptions: RequestInit = {
    method,
    headers: { 'Content-Type': 'application/json', ...headers },
    signal,
  };
  if (body && method !== 'GET') {
    fetchOptions.body = JSON.stringify(body);
  }

  const url = `${BASE_URL}${path}`;

  // —— SSE 流式请求 ——
  if (streaming) {
    const response = await fetch(url, fetchOptions);
    if (!response.ok) {
      const text = await response.text().catch(() => '');
      throw new Error(`HTTP ${response.status}: ${text}`);
    }

    const reader = response.body?.getReader();
    if (!reader) throw new Error('Response body is not readable');

    const decoder = new TextDecoder();
    let buffer = ''; // 跨 chunk 缓冲

    const pump = async (): Promise<void> => {
      while (true) {
        const { done, value } = await reader.read();
        if (done) {
          // 处理 buffer 中剩余的行
          _processBuffer(buffer, onStream);
          onStreamEnd?.();
          return;
        }
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        // 最后一段可能不完整，留在 buffer 中
        buffer = lines.pop() ?? '';
        for (const line of lines) {
          _processLine(line.trimEnd(), onStream);
        }
      }
    };

    return pump() as unknown as Promise<T>;
  }

  // —— 普通 JSON 请求 ——
  const response = await fetch(url, fetchOptions);
  if (!response.ok) {
    const text = await response.text().catch(() => '');
    throw new Error(`HTTP ${response.status}: ${text}`);
  }
  return response.json() as Promise<T>;
}

/* ========== SSE 流式对外方法 ========== */

/**
 * SSE 流式 POST 请求
 * 返回 StreamHandle，可通过 .abort() 停止生成
 */
export function postStream(
  path: string,
  body: unknown,
  onStream: (chunk: StreamChunk) => void,
  onStreamEnd?: () => void,
): StreamHandle {
  const controller = new AbortController();

  const done = request(path, {
    method: 'POST',
    body,
    streaming: true,
    onStream,
    onStreamEnd,
    signal: controller.signal,
  }).catch((err) => {
    if (err.name === 'AbortError') return;
    throw err;
  }) as Promise<void>;

  return { abort: () => controller.abort(), done };
}

/* ========== GET / POST 快捷方法 ========== */

export function get<T = unknown>(path: string, params?: Record<string, string>) {
  const qs = params ? '?' + new URLSearchParams(params).toString() : '';
  return request<T>(`${path}${qs}`, { method: 'GET' });
}

export function post<T = unknown>(path: string, body?: unknown) {
  return request<T>(path, { method: 'POST', body });
}

export function del<T = unknown>(path: string) {
  return request<T>(path, { method: 'DELETE' });
}

/* ========== 内部工具 ========== */

/** 逐行处理 SSE 数据 */
function _processLine(line: string, onStream?: (chunk: StreamChunk) => void) {
  if (line.startsWith('data: ')) {
    const payload = line.slice(6);
    if (!payload) return;
    try {
      const chunk: StreamChunk = JSON.parse(payload);
      onStream?.(chunk);
    } catch {
      // 非 JSON 则直接当 content 处理
      onStream?.({ content: payload, done: false });
    }
  }
}

/** 处理 buffer 末尾的残余行 */
function _processBuffer(buffer: string, onStream?: (chunk: StreamChunk) => void) {
  if (!buffer.trim()) return;
  for (const line of buffer.split('\n')) {
    _processLine(line.trimEnd(), onStream);
  }
}
