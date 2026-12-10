import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Calendar,
  Clock,
  Edit3,
  Plus,
  Tag,
  Trash2,
  User,
  UserMinus,
} from 'lucide-react';
import { deleteTask, fetchTask, fetchTeamMembers, updateTask } from '../api/client';
import { AssigneeBadge } from '../components/AssigneeBadge';
import { ConfirmDeleteModal } from '../components/ConfirmDeleteModal';
import { PriorityBadge } from '../components/PriorityBadge';
import { StatusBadge } from '../components/StatusBadge';
import { TaskFormModal } from '../components/TaskFormModal';
import { useAuth } from '../components/AuthProvider';
import type { Task, TaskPayload, TaskStatus, TeamMember } from '../types';
import { formatDate, formatDateTime, STATUS_OPTIONS } from '../utils/taskStyles';

export function TaskDetailPage() {
  const { user, isAdmin, isEmployee } = useAuth();
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [task, setTask] = useState<Task | null>(null);
  const [teamMembers, setTeamMembers] = useState<TeamMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [updatingStatus, setUpdatingStatus] = useState(false);
  const [updatingAssignee, setUpdatingAssignee] = useState(false);

  const taskId = Number(id);

  const loadTask = useCallback(async () => {
    if (!Number.isInteger(taskId) || taskId <= 0) {
      setError('Invalid task identifier.');
      setLoading(false);
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const data = await fetchTask(taskId);
      setTask(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load task details.');
    } finally {
      setLoading(false);
    }
  }, [taskId]);

  useEffect(() => {
    void loadTask();
  }, [loadTask]);

  useEffect(() => {
    void fetchTeamMembers()
      .then(setTeamMembers)
      .catch(() => {
        setTeamMembers([]);
      });
  }, []);

  const canEditTask = () => {
    if (isAdmin) return true;
    if (!task) return false;
    return task.assignee === user?.id;
  };

  const handleEditSubmit = async (payload: TaskPayload) => {
    if (!task) return;
    const updated = await updateTask(task.id, payload);
    setTask(updated);
  };

  const handleStatusChange = async (nextStatus: TaskStatus) => {
    if (!task || task.status === nextStatus) return;
    setUpdatingStatus(true);
    try {
      const updated = await updateTask(task.id, { status: nextStatus });
      setTask(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update task status.');
    } finally {
      setUpdatingStatus(false);
    }
  };

  const handleAssigneeChange = async (nextValue: string) => {
    if (!task || isEmployee) return;
    const nextAssignee = nextValue ? Number(nextValue) : null;
    if (task.assignee === nextAssignee) return;
    setUpdatingAssignee(true);
    setError(null);
    try {
      const updated = await updateTask(task.id, { assignee: nextAssignee });
      setTask(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update task assignee.');
    } finally {
      setUpdatingAssignee(false);
    }
  };

  const handleDeleteConfirm = async () => {
    if (!task) return;
    setDeleting(true);
    try {
      await deleteTask(task.id);
      navigate('/tasks', { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete task.');
      setDeleting(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-4">
        <div className="h-6 w-32 animate-pulse rounded-md bg-slate-200" />
        <div className="h-72 animate-pulse rounded-2xl bg-white ring-1 ring-slate-200" />
      </div>
    );
  }

  if (error || !task) {
    return (
      <div className="space-y-4">
        <Link
          to="/tasks"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Tasks
        </Link>
        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-6 text-rose-800">
          <div className="flex items-center gap-2 font-semibold">
            <AlertCircle className="h-5 w-5" />
            Task unavailable
          </div>
          <p className="mt-1 text-sm">{error || 'The requested task could not be found.'}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Breadcrumb */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <Link
          to="/tasks"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-indigo-600"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Tasks
        </Link>

        <div className="flex items-center gap-2.5">
          <Link
            to="/tasks"
            className="inline-flex items-center gap-1 text-sm font-medium text-indigo-600 hover:text-indigo-700"
          >
            View All Tasks
            <ArrowRight className="h-4 w-4" />
          </Link>
          {isAdmin && (
            <button
              type="button"
              onClick={() => navigate('/tasks')}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-3.5 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700"
            >
              <Plus className="h-4 w-4" />
              New Task
            </button>
          )}
          {canEditTask() && (
            <>
              <button
                type="button"
                onClick={() => setEditOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                <Edit3 className="h-4 w-4" />
                Edit Task
              </button>
              <button
                type="button"
                onClick={() => setDeleteOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-white px-3.5 py-2 text-sm font-medium text-rose-600 hover:bg-rose-50"
              >
                <Trash2 className="h-4 w-4" />
                Delete
              </button>
            </>
          )}
        </div>
      </div>

      {/* Main Details Card */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <section className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Task #{task.id}
              </span>
              <StatusBadge status={task.status} label={task.status_label} />
              <PriorityBadge priority={task.priority} label={task.priority_label} />
              {task.is_overdue && (
                <span className="rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-semibold text-rose-700 ring-1 ring-inset ring-rose-200">
                  Overdue
                </span>
              )}
            </div>

            <h1 className="mt-3 text-2xl font-bold tracking-tight text-slate-900">{task.title}</h1>

            <div className="mt-6 border-t border-slate-100 pt-5">
              <h2 className="text-sm font-semibold text-slate-900">Description</h2>
              {task.description ? (
                <p className="mt-2 whitespace-pre-line text-sm leading-relaxed text-slate-600">
                  {task.description}
                </p>
              ) : (
                <p className="mt-2 text-sm italic text-slate-400">
                  No description provided for this task.
                </p>
              )}
            </div>

            <div className="mt-6 border-t border-slate-100 pt-5">
              <h2 className="text-sm font-semibold text-slate-900">Quick Status Update</h2>
              <div className="mt-3 flex flex-wrap gap-2">
                {STATUS_OPTIONS.map((opt) => {
                  const active = task.status === opt.value;
                  return (
                    <button
                      key={opt.value}
                      type="button"
                      disabled={updatingStatus || active}
                      onClick={() => void handleStatusChange(opt.value)}
                      className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
                        active
                          ? 'bg-indigo-600 text-white shadow-sm'
                          : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 disabled:opacity-50'
                      }`}
                    >
                      {opt.label}
                    </button>
                  );
                })}
              </div>
            </div>
          </section>
        </div>

        {/* Metadata Sidebar */}
        <aside className="space-y-4">
          <section className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 space-y-4">
            <h2 className="text-sm font-semibold text-slate-900">Task Metadata</h2>

            <dl className="space-y-3.5 text-sm">
              <div className="border-b border-slate-100 pb-3.5">
                <dt className="flex items-center justify-between gap-2 text-slate-500">
                  <span className="flex items-center gap-1.5">
                    <User className="h-4 w-4" />
                    Assignee
                  </span>
                  {task.assignee !== null && (
                    <button
                      type="button"
                      disabled={updatingAssignee || isEmployee}
                      onClick={() => void handleAssigneeChange('')}
                      className="inline-flex items-center gap-1 text-xs font-medium text-rose-600 hover:text-rose-700 disabled:opacity-50"
                    >
                      <UserMinus className="h-3.5 w-3.5" />
                      Unassign
                    </button>
                  )}
                </dt>
                <dd className="mt-2 space-y-2.5">
                  <AssigneeBadge assignee={task.assignee_detail} showRole />
                  <select
                    value={task.assignee ? String(task.assignee) : ''}
                    disabled={
                      updatingAssignee ||
                      teamMembers.length === 0 ||
                      isEmployee
                    }
                    onChange={(e) => void handleAssigneeChange(e.target.value)}
                    aria-label="Assign team member"
                    className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-indigo-500 focus:outline-none disabled:opacity-50"
                  >
                    <option value="">Unassigned</option>
                    {teamMembers.map((member) => (
                      <option key={member.id} value={String(member.id)}>
                        {member.full_name} — {member.role}
                      </option>
                    ))}
                  </select>
                </dd>
              </div>

              <div className="flex items-center justify-between gap-2">
                <dt className="flex items-center gap-1.5 text-slate-500">
                  <Calendar className="h-4 w-4" />
                  Due Date
                </dt>
                <dd className={`font-medium ${task.is_overdue ? 'text-rose-600' : 'text-slate-900'}`}>
                  {formatDate(task.due_date)}
                </dd>
              </div>

              <div className="flex items-center justify-between gap-2">
                <dt className="flex items-center gap-1.5 text-slate-500">
                  <Clock className="h-4 w-4" />
                  Estimated Effort
                </dt>
                <dd className="font-medium text-slate-900">
                  {task.estimated_hours ? `${task.estimated_hours} hours` : 'Not estimated'}
                </dd>
              </div>

              <div className="border-t border-slate-100 pt-3">
                <dt className="flex items-center gap-1.5 text-slate-500">
                  <Tag className="h-4 w-4" />
                  Tags
                </dt>
                <dd className="mt-2">
                  {task.tag_list.length > 0 ? (
                    <div className="flex flex-wrap gap-1.5">
                      {task.tag_list.map((tag) => (
                        <span
                          key={tag}
                          className="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-700"
                        >
                          #{tag}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <span className="text-xs text-slate-400">No tags</span>
                  )}
                </dd>
              </div>

              <div className="border-t border-slate-100 pt-3 space-y-2 text-xs text-slate-500">
                <div className="flex justify-between">
                  <span>Created</span>
                  <span className="font-medium text-slate-700">{formatDateTime(task.created_at)}</span>
                </div>
                <div className="flex justify-between">
                  <span>Last Updated</span>
                  <span className="font-medium text-slate-700">{formatDateTime(task.updated_at)}</span>
                </div>
              </div>
            </dl>
          </section>
        </aside>
      </div>

      <TaskFormModal
        isOpen={editOpen}
        initialTask={task}
        teamMembers={teamMembers}
        isEmployee={isEmployee}
        currentUserId={user?.id ?? null}
        onClose={() => setEditOpen(false)}
        onSubmit={handleEditSubmit}
      />

      <ConfirmDeleteModal
        isOpen={deleteOpen}
        taskTitle={task.title}
        deleting={deleting}
        onCancel={() => setDeleteOpen(false)}
        onConfirm={() => void handleDeleteConfirm()}
      />
    </div>
  );
}
