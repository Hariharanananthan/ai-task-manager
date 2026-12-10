import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  Calendar,
  Clock,
  Edit3,
  ExternalLink,
  Plus,
  Search,
  Trash2,
} from 'lucide-react';
import { createTask, deleteTask, fetchTasks, fetchTeamMembers, updateTask } from '../api/client';
import { AssigneeBadge } from '../components/AssigneeBadge';
import { ConfirmDeleteModal } from '../components/ConfirmDeleteModal';
import { PriorityBadge } from '../components/PriorityBadge';
import { TaskFormModal } from '../components/TaskFormModal';
import { useAuth } from '../components/AuthProvider';
import type { Task, TaskPayload, TaskPriority, TaskStatus, TeamMember } from '../types';
import { formatDate, PRIORITY_OPTIONS, STATUS_OPTIONS } from '../utils/taskStyles';

export function TasksPage() {
  const { user, isAdmin, isEmployee } = useAuth();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [teamMembers, setTeamMembers] = useState<TeamMember[]>([]);
  const [teamWarning, setTeamWarning] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<TaskStatus | ''>('');
  const [priorityFilter, setPriorityFilter] = useState<TaskPriority | ''>('');
  const [assigneeFilter, setAssigneeFilter] = useState('');
  const [ordering, setOrdering] = useState('-created_at');

  const [modalOpen, setModalOpen] = useState(false);
  const [editingTask, setEditingTask] = useState<Task | null>(null);
  const [deletingTask, setDeletingTask] = useState<Task | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [updatingStatusId, setUpdatingStatusId] = useState<number | null>(null);
  const [updatingAssigneeId, setUpdatingAssigneeId] = useState<number | null>(null);

  const loadTasks = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchTasks({
        status: statusFilter,
        priority: priorityFilter,
        assignee: assigneeFilter,
        search,
        ordering,
      });
      setTasks(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to fetch tasks.');
    } finally {
      setLoading(false);
    }
  }, [statusFilter, priorityFilter, assigneeFilter, search, ordering]);

  useEffect(() => {
    void fetchTeamMembers()
      .then((members) => {
        setTeamMembers(members);
        setTeamWarning(null);
      })
      .catch((err) => {
        setTeamWarning(
          err instanceof Error ? err.message : 'Unable to load team members for assignment.'
        );
      });
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadTasks();
    }, 150);
    return () => window.clearTimeout(timer);
  }, [loadTasks]);

  const handleOpenCreate = () => {
    setEditingTask(null);
    setModalOpen(true);
  };

  const handleOpenEdit = (task: Task) => {
    setEditingTask(task);
    setModalOpen(true);
  };

  const handleSaveTask = async (payload: TaskPayload) => {
    if (editingTask) {
      await updateTask(editingTask.id, payload);
    } else {
      await createTask(payload);
    }
    await loadTasks();
  };

  const handleQuickStatusChange = async (task: Task, nextStatus: TaskStatus) => {
    setUpdatingStatusId(task.id);
    try {
      const updated = await updateTask(task.id, { status: nextStatus });
      setTasks((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update task status.');
    } finally {
      setUpdatingStatusId(null);
    }
  };

  const handleQuickAssigneeChange = async (task: Task, nextValue: string) => {
    if (isEmployee) return;
    setUpdatingAssigneeId(task.id);
    setError(null);
    try {
      const nextAssignee = nextValue ? Number(nextValue) : null;
      const updated = await updateTask(task.id, { assignee: nextAssignee });
      if (assigneeFilter && assigneeFilter !== nextValue) {
        await loadTasks();
      } else {
        setTasks((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update task assignee.');
    } finally {
      setUpdatingAssigneeId(null);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deletingTask) return;
    setIsDeleting(true);
    try {
      await deleteTask(deletingTask.id);
      setDeletingTask(null);
      await loadTasks();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete task.');
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Tasks</h1>
          <p className="mt-1 text-sm text-slate-500">
            {isEmployee ? 'View and update your assigned tasks.' : 'Create, filter, prioritize, and track tasks across your delivery workflow.'}
          </p>
        </div>
        {isAdmin && (
          <button
            type="button"
            onClick={handleOpenCreate}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700"
          >
            <Plus className="h-4 w-4" />
            New Task
          </button>
        )}
      </div>

      {/* Filters Bar */}
      <div className="rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200 space-y-4">
        {/* Status Pills */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setStatusFilter('')}
            className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors ${
              statusFilter === ''
                ? 'bg-indigo-600 text-white'
                : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            All Statuses
          </button>
          {STATUS_OPTIONS.map((opt) => (
            <button
              key={opt.value}
              type="button"
              onClick={() => setStatusFilter(opt.value)}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                statusFilter === opt.value
                  ? 'bg-indigo-600 text-white'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>

        {/* Search, Priority, Assignee, Sort */}
        <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
          <div className="relative md:col-span-4">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by title, description, or tag..."
              className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>

          <div className="md:col-span-2">
            <select
              value={priorityFilter}
              onChange={(e) => setPriorityFilter(e.target.value as TaskPriority | '')}
              aria-label="Filter by priority"
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            >
              <option value="">All Priorities</option>
              {PRIORITY_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-3">
            <select
              value={assigneeFilter}
              onChange={(e) => setAssigneeFilter(e.target.value)}
              aria-label="Filter by assignee"
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            >
              <option value="">All Assignees</option>
              <option value="unassigned">Unassigned</option>
              {teamMembers.map((member) => (
                <option key={member.id} value={String(member.id)}>
                  {member.full_name}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-3">
            <select
              value={ordering}
              onChange={(e) => setOrdering(e.target.value)}
              aria-label="Sort tasks"
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            >
              <option value="-created_at">Newest First</option>
              <option value="created_at">Oldest First</option>
              <option value="-priority">Highest Priority</option>
              <option value="due_date">Earliest Due Date</option>
              <option value="title">Title (A–Z)</option>
            </select>
          </div>
        </div>
      </div>

      {/* Team Warning Banner */}
      {teamWarning && (
        <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-800">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{teamWarning}</span>
        </div>
      )}

      {/* Error Banner */}
      {error && (
        <div className="flex items-center justify-between rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={() => void loadTasks()}
            className="font-semibold underline hover:text-rose-800"
          >
            Retry
          </button>
        </div>
      )}

      {/* Tasks List */}
      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3, 4].map((item) => (
            <div key={item} className="h-24 animate-pulse rounded-2xl bg-white ring-1 ring-slate-200" />
          ))}
        </div>
      ) : tasks.length === 0 ? (
        <div className="rounded-2xl bg-white px-6 py-14 text-center shadow-sm ring-1 ring-slate-200">
          <p className="text-base font-semibold text-slate-900">No matching tasks found</p>
          <p className="mt-1 text-sm text-slate-500">
            Try clearing your filters or create a new task to get started.
          </p>
          {isAdmin && (
            <button
              type="button"
              onClick={handleOpenCreate}
              className="mt-4 inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
            >
              <Plus className="h-4 w-4" />
              Create Task
            </button>
          )}
        </div>
      ) : (
        <div className="space-y-3">
          {tasks.map((task) => (
            <article
              key={task.id}
              className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 transition-shadow hover:shadow-sm"
            >
              <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <Link
                      to={`/tasks/${task.id}`}
                      className="text-base font-semibold text-slate-900 hover:text-indigo-600"
                    >
                      {task.title}
                    </Link>
                    <PriorityBadge priority={task.priority} label={task.priority_label} />
                    {task.is_overdue && (
                      <span className="rounded-full bg-rose-50 px-2 py-0.5 text-[11px] font-semibold text-rose-700 ring-1 ring-inset ring-rose-200">
                        Overdue
                      </span>
                    )}
                  </div>

                  {task.description && (
                    <p className="mt-1.5 line-clamp-2 text-sm text-slate-600">{task.description}</p>
                  )}

                  <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-slate-500">
                    <AssigneeBadge assignee={task.assignee_detail} />
                    <span className="inline-flex items-center gap-1">
                      <Calendar className="h-3.5 w-3.5" />
                      {formatDate(task.due_date)}
                    </span>
                    {task.estimated_hours && (
                      <span className="inline-flex items-center gap-1">
                        <Clock className="h-3.5 w-3.5" />
                        {task.estimated_hours} hrs
                      </span>
                    )}
                    {task.tag_list.length > 0 && (
                      <div className="flex flex-wrap gap-1.5">
                        {task.tag_list.map((tag) => (
                          <span
                            key={tag}
                            className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600"
                          >
                            #{tag}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                {/* Controls */}
                <div className="flex flex-wrap items-center gap-2.5 lg:shrink-0">
                  <select
                    value={task.assignee ? String(task.assignee) : ''}
                    disabled={
                      updatingAssigneeId === task.id ||
                      teamMembers.length === 0 ||
                      isEmployee
                    }
                    onChange={(e) => void handleQuickAssigneeChange(task, e.target.value)}
                    aria-label={`Assign ${task.title}`}
                    className="max-w-[170px] rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-indigo-500 focus:outline-none disabled:opacity-50"
                  >
                    <option value="">Unassigned</option>
                    {teamMembers.map((member) => (
                      <option key={member.id} value={String(member.id)}>
                        {member.full_name}
                      </option>
                    ))}
                  </select>

                  <select
                    value={task.status}
                    disabled={updatingStatusId === task.id}
                    onChange={(e) =>
                      void handleQuickStatusChange(task, e.target.value as TaskStatus)
                    }
                    aria-label={`Change status for ${task.title}`}
                    className="rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-indigo-500 focus:outline-none disabled:opacity-50"
                  >
                    {STATUS_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>

                  <Link
                    to={`/tasks/${task.id}`}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                    title="View task details"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                    Details
                  </Link>

                  <button
                    type="button"
                    onClick={() => handleOpenEdit(task)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                    title="Edit task"
                  >
                    <Edit3 className="h-3.5 w-3.5" />
                    Edit
                  </button>

                  <button
                    type="button"
                    onClick={() => setDeletingTask(task)}
                    className="inline-flex items-center gap-1 rounded-lg border border-rose-200 px-2.5 py-1.5 text-xs font-medium text-rose-600 hover:bg-rose-50"
                    title="Delete task"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      <TaskFormModal
        isOpen={modalOpen}
        initialTask={editingTask}
        teamMembers={teamMembers}
        isEmployee={isEmployee}
        currentUserId={user?.id ?? null}
        onClose={() => setModalOpen(false)}
        onSubmit={handleSaveTask}
      />

      <ConfirmDeleteModal
        isOpen={Boolean(deletingTask)}
        taskTitle={deletingTask?.title ?? ''}
        deleting={isDeleting}
        onCancel={() => setDeletingTask(null)}
        onConfirm={() => void handleConfirmDelete()}
      />
    </div>
  );
}
