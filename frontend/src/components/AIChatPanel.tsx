import { useCallback, useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import {
  AlertCircle,
  ArrowLeft,
  Bot,
  History,
  Loader2,
  MessageSquare,
  Send,
  SquarePen,
  Trash2,
  X,
} from 'lucide-react';
import {
  chatWithAI,
  deleteConversation,
  fetchConversationDetail,
  fetchConversations,
  fetchSuggestedQuestions,
  getActiveConversationId,
  setActiveConversationId,
  type AIChatRequest,
} from '../api/client';
import type { ChatMessage, ConversationSummary, SuggestedQuestion } from '../types';
import { ChatMessageBubble } from './ChatMessageBubble';

interface AIChatPanelProps {
  isOpen: boolean;
  onClose: () => void;
  usePortal?: boolean;
  userId?: number | null;
}

const SUGGESTED_QUESTIONS_FALLBACK: SuggestedQuestion[] = [
  { id: '1', text: 'How do I create a new task?', category: 'Tasks' },
  { id: '2', text: 'What are the task priorities?', category: 'Tasks' },
  { id: '3', text: 'How do I assign a task to a team member?', category: 'Tasks' },
  { id: '4', text: 'How do I filter tasks by status?', category: 'Tasks' },
  { id: '5', text: 'What is the difference between In Progress and In Review?', category: 'Tasks' },
  { id: '6', text: 'How do I view my assigned tasks?', category: 'Tasks' },
];

function formatRelativeTime(isoDate: string): string {
  const parsed = new Date(isoDate);
  if (Number.isNaN(parsed.getTime())) return '';
  return parsed.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}

export function AIChatPanel({
  isOpen,
  onClose,
  usePortal = true,
  userId = null,
}: AIChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [activeConversationId, setActiveConvState] = useState<string | null>(() =>
    getActiveConversationId(userId)
  );
  const [conversationTitle, setConversationTitle] = useState<string>('AI Assistant');
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isRestoring, setIsRestoring] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [suggestedQuestions, setSuggestedQuestions] = useState<SuggestedQuestion[]>([]);
  const [showSuggestions, setShowSuggestions] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const [showHistory, setShowHistory] = useState(false);
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [historyPage, setHistoryPage] = useState(1);
  const [hasMoreHistory, setHasMoreHistory] = useState(false);
  const [deletingConvId, setDeletingConvId] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const previousUserIdRef = useRef<number | null>(userId);
  const restoredForConvRef = useRef<string | null>(null);

  const persistActiveConversation = useCallback(
    (nextId: string | null) => {
      setActiveConvState(nextId);
      setActiveConversationId(nextId, userId);
    },
    [userId]
  );

  // Clear local state if the authenticated user changes or logs out.
  useEffect(() => {
    if (previousUserIdRef.current !== userId) {
      previousUserIdRef.current = userId;
      restoredForConvRef.current = null;
      const savedForUser = userId ? getActiveConversationId(userId) : null;
      setActiveConvState(savedForUser);
      setMessages([]);
      setConversationTitle('AI Assistant');
      setShowSuggestions(!savedForUser);
      setConversations([]);
      setShowHistory(false);
      setError(null);
      setHistoryError(null);
    }
  }, [userId]);

  useEffect(() => {
    if (messagesEndRef.current && typeof messagesEndRef.current.scrollIntoView === 'function') {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages]);

  // Load suggested starter questions when starting fresh.
  useEffect(() => {
    if (isOpen && !activeConversationId && suggestedQuestions.length === 0) {
      fetchSuggestedQuestions()
        .then((questions) => {
          setSuggestedQuestions(
            Array.isArray(questions) && questions.length > 0
              ? questions
              : SUGGESTED_QUESTIONS_FALLBACK
          );
        })
        .catch(() => setSuggestedQuestions(SUGGESTED_QUESTIONS_FALLBACK));
    }
  }, [isOpen, activeConversationId, suggestedQuestions.length]);

  const loadConversationMessages = useCallback(
    async (convId: string) => {
      setIsRestoring(true);
      setError(null);
      try {
        const detail = await fetchConversationDetail(convId);
        const restored: ChatMessage[] = (detail.results || []).map((msg) => ({
          role: msg.role,
          content: msg.content,
          timestamp: msg.created_at,
        }));
        restoredForConvRef.current = convId;
        persistActiveConversation(detail.conversation.id);
        setConversationTitle(detail.conversation.title || 'AI Assistant');
        setMessages(restored);
        setShowSuggestions(restored.length === 0);
      } catch (err) {
        restoredForConvRef.current = null;
        if (err instanceof Error && err.name === 'ApiRequestError') {
          const apiErr = err as unknown as { statusCode: number; message: string };
          if (apiErr.statusCode === 403 || apiErr.statusCode === 404) {
            persistActiveConversation(null);
            setConversationTitle('AI Assistant');
            setMessages([]);
            setShowSuggestions(true);
            return;
          }
          setError(apiErr.message || 'Unable to restore conversation.');
        } else {
          setError('Unable to restore conversation.');
        }
      } finally {
        setIsRestoring(false);
      }
    },
    [persistActiveConversation]
  );

  // Restore active conversation after page refresh when panel opens.
  useEffect(() => {
    if (
      isOpen &&
      activeConversationId &&
      messages.length === 0 &&
      restoredForConvRef.current !== activeConversationId
    ) {
      void loadConversationMessages(activeConversationId);
    }
  }, [isOpen, activeConversationId, messages.length, loadConversationMessages]);

  useEffect(() => {
    if (isOpen && !showHistory) {
      setTimeout(() => textareaRef.current?.focus(), 100);
    }
  }, [isOpen, showHistory]);

  const loadHistory = useCallback(async (page = 1, append = false) => {
    setHistoryLoading(true);
    setHistoryError(null);
    try {
      const data = await fetchConversations(page, 20);
      const rows = Array.isArray(data.results) ? data.results : [];
      setConversations((prev) => (append ? [...prev, ...rows] : rows));
      setHistoryPage(page);
      setHasMoreHistory(Boolean(data.next));
    } catch (err) {
      setHistoryError(
        err instanceof Error ? err.message : 'Unable to load conversation history.'
      );
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  const handleOpenHistory = () => {
    setShowHistory(true);
    void loadHistory(1, false);
  };

  const handleNewChat = () => {
    restoredForConvRef.current = null;
    persistActiveConversation(null);
    setConversationTitle('AI Assistant');
    setMessages([]);
    setInputValue('');
    setError(null);
    setShowSuggestions(true);
    setShowHistory(false);
  };

  const handleSelectConversation = async (conv: ConversationSummary) => {
    setShowHistory(false);
    await loadConversationMessages(conv.id);
  };

  const handleDeleteConversation = async (
    e: React.MouseEvent,
    conv: ConversationSummary
  ) => {
    e.stopPropagation();
    setDeletingConvId(conv.id);
    setHistoryError(null);
    try {
      await deleteConversation(conv.id);
      setConversations((prev) => prev.filter((item) => item.id !== conv.id));
      if (activeConversationId === conv.id) {
        restoredForConvRef.current = null;
        persistActiveConversation(null);
        setConversationTitle('AI Assistant');
        setMessages([]);
        setShowSuggestions(true);
      }
    } catch (err) {
      setHistoryError(
        err instanceof Error ? err.message : 'Failed to delete conversation.'
      );
    } finally {
      setDeletingConvId(null);
    }
  };

  const handleSend = useCallback(
    async (overrideMessage?: string) => {
      const trimmed = (overrideMessage ?? inputValue).trim();
      if (!trimmed || isLoading || isSubmitting || isRestoring) return;

      setIsSubmitting(true);
      setError(null);

      const userMessage: ChatMessage = {
        role: 'user',
        content: trimmed,
        timestamp: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, userMessage]);
      setInputValue('');
      setShowSuggestions(false);
      setIsLoading(true);

      try {
        const payload: AIChatRequest = {
          message: trimmed,
          ...(activeConversationId ? { conversation_id: activeConversationId } : {}),
        };

        const response = await chatWithAI(payload);

        if (response.conversation_id) {
          restoredForConvRef.current = response.conversation_id;
          persistActiveConversation(response.conversation_id);
        }
        if (response.conversation_title) {
          setConversationTitle(response.conversation_title);
        }

        const assistantMessage: ChatMessage = {
          role: 'assistant',
          content: response.answer || 'No response received.',
          timestamp: new Date().toISOString(),
        };

        setMessages((prev) => [...prev, assistantMessage]);
      } catch (err) {
        // Keep UI consistent with backend atomic persistence: remove unsent turn & restore draft.
        setMessages((prev) => prev.slice(0, -1));
        setInputValue(trimmed);
        if (messages.length === 0) {
          setShowSuggestions(true);
        }

        let errorMessage = 'Failed to get response. Please try again.';
        if (err instanceof Error) {
          if (err.name === 'ApiRequestError') {
            const apiError = err as unknown as { statusCode: number; message: string };
            if (apiError.statusCode === 401) {
              errorMessage = 'Your session has expired. Please log in again.';
            } else if (apiError.statusCode >= 500) {
              errorMessage = 'Server error. Please try again later.';
            } else if (apiError.statusCode === 0) {
              errorMessage = 'Network error. Please check your connection.';
            } else {
              errorMessage = apiError.message || errorMessage;
            }
          } else {
            errorMessage = err.message || errorMessage;
          }
        }
        setError(errorMessage);
      } finally {
        setIsLoading(false);
        setIsSubmitting(false);
      }
    },
    [
      inputValue,
      isLoading,
      isSubmitting,
      isRestoring,
      activeConversationId,
      persistActiveConversation,
      messages.length,
    ]
  );

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        void handleSend();
      }
    },
    [handleSend]
  );

  const handleSuggestionClick = (question: SuggestedQuestion) => {
    void handleSend(question.text);
  };

  if (!isOpen) return null;

  const panelContent = (
    <div
      className="fixed bottom-4 right-4 z-50 lg:bottom-6 lg:right-6"
      onKeyDown={(e) => {
        if (e.key === 'Escape') onClose();
      }}
    >
      <div className="flex flex-col w-[calc(100vw-2rem)] sm:w-[420px] max-h-[calc(100vh-2rem)] h-[540px] bg-white rounded-2xl shadow-xl ring-1 ring-slate-200 overflow-hidden animate-slide-up">
        {/* Header */}
        <div className="flex items-center justify-between gap-2 px-4 py-3 border-b border-slate-100 bg-slate-50">
          <div className="flex items-center gap-2.5 min-w-0">
            {showHistory ? (
              <button
                type="button"
                onClick={() => setShowHistory(false)}
                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-200/70 hover:text-slate-700 transition-colors"
                aria-label="Back to chat"
              >
                <ArrowLeft className="h-4 w-4" />
              </button>
            ) : (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-indigo-600 text-white">
                <Bot className="h-4 w-4" />
              </div>
            )}
            <div className="min-w-0">
              <h3 className="truncate text-sm font-semibold text-slate-900">
                {showHistory ? 'Conversation History' : conversationTitle}
              </h3>
              <p className="text-[11px] text-slate-500 truncate">
                {showHistory
                  ? 'Select a previous conversation or start fresh'
                  : activeConversationId
                    ? 'Persistent conversation active'
                    : 'How can I help you today?'}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-1 shrink-0">
            <button
              type="button"
              onClick={handleNewChat}
              disabled={isLoading || isSubmitting}
              className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-200/70 hover:text-indigo-600 transition-colors disabled:opacity-40"
              aria-label="New chat"
              title="New chat"
            >
              <SquarePen className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => (showHistory ? setShowHistory(false) : handleOpenHistory())}
              disabled={isLoading || isSubmitting}
              className={`rounded-lg p-1.5 transition-colors disabled:opacity-40 ${
                showHistory
                  ? 'bg-indigo-100 text-indigo-700'
                  : 'text-slate-500 hover:bg-slate-200/70 hover:text-slate-700'
              }`}
              aria-label="Conversation history"
              title="Conversation history"
            >
              <History className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-200/70 hover:text-slate-600 transition-colors"
              aria-label="Close chat"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>

        {/* Body */}
        {showHistory ? (
          <div className="flex-1 min-h-0 overflow-y-auto p-4 space-y-2.5">
            {historyError && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 flex items-center justify-between gap-2">
                <span>{historyError}</span>
                <button
                  type="button"
                  onClick={() => void loadHistory(1, false)}
                  className="font-semibold underline shrink-0"
                >
                  Retry
                </button>
              </div>
            )}

            {historyLoading && conversations.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-14 text-slate-400 gap-2">
                <Loader2 className="h-6 w-6 animate-spin" />
                <span className="text-xs">Loading conversations...</span>
              </div>
            ) : conversations.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-14 text-center px-4">
                <MessageSquare className="h-8 w-8 text-slate-300" />
                <p className="mt-2 text-sm font-medium text-slate-700">
                  No previous conversations yet
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Start a chat and your conversation history will appear here.
                </p>
                <button
                  type="button"
                  onClick={handleNewChat}
                  className="mt-4 rounded-lg bg-indigo-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
                >
                  Start New Chat
                </button>
              </div>
            ) : (
              <>
                {conversations.map((conv) => {
                  const isActive = conv.id === activeConversationId;
                  return (
                    <div
                      key={conv.id}
                      onClick={() => void handleSelectConversation(conv)}
                      role="button"
                      tabIndex={0}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                          e.preventDefault();
                          void handleSelectConversation(conv);
                        }
                      }}
                      className={`group flex items-center justify-between gap-2 rounded-xl border p-3 cursor-pointer transition-colors ${
                        isActive
                          ? 'border-indigo-300 bg-indigo-50/70'
                          : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50'
                      }`}
                    >
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-medium text-slate-900">
                          {conv.title}
                        </p>
                        <p className="mt-0.5 text-[11px] text-slate-500">
                          {conv.message_count} messages · {formatRelativeTime(conv.updated_at)}
                        </p>
                      </div>
                      <button
                        type="button"
                        disabled={deletingConvId === conv.id}
                        onClick={(e) => void handleDeleteConversation(e, conv)}
                        aria-label={`Delete conversation ${conv.title}`}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600 transition-colors disabled:opacity-40"
                        title="Delete conversation"
                      >
                        {deletingConvId === conv.id ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <Trash2 className="h-4 w-4" />
                        )}
                      </button>
                    </div>
                  );
                })}

                {hasMoreHistory && (
                  <button
                    type="button"
                    disabled={historyLoading}
                    onClick={() => void loadHistory(historyPage + 1, true)}
                    className="w-full rounded-lg border border-slate-200 py-2 text-xs font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-50"
                  >
                    {historyLoading ? 'Loading...' : 'Load more'}
                  </button>
                )}
              </>
            )}
          </div>
        ) : (
          <>
            <div className="flex-1 min-h-0 overflow-y-auto p-4 space-y-4">
              {isRestoring ? (
                <div className="flex flex-col items-center justify-center py-14 text-slate-400 gap-2">
                  <Loader2 className="h-6 w-6 animate-spin" />
                  <span className="text-xs">Restoring conversation...</span>
                </div>
              ) : (
                <>
                  {messages.length === 0 && showSuggestions && (
                    <div className="space-y-3">
                      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider px-1">
                        Suggested questions
                      </p>
                      <div className="flex flex-wrap gap-2">
                        {(Array.isArray(suggestedQuestions) ? suggestedQuestions : []).map(
                          (question) => (
                            <button
                              key={question.id}
                              type="button"
                              onClick={() => handleSuggestionClick(question)}
                              disabled={isLoading}
                              className="text-xs font-medium text-slate-700 hover:text-indigo-700 px-3 py-1.5 rounded-full bg-slate-50 hover:bg-indigo-50 border border-slate-200 hover:border-indigo-200 transition-all disabled:opacity-50 disabled:cursor-not-allowed text-left"
                            >
                              {question.text}
                            </button>
                          )
                        )}
                      </div>
                    </div>
                  )}

                  {messages.map((message, index) => (
                    <ChatMessageBubble
                      key={`${message.timestamp}-${index}`}
                      message={message}
                      isLoading={
                        isLoading && index === messages.length - 1 && message.role === 'assistant'
                      }
                    />
                  ))}

                  {isLoading &&
                    messages.length > 0 &&
                    messages[messages.length - 1].role === 'user' && (
                      <ChatMessageBubble
                        message={{
                          role: 'assistant',
                          content: '',
                          timestamp: new Date().toISOString(),
                        }}
                        isLoading={true}
                      />
                    )}
                </>
              )}

              <div ref={messagesEndRef} />
            </div>

            {error && (
              <div className="mx-4 mb-3 p-3 rounded-lg border border-rose-200 bg-rose-50">
                <div className="flex items-center gap-2 text-sm text-rose-700">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  <span className="flex-1">{error}</span>
                  <button
                    type="button"
                    onClick={() => setError(null)}
                    className="ml-auto text-rose-500 hover:text-rose-700"
                    aria-label="Dismiss error"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              </div>
            )}

            <div className="border-t border-slate-100 bg-white p-4">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  void handleSend();
                }}
                className="flex flex-col gap-2"
              >
                <div className="relative">
                  <textarea
                    ref={textareaRef}
                    value={inputValue}
                    onChange={(e) => setInputValue(e.target.value)}
                    onKeyDown={handleKeyDown}
                    placeholder="Ask me anything about tasks..."
                    disabled={isLoading || isSubmitting || isRestoring}
                    rows={1}
                    className="w-full min-h-[44px] max-h-32 px-4 py-2.5 pr-12 text-sm text-slate-900 bg-slate-50 border border-slate-200 rounded-xl placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 disabled:opacity-50 disabled:cursor-not-allowed resize-none"
                    aria-label="Chat message input"
                  />
                  <button
                    type="submit"
                    disabled={!inputValue.trim() || isLoading || isSubmitting || isRestoring}
                    className="absolute right-2 bottom-2 rounded-lg p-2 text-slate-400 hover:text-indigo-600 hover:bg-indigo-50 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
                    aria-label="Send message"
                  >
                    <Send className="h-5 w-5" />
                  </button>
                </div>
                <p className="text-[10px] text-slate-400 text-center">
                  Press Enter to send, Shift+Enter for new line
                </p>
              </form>
            </div>
          </>
        )}
      </div>
    </div>
  );

  if (usePortal === false) {
    return panelContent;
  }

  return createPortal(panelContent, document.body);
}
