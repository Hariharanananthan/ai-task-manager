import type {
  ApiErrorEnvelope,
  LoginCredentials,
  LoginResponse,
  Task,
  TaskPayload,
  TaskQueryParams,
  TaskStats,
  TeamMember,
  TeamQueryParams,
  User,
  AIChatRequest,
  AIChatResponse,
  ConversationMessagesResponse,
  PaginatedConversationsResponse,
  SuggestedQuestion,
  SuggestedQuestionsResponse,
} from '../types';

export type { AIChatRequest };

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '') || '/api';
const TOKEN_STORAGE_KEY = 'taskflow_auth_token';
const USER_STORAGE_KEY = 'taskflow_auth_user';
const CONVERSATION_STORAGE_PREFIX = 'taskflow_ai_conversation_';

export class ApiRequestError extends Error {
  statusCode: number;
  fieldErrors: Record<string, string[]>;

  constructor(message: string, statusCode: number, fieldErrors: Record<string, string[]> = {}) {
    super(message);
    this.name = 'ApiRequestError';
    this.statusCode = statusCode;
    this.fieldErrors = fieldErrors;
  }
}

let authToken: string | null = null;

export function setAuthToken(token: string | null) {
  authToken = token;
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export function getAuthToken(): string | null {
  if (authToken) return authToken;
  if (typeof localStorage !== 'undefined') {
    authToken = localStorage.getItem(TOKEN_STORAGE_KEY);
  }
  return authToken;
}

export function getStoredUser(): User | null {
  if (typeof localStorage === 'undefined') return null;
  const raw = localStorage.getItem(USER_STORAGE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as User;
  } catch {
    return null;
  }
}

export function setStoredUser(user: User | null) {
  if (typeof localStorage === 'undefined') return;
  if (user) {
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
  } else {
    localStorage.removeItem(USER_STORAGE_KEY);
  }
}

export function isAuthenticated(): boolean {
  return !!getAuthToken();
}

function getConversationStorageKey(userId?: number | null): string {
  const resolvedId = userId ?? getStoredUser()?.id ?? 'anon';
  return `${CONVERSATION_STORAGE_PREFIX}${resolvedId}`;
}

export function getActiveConversationId(userId?: number | null): string | null {
  if (typeof localStorage === 'undefined') return null;
  return localStorage.getItem(getConversationStorageKey(userId));
}

export function setActiveConversationId(
  conversationId: string | null,
  userId?: number | null
): void {
  if (typeof localStorage === 'undefined') return;
  const key = getConversationStorageKey(userId);
  if (conversationId) {
    localStorage.setItem(key, conversationId);
  } else {
    localStorage.removeItem(key);
  }
}

export function clearAllConversationStorage(): void {
  if (typeof localStorage === 'undefined') return;
  const keysToRemove: string[] = [];
  for (let i = 0; i < localStorage.length; i += 1) {
    const key = localStorage.key(i);
    if (key && key.startsWith(CONVERSATION_STORAGE_PREFIX)) {
      keysToRemove.push(key);
    }
  }
  keysToRemove.forEach((key) => localStorage.removeItem(key));
}

function normalizeFieldErrors(raw?: Record<string, string[] | string>): Record<string, string[]> {
  if (!raw) return {};
  const normalized: Record<string, string[]> = {};
  for (const [key, value] of Object.entries(raw)) {
    normalized[key] = Array.isArray(value) ? value.map(String) : [String(value)];
  }
  return normalized;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(init?.headers as Record<string, string> ?? {}),
  };
  const token = getAuthToken();
  if (token) {
    headers.Authorization = `Token ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers,
    ...init,
  });

  if (response.status === 204) {
    return undefined as T;
  }

  let data: unknown = null;
  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    data = await response.json();
  }

  if (!response.ok) {
    const envelope = (data && typeof data === 'object' ? data : {}) as ApiErrorEnvelope;
    const message = envelope.message || `Request failed with status ${response.status}.`;
    const fieldErrors = normalizeFieldErrors(envelope.errors);
    throw new ApiRequestError(message, response.status, fieldErrors);
  }

  return data as T;
}

function buildQuery(params: Record<string, string | undefined>): string {
  const searchParams = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value && value.trim()) {
      searchParams.set(key, value.trim());
    }
  }
  const serialized = searchParams.toString();
  return serialized ? `?${serialized}` : '';
}

export function login(credentials: LoginCredentials): Promise<LoginResponse> {
  return request<LoginResponse>('/team-members/login/', {
    method: 'POST',
    body: JSON.stringify(credentials),
  });
}

export function logout(): Promise<void> {
  return request<void>('/team-members/logout/', {
    method: 'POST',
  }).finally(() => {
    setAuthToken(null);
    setStoredUser(null);
    clearAllConversationStorage();
  });
}

export function fetchTaskStats(): Promise<TaskStats> {
  return request<TaskStats>('/tasks/stats/');
}

export function fetchTasks(params: TaskQueryParams = {}): Promise<Task[]> {
  const query = buildQuery({
    status: params.status,
    priority: params.priority,
    assignee: params.assignee,
    search: params.search,
    ordering: params.ordering,
  });
  return request<Task[]>(`/tasks/${query}`);
}

export function fetchTask(id: number): Promise<Task> {
  return request<Task>(`/tasks/${id}/`);
}

export function createTask(payload: TaskPayload): Promise<Task> {
  return request<Task>('/tasks/', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function updateTask(id: number, payload: Partial<TaskPayload>): Promise<Task> {
  return request<Task>(`/tasks/${id}/`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });
}

export function deleteTask(id: number): Promise<void> {
  return request<void>(`/tasks/${id}/`, {
    method: 'DELETE',
  });
}

export function fetchTeamMembers(params: TeamQueryParams = {}): Promise<TeamMember[]> {
  const query = buildQuery({
    department: params.department,
    search: params.search,
  });
  return request<TeamMember[]>(`/team-members/${query}`);
}

export function fetchCurrentUser(): Promise<User> {
  return request<User>('/team-members/');
}

export function chatWithAI(payload: AIChatRequest): Promise<AIChatResponse> {
  return request<AIChatResponse>('/ai/chat/', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function fetchConversations(
  page = 1,
  pageSize = 20
): Promise<PaginatedConversationsResponse> {
  return request<PaginatedConversationsResponse>(
    `/ai/conversations/?page=${page}&page_size=${pageSize}`
  );
}

export function fetchConversationDetail(
  conversationId: string,
  page = 1,
  pageSize = 50
): Promise<ConversationMessagesResponse> {
  return request<ConversationMessagesResponse>(
    `/ai/conversations/${conversationId}/?page=${page}&page_size=${pageSize}`
  );
}

export function deleteConversation(conversationId: string): Promise<void> {
  return request<void>(`/ai/conversations/${conversationId}/`, {
    method: 'DELETE',
  });
}

export async function fetchSuggestedQuestions(): Promise<SuggestedQuestion[]> {
  const data = await request<SuggestedQuestionsResponse | SuggestedQuestion[]>(
    '/ai/suggested-questions/'
  );
  if (Array.isArray(data)) {
    return data;
  }
  if (data && Array.isArray(data.questions)) {
    return data.questions;
  }
  return [];
}
