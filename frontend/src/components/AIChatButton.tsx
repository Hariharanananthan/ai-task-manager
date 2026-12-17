import { Bot, X } from 'lucide-react';

interface AIChatButtonProps {
  isOpen: boolean;
  onToggle: () => void;
}

export function AIChatButton({ isOpen, onToggle }: AIChatButtonProps) {
  return (
    <button
      type="button"
      onClick={onToggle}
      className={`fixed bottom-4 right-4 z-40 lg:bottom-6 lg:right-6 flex h-14 w-14 items-center justify-center rounded-full bg-indigo-600 text-white shadow-xl transition-all duration-200 hover:bg-indigo-700 hover:shadow-2xl focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 ${isOpen ? 'rotate-45' : ''}`}
      aria-label={isOpen ? 'Close AI Assistant' : 'Open AI Assistant'}
      aria-expanded={isOpen}
    >
      {isOpen ? <X className="h-6 w-6" /> : <Bot className="h-6 w-6" />}
      <span className="sr-only">{isOpen ? 'Close AI Assistant' : 'Open AI Assistant'}</span>
    </button>
  );
}