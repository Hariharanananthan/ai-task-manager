import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import * as api from '../api/client';
import { AssigneeBadge } from '../components/AssigneeBadge';
import { AuthProvider } from '../components/AuthProvider';
import { TaskFormModal } from '../components/TaskFormModal';
import { TaskDetailPage } from '../pages/TaskDetailPage';
import { TasksPage } from '../pages/TasksPage';
import type { Task, TeamMember } from '../types';

const sampleMembers: TeamMember[] = [
  {
    id: 1,
    full_name: 'Elena Rostova',
    email: 'elena.rostova@taskflow.io',
    role: 'Staff Backend Engineer',
    department: 'engineering',
    department_label: 'Engineering',
    availability: 'active',
    availability_label: 'Active',
    location: 'Berlin, Germany',
    bio: 'Leads API architecture.',
    joined_at: '2023-03-15',
    created_at: '2026-01-01T00:00:00Z',
  },
  {
    id: 2,
    full_name: 'Marcus Vance',
    email: 'marcus.vance@taskflow.io',
    role: 'Senior Product Designer',
    department: 'design',
    department_label: 'Design',
    availability: 'busy',
    availability_label: 'In Focus',
    location: 'Toronto, Canada',
    bio: 'Owns the design system.',
    joined_at: '2023-07-10',
    created_at: '2026-01-01T00:00:00Z',
  },
];

const assignedTask: Task = {
  id: 10,
  title: 'Implement OAuth refresh',
  description: 'Support seamless token rotation.',
  status: 'in_progress',
  status_label: 'In Progress',
  priority: 'high',
  priority_label: 'High',
  due_date: '2026-12-20',
  estimated_hours: '4.0',
  tags: 'backend, auth',
  tag_list: ['backend', 'auth'],
  assignee: 1,
  assignee_detail: {
    id: 1,
    full_name: 'Elena Rostova',
    email: 'elena.rostova@taskflow.io',
    role: 'Staff Backend Engineer',
    department: 'engineering',
    department_label: 'Engineering',
    availability: 'active',
    availability_label: 'Active',
  },
  is_overdue: false,
  created_at: '2026-12-01T10:00:00Z',
  updated_at: '2026-12-02T10:00:00Z',
};

const unassignedTask: Task = {
  ...assignedTask,
  id: 11,
  title: 'Audit WCAG badge contrast',
  assignee: null,
  assignee_detail: null,
};

describe('Task Assignment UI', () => {
  it('renders AssigneeBadge for assigned and unassigned tasks', () => {
    const { rerender } = render(<AssigneeBadge assignee={assignedTask.assignee_detail} showRole />);
    expect(screen.getByText('Elena Rostova')).toBeInTheDocument();
    expect(screen.getByText('· Staff Backend Engineer')).toBeInTheDocument();

    rerender(<AssigneeBadge assignee={null} />);
    expect(screen.getByText('Unassigned')).toBeInTheDocument();
  });

  it('submits assignee selection and shows server validation errors in TaskFormModal', async () => {
    const onSubmit = vi.fn().mockRejectedValueOnce(
      new api.ApiRequestError('Validation failed.', 400, {
        assignee: ['Selected team member does not exist.'],
      })
    );
    const onClose = vi.fn();

    render(
      <TaskFormModal
        isOpen
        initialTask={assignedTask}
        teamMembers={sampleMembers}
        onClose={onClose}
        onSubmit={onSubmit}
      />
    );

    const assigneeSelect = screen.getByLabelText('Assignee') as HTMLSelectElement;
    expect(assigneeSelect.value).toBe('1');

    fireEvent.change(assigneeSelect, { target: { value: '2' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save Changes' }));

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith(
        expect.objectContaining({
          title: 'Implement OAuth refresh',
          assignee: 2,
        })
      );
    });
    expect(screen.getByText('Selected team member does not exist.')).toBeInTheDocument();

    onSubmit.mockResolvedValueOnce(undefined);
    fireEvent.change(assigneeSelect, { target: { value: '' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save Changes' }));

    await waitFor(() => {
      expect(onSubmit).toHaveBeenLastCalledWith(expect.objectContaining({ assignee: null }));
    });
    expect(onClose).toHaveBeenCalled();
  });

  it('shows assignee and supports inline assignment changes in TasksPage', async () => {
    vi.spyOn(api, 'fetchTeamMembers').mockResolvedValue(sampleMembers);
    vi.spyOn(api, 'fetchTasks').mockResolvedValue([assignedTask, unassignedTask]);
    const updateSpy = vi.spyOn(api, 'updateTask').mockResolvedValue({
      ...unassignedTask,
      assignee: 2,
      assignee_detail: {
        id: 2,
        full_name: 'Marcus Vance',
        email: 'marcus.vance@taskflow.io',
        role: 'Senior Product Designer',
        department: 'design',
        department_label: 'Design',
        availability: 'busy',
        availability_label: 'In Focus',
      },
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <TasksPage />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Implement OAuth refresh')).toBeInTheDocument();
    });
    expect(screen.getByText('Audit WCAG badge contrast')).toBeInTheDocument();

    const assignSelect = screen.getByLabelText('Assign Audit WCAG badge contrast');
    fireEvent.change(assignSelect, { target: { value: '2' } });

    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith(11, { assignee: 2 });
    });
  });

  it('displays assignee and supports unassigning in TaskDetailPage', async () => {
    vi.spyOn(api, 'fetchTeamMembers').mockResolvedValue(sampleMembers);
    vi.spyOn(api, 'fetchTask').mockResolvedValue(assignedTask);
    const updateSpy = vi.spyOn(api, 'updateTask').mockResolvedValue({
      ...assignedTask,
      assignee: null,
      assignee_detail: null,
    });

    render(
      <MemoryRouter initialEntries={['/tasks/10']}>
        <AuthProvider>
          <Routes>
            <Route path="/tasks/:id" element={<TaskDetailPage />} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Implement OAuth refresh')).toBeInTheDocument();
    });

    expect(screen.getByText('· Staff Backend Engineer')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Unassign' }));

    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith(10, { assignee: null });
    });
    await waitFor(() => {
      expect(screen.queryByRole('button', { name: 'Unassign' })).not.toBeInTheDocument();
    });
  });
});
