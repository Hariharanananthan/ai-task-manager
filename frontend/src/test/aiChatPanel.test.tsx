import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import * as api from '../api/client';
import { AIChatPanel } from '../components/AIChatPanel';

describe('AI Chatbot Frontend', () => {
  it('unwraps { success, questions } from /ai/suggested-questions/ in fetchSuggestedQuestions', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      status: 200,
      headers: new Headers({ 'content-type': 'application/json' }),
      json: async () => ({
        success: true,
        questions: [{ id: '1', text: 'How do I create a new task?', category: 'Tasks' }],
      }),
    } as Response);

    const questions = await api.fetchSuggestedQuestions();
    expect(questions).toEqual([
      { id: '1', text: 'How do I create a new task?', category: 'Tasks' },
    ]);
    fetchMock.mockRestore();
  });

  it('renders suggested questions without crashing and sends clicked suggestion', async () => {
    vi.spyOn(api, 'fetchSuggestedQuestions').mockResolvedValue([
      { id: '1', text: 'Show me overdue tasks', category: 'Tasks' },
    ]);
    const chatSpy = vi.spyOn(api, 'chatWithAI').mockResolvedValue({
      success: true,
      answer: 'You have 1 overdue task.',
    });

    render(<AIChatPanel isOpen onClose={vi.fn()} usePortal={false} />);

    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Show me overdue tasks' })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Show me overdue tasks' }));

    await waitFor(() => {
      expect(chatSpy).toHaveBeenCalledWith(
        expect.objectContaining({ message: 'Show me overdue tasks' })
      );
    });

    await waitFor(() => {
      expect(screen.getByText('You have 1 overdue task.')).toBeInTheDocument();
    });
  });

  it('sends typed message when pressing Enter', async () => {
    vi.spyOn(api, 'fetchSuggestedQuestions').mockResolvedValue([]);
    const chatSpy = vi.spyOn(api, 'chatWithAI').mockResolvedValue({
      success: true,
      answer: 'Here are your tasks.',
    });

    render(<AIChatPanel isOpen onClose={vi.fn()} usePortal={false} />);

    const input = screen.getByLabelText('Chat message input');
    fireEvent.change(input, { target: { value: 'List my tasks' } });
    fireEvent.keyDown(input, { key: 'Enter', shiftKey: false });

    await waitFor(() => {
      expect(chatSpy).toHaveBeenCalledWith(
        expect.objectContaining({ message: 'List my tasks' })
      );
    });

    await waitFor(() => {
      expect(screen.getByText('Here are your tasks.')).toBeInTheDocument();
    });
  });
});
