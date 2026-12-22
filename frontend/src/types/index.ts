export type TaskStatus = 'todo' | 'in_progress' | 'in_review' | 'done';

export type TaskPriority = 'low' | 'medium' | 'high' | 'urgent';

export interface TaskAssigneeSummary {
  id: number;
  full_name: string;
  email: string;
  role: string;
  department: Department;
  department_label: string;
  availability: AvailabilityStatus;
  availability_label: string;
}

export interface Task {
  id: number;
  title: string;
  description: string;
  status: TaskStatus;
  status_label: string;
  priority: TaskPriority;
  priority_label: string;
  due_date: string | null;
  estimated_hours: string | null;
  tags: string;
  tag_list: string[];
  assignee: number | null;
  assignee_detail: TaskAssigneeSummary | null;
  is_overdue: boolean;
  created_at: string;
  updated_at: string;
}

export interface TaskPayload {
  title: string;
  description: string;
  status: TaskStatus;
  priority: TaskPriority;
  due_date: string | null;
  estimated_hours: number | null;
  tags: string;
  assignee?: number | null;
}

export interface TaskStats {
  total: number;
  completion_rate: number;
  overdue: number;
  due_soon: number;
  unassigned?: number;
  by_status: Record<TaskStatus, number>;
  by_priority: Record<TaskPriority, number>;
  recent_tasks: Task[];
}

export type Department = 'engineering' | 'design' | 'product' | 'qa' | 'operations';

export type AvailabilityStatus = 'active' | 'busy' | 'away';

export interface TeamMember {
  id: number;
  full_name: string;
  email: string;
  role: string;
  department: Department;
  department_label: string;
  availability: AvailabilityStatus;
  availability_label: string;
  location: string;
  bio: string;
  joined_at: string | null;
  created_at: string;
}

export interface TaskQueryParams {
  status?: TaskStatus | '';
  priority?: TaskPriority | '';
  assignee?: string;
  search?: string;
  ordering?: string;
}

export interface TeamQueryParams {
  department?: Department | '';
  search?: string;
}

export interface ApiErrorEnvelope {
  status_code?: number;
  message?: string;
  errors?: Record<string, string[] | string>;
}

export type UserRole = 'admin' | 'employee';

export interface User {
  id: number;
  full_name: string;
  email: string;
  role: string;
  user_role: UserRole;
  user_role_label: string;
  department: Department;
  department_label: string;
  availability: AvailabilityStatus;
  availability_label: string;
  location: string;
  bio: string;
  joined_at: string | null;
  created_at: string;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface LoginResponse {
  token: string;
  user: User;
}

export interface AuthState {
  isAuthenticated: boolean;
  user: User | null;
  token: string | null;
  login: (credentials: LoginCredentials) => Promise<void>;
  logout: () => void;
  setAuth: (token: string, user: User) => void;
  isAdmin: boolean;
  isEmployee: boolean;
}

export type MessageRole = 'user' | 'assistant';

export interface ChatMessage {
  role: MessageRole;
  content: string;
  timestamp: string;
}

export interface AIChatRequest {
  message: string;
  conversation_id?: string | null;
  conversation_history?: ChatMessage[];
}

export interface AIChatResponse {
  success: boolean;
  answer: string;
  tool_calls?: Array<{ tool: string; args: Record<string, unknown>; result: unknown }>;
  execution_time_ms?: number;
  conversation_id?: string;
  conversation_title?: string;
}

export interface ConversationSummary {
  id: string;
  title: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface PaginatedConversationsResponse {
  success: boolean;
  count: number;
  next: string | null;
  previous: string | null;
  results: ConversationSummary[];
}

export interface PersistedChatMessage {
  id: number;
  role: MessageRole;
  content: string;
  created_at: string;
}

export interface ConversationMessagesResponse {
  success: boolean;
  conversation: {
    id: string;
    title: string;
    created_at: string;
    updated_at: string;
  };
  count: number;
  next: string | null;
  previous: string | null;
  results: PersistedChatMessage[];
}

export interface SuggestedQuestion {
  id: string;
  text: string;
  category: string;
}

export interface SuggestedQuestionsResponse {
  success: boolean;
  questions: SuggestedQuestion[];
}
