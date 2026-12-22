import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as api from '../api/client';
import { AIChatPanel } from '../components/AIChatPanel';

describe('AI Chatbot Frontend & Persistent Conversations', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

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

  it('renders suggested questions and sends clicked suggestion', async () => {
    vi.spyOn(api, 'fetchSuggestedQuestions').mockResolvedValue([
      { id: '1', text: 'Show me overdue tasks', category: 'Tasks' },
    ]);
    const chatSpy = vi.spyOn(api, 'chatWithAI').mockResolvedValue({
      success: true,
      conversation_id: 'conv-101',
      conversation_title: 'Show me overdue tasks',
      answer: 'You have 1 overdue task.',
    });

    render(<AIChatPanel isOpen onClose={vi.fn()} usePortal={false} userId={1} />);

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
    expect(api.getActiveConversationId(1)).toBe('conv-101');
  });

  it('maintains conversation_id across follow-up turns and handles Enter key', async () => {
    vi.spyOn(api, 'fetchSuggestedQuestions').mockResolvedValue([]);
    const chatSpy = vi
      .spyOn(api, 'chatWithAI')
      .mockResolvedValueOnce({
        success: true,
        conversation_id: 'conv-python',
        conversation_title: 'Do you know Python?',
        answer: 'Yes, I am familiar with Python.',
      })
      .mockResolvedValueOnce({
        success: true,
        conversation_id: 'conv-python',
        conversation_title: 'Do you know Python?',
        answer: 'You can learn Python at docs.python.org.',
      });

    render(<AIChatPanel isOpen onClose={vi.fn()} usePortal={false} userId={1} />);

    const input = screen.getByLabelText('Chat message input');
    fireEvent.change(input, { target: { value: 'Do you know Python?' } });
    fireEvent.keyDown(input, { key: 'Enter', shiftKey: false });

    await waitFor(() => {
      expect(screen.getByText('Yes, I am familiar with Python.')).toBeInTheDocument();
    });

    fireEvent.change(input, { target: { value: 'Where can I learn that?' } });
    fireEvent.keyDown(input, { key: 'Enter', shiftKey: false });

    await waitFor(() => {
      expect(chatSpy).toHaveBeenLastCalledWith({
        message: 'Where can I learn that?',
        conversation_id: 'conv-python',
      });
    });

    await waitFor(() => {
      expect(screen.getByText('You can learn Python at docs.python.org.')).toBeInTheDocument();
    });
  });

  it('restores conversation history after page refresh', async () => {
    api.setActiveConversationId('conv-restored', 1);
    const detailSpy = vi.spyOn(api, 'fetchConversationDetail').mockResolvedValue({
      success: true,
      conversation: {
        id: 'conv-restored',
        title: 'Pending tasks check',
        created_at: '2026-12-17T10:00:00Z',
        updated_at: '2026-12-17T10:02:00Z',
      },
      count: 2,
      next: null,
      previous: null,
      results: [
        {
          id: 1,
          role: 'user',
          content: 'What are my pending tasks?',
          created_at: '2026-12-17T10:00:00Z',
        },
        {
          id: 2,
          role: 'assistant',
          content: 'You have 2 pending tasks.',
          created_at: '2026-12-17T10:00:05Z',
        },
      ],
    });

    render(<AIChatPanel isOpen onClose={vi.fn()} usePortal={false} userId={1} />);

    await waitFor(() => {
      expect(detailSpy).toHaveBeenCalledWith('conv-restored');
    });
    expect(screen.getByText('Pending tasks check')).toBeInTheDocument();
    expect(screen.getByText('What are my pending tasks?')).toBeInTheDocument();
    expect(screen.getByText('You have 2 pending tasks.')).toBeInTheDocument();
  });

  it('supports viewing history, deleting a conversation, and starting a new chat', async () => {
    api.setActiveConversationId('conv-1', 1);
    vi.spyOn(api, 'fetchSuggestedQuestions').mockResolvedValue([]);
    vi.spyOn(api, 'fetchConversationDetail').mockResolvedValue({
      success: true,
      conversation: {
        id: 'conv-1',
        title: 'Old Chat',
        created_at: '2026-12-17T10:00:00Z',
        updated_at: '2026-12-17T10:01:00Z',
      },
      count: 2,
      next: null,
      previous: null,
      results: [
        { id: 1, role: 'user', content: 'Old Q', created_at: '2026-12-17T10:00:00Z' },
        { id: 2, role: 'assistant', content: 'Old A', created_at: '2026-12-17T10:01:00Z' },
      ],
    });
    vi.spyOn(api, 'fetchConversations').mockResolvedValue({
      success: true,
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id: 'conv-1',
          title: 'Old Chat',
          message_count: 2,
          created_at: '2026-12-17T10:00:00Z',
          updated_at: '2026-12-17T10:01:00Z',
        },
      ],
    });
    const deleteSpy = vi.spyOn(api, 'deleteConversation').mockResolvedValue(undefined);

    render(<AIChatPanel isOpen onClose={vi.fn()} usePortal={false} userId={1} />);

    await waitFor(() => {
      expect(screen.getByText('Old Q')).toBeInTheDocument();
    });

    // Open history drawer
    fireEvent.click(screen.getByRole('button', { name: 'Conversation history' }));

    await waitFor(() => {
      expect(screen.getByText('Old Chat')).toBeInTheDocument();
    });

    // Delete active conversation
    fireEvent.click(screen.getByRole('button', { name: 'Delete conversation Old Chat' }));

    await waitFor(() => {
      expect(deleteSpy).toHaveBeenCalledWith('conv-1');
    });
    expect(api.getActiveConversationId(1)).toBeNull();
    expect(screen.getByText('No previous conversations yet')).toBeInTheDocument();

    // Start new chat
    fireEvent.click(screen.getByRole('button', { name: 'Start New Chat' }));
    expect(screen.getByLabelText('Chat message input')).toBeInTheDocument();
  });

  it('clears stored conversation IDs on logout', async () => {
    api.setActiveConversationId('conv-abc', 7);
    expect(api.getActiveConversationId(7)).toBe('conv-abc');

    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      status: 200,
      headers: new Headers({ 'content-type': 'application/json' }),
      json: async () => ({ message: 'Logged out' }),
    } as Response);

    await api.logout();
    expect(api.getActiveConversationId(7)).toBeNull();
  });

  it('rolls back unsent user message in UI if chat request fails', async () => {
    vi.spyOn(api, 'fetchSuggestedQuestions').mockResolvedValue([]);
    vi.spyOn(api, 'chatWithAI').mockRejectedValue(
      new api.ApiRequestError('Request timed out.', 504)
    );

    render(<AIChatPanel isOpen onClose={vi.fn()} usePortal={false} userId={1} />);

    const input = screen.getByLabelText('Chat message input') as HTMLTextAreaElement;
    fireEvent.change(input, { target: { value: 'Trigger timeout' } });
    fireEvent.keyDown(input, { key: 'Enter', shiftKey: false });

    await waitFor(() => {
      expect(screen.getByText('Server error. Please try again later.')).toBeInTheDocument();
    });
    expect(input.value).toBe('Trigger timeout');
    expect(screen.getAllByText('Trigger timeout')).toHaveLength(1);
  });
});
