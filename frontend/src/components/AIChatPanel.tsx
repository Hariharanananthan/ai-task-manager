import { useEffect, useRef, useState, useCallback } from 'react';
import { createPortal } from 'react-dom';
import { X, Send, AlertCircle, Bot } from 'lucide-react';
import { chatWithAI, fetchSuggestedQuestions, type AIChatRequest } from '../api/client';
import type { ChatMessage, SuggestedQuestion } from '../types';
import { ChatMessageBubble } from './ChatMessageBubble';

interface AIChatPanelProps {
  isOpen: boolean;
  onClose: () => void;
  usePortal?: boolean;
}

const SUGGESTED_QUESTIONS_FALLBACK: SuggestedQuestion[] = [
  { id: '1', text: 'How do I create a new task?', category: 'Tasks' },
  { id: '2', text: 'What are the task priorities?', category: 'Tasks' },
  { id: '3', text: 'How do I assign a task to a team member?', category: 'Tasks' },
  { id: '4', text: 'How do I filter tasks by status?', category: 'Tasks' },
  { id: '5', text: 'What is the difference between In Progress and In Review?', category: 'Tasks' },
  { id: '6', text: 'How do I view my assigned tasks?', category: 'Tasks' },
];

export function AIChatPanel({ isOpen, onClose, usePortal = true }: AIChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [suggestedQuestions, setSuggestedQuestions] = useState<SuggestedQuestion[]>([]);
  const [showSuggestions, setShowSuggestions] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const conversationHistoryRef = useRef<ChatMessage[]>([]);

  useEffect(() => {
    if (messagesEndRef.current && typeof messagesEndRef.current.scrollIntoView === 'function') {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages]);

  useEffect(() => {
    if (isOpen) {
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
  }, [isOpen]);

  useEffect(() => {
    if (isOpen) {
      setTimeout(() => textareaRef.current?.focus(), 100);
    }
  }, [isOpen]);

  const handleSend = useCallback(
    async (overrideMessage?: string) => {
      const trimmed = (overrideMessage ?? inputValue).trim();
      if (!trimmed || isLoading || isSubmitting) return;

      setIsSubmitting(true);
      setError(null);

      const userMessage: ChatMessage = {
        role: 'user',
        content: trimmed,
        timestamp: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, userMessage]);
      conversationHistoryRef.current = [...conversationHistoryRef.current, userMessage];
      setInputValue('');
      setShowSuggestions(false);
      setIsLoading(true);

      try {
        const request: AIChatRequest = {
          message: trimmed,
          conversation_history: conversationHistoryRef.current.slice(-10),
        };

        const response = await chatWithAI(request);

        const assistantMessage: ChatMessage = {
          role: 'assistant',
          content: response.answer || 'No response received.',
          timestamp: new Date().toISOString(),
        };

        setMessages((prev) => [...prev, assistantMessage]);
        conversationHistoryRef.current = [...conversationHistoryRef.current, assistantMessage];
      } catch (err) {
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
    [inputValue, isLoading, isSubmitting]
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

  const handleClose = () => {
    onClose();
    setMessages([]);
    setInputValue('');
    setError(null);
    setShowSuggestions(true);
    conversationHistoryRef.current = [];
  };

  if (!isOpen) return null;

  const panelContent = (
    <div
      className="fixed bottom-4 right-4 z-50 lg:bottom-6 lg:right-6"
      onKeyDown={(e) => {
        if (e.key === 'Escape') handleClose();
      }}
    >
      <div className="flex flex-col w-[calc(100vw-2rem)] sm:w-[420px] max-h-[calc(100vh-2rem)] h-[540px] bg-white rounded-2xl shadow-xl ring-1 ring-slate-200 overflow-hidden animate-slide-up">
        <div className="flex items-center justify-between px-4 py-3 border-b border-slate-100 bg-slate-50">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white">
              <Bot className="h-4 w-4" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-slate-900">AI Assistant</h3>
              <p className="text-[11px] text-slate-500">How can I help you today?</p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600 transition-colors"
            aria-label="Close chat"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 min-h-0 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 && showSuggestions && (
            <div className="space-y-3">
              <p className="text-xs font-medium text-slate-500 uppercase tracking-wider px-1">
                Suggested questions
              </p>
              <div className="flex flex-wrap gap-2">
                {(Array.isArray(suggestedQuestions) ? suggestedQuestions : []).map((question) => (
                  <button
                    key={question.id}
                    type="button"
                    onClick={() => handleSuggestionClick(question)}
                    disabled={isLoading}
                    className="text-xs font-medium text-slate-700 hover:text-indigo-700 px-3 py-1.5 rounded-full bg-slate-50 hover:bg-indigo-50 border border-slate-200 hover:border-indigo-200 transition-all disabled:opacity-50 disabled:cursor-not-allowed text-left"
                  >
                    {question.text}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message, index) => (
            <ChatMessageBubble
              key={`${message.timestamp}-${index}`}
              message={message}
              isLoading={isLoading && index === messages.length - 1 && message.role === 'assistant'}
            />
          ))}

          {isLoading && messages.length > 0 && messages[messages.length - 1].role === 'user' && (
            <ChatMessageBubble
              message={{ role: 'assistant', content: '', timestamp: new Date().toISOString() }}
              isLoading={true}
            />
          )}

          <div ref={messagesEndRef} />
        </div>

        {error && (
          <div className="mx-4 mb-3 p-3 rounded-lg border border-rose-200 bg-rose-50">
            <div className="flex items-center gap-2 text-sm text-rose-700">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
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
          <form onSubmit={(e) => { e.preventDefault(); handleSend(); }} className="flex flex-col gap-2">
            <div className="relative">
              <textarea
                ref={textareaRef}
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask me anything about tasks..."
                disabled={isLoading || isSubmitting}
                rows={1}
                className="w-full min-h-[44px] max-h-32 px-4 py-2.5 pr-12 text-sm text-slate-900 bg-slate-50 border border-slate-200 rounded-xl placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 disabled:opacity-50 disabled:cursor-not-allowed resize-none"
                aria-label="Chat message input"
              />
              <button
                type="submit"
                disabled={!inputValue.trim() || isLoading || isSubmitting}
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
      </div>
    </div>
  );

  if (usePortal === false) {
    return panelContent;
  }

  return createPortal(panelContent, document.body);
}
