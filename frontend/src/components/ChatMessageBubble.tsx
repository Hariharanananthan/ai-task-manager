import { Bot, User } from 'lucide-react';
import { formatMessageContent } from '../utils/sanitize';
import type { ChatMessage } from '../types';

interface ChatMessageBubbleProps {
  message: ChatMessage;
  isLoading?: boolean;
}

function formatTime(date: Date): string {
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

export function ChatMessageBubble({ message, isLoading }: ChatMessageBubbleProps) {
  const isUser = message.role === 'user';
  const time = formatTime(new Date(message.timestamp));

  if (isLoading) {
    return (
      <div className="flex items-start gap-2.5 animate-pulse" role="status" aria-live="polite">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-indigo-600">
          <Bot className="h-4 w-4" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="rounded-2xl bg-slate-100 px-4 py-3">
            <div className="flex gap-1">
              <div className="h-4 w-8 rounded bg-slate-200 animate-pulse" />
              <div className="h-4 w-12 rounded bg-slate-200 animate-pulse" style={{ animationDelay: '0.1s' }} />
              <div className="h-4 w-6 rounded bg-slate-200 animate-pulse" style={{ animationDelay: '0.2s' }} />
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className={`flex gap-2.5 ${isUser ? 'flex-row-reverse' : ''}`}>
      {!isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-indigo-600">
          <Bot className="h-4 w-4" />
        </div>
      )}
      <div className={`flex-1 min-w-0 ${isUser ? 'text-right' : ''}`}>
        <div
          className={`inline-block max-w-[80%] rounded-2xl px-4 py-2.5 ${
            isUser
              ? 'bg-indigo-600 text-white rounded-tr-md'
              : 'bg-slate-100 text-slate-900 rounded-tl-md'
          }`}
          dangerouslySetInnerHTML={{ __html: formatMessageContent(message.content) }}
        />
        <p className={`mt-1 text-[10px] text-slate-400 ${isUser ? 'text-right' : ''}`}>
          {time}
        </p>
      </div>
      {isUser && (
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-600">
          <User className="h-4 w-4" />
        </div>
      )}
    </div>
  );
}