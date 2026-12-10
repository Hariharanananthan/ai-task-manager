import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Clock,
  Layers,
  Plus,
  TrendingUp,
} from 'lucide-react';
import { createTask, fetchTaskStats, fetchTeamMembers } from '../api/client';
import { AssigneeBadge } from '../components/AssigneeBadge';
import { PriorityBadge } from '../components/PriorityBadge';
import { StatusBadge } from '../components/StatusBadge';
import { TaskFormModal } from '../components/TaskFormModal';
import { useAuth } from '../components/AuthProvider';
import type { TaskPayload, TaskStats, TeamMember } from '../types';
import {
  formatDate,
  PRIORITY_OPTIONS,
  PRIORITY_STYLES,
  STATUS_OPTIONS,
  STATUS_STYLES,
} from '../utils/taskStyles';

export function DashboardPage() {
  const { user, isAdmin, isEmployee } = useAuth();
  const [stats, setStats] = useState<TaskStats | null>(null);
  const [teamMembers, setTeamMembers] = useState<TeamMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [createOpen, setCreateOpen] = useState(false);

  const loadStats = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchTaskStats();
      setStats(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load dashboard statistics.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadStats();
    void fetchTeamMembers()
      .then(setTeamMembers)
      .catch(() => {
        setTeamMembers([]);
      });
  }, [loadStats]);

  const handleCreateTask = async (payload: TaskPayload) => {
    await createTask(payload);
    await loadStats();
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-8 w-56 animate-pulse rounded-lg bg-slate-200" />
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((item) => (
            <div key={item} className="h-28 animate-pulse rounded-2xl bg-white p-5 ring-1 ring-slate-200" />
          ))}
        </div>
        <div className="h-64 animate-pulse rounded-2xl bg-white ring-1 ring-slate-200" />
      </div>
    );
  }

  if (error || !stats) {
    return (
      <div className="rounded-2xl border border-rose-200 bg-rose-50 p-6 text-rose-800">
        <div className="flex items-center gap-2 font-semibold">
          <AlertCircle className="h-5 w-5" />
          Failed to load dashboard
        </div>
        <p className="mt-1 text-sm">{error || 'No statistics data returned.'}</p>
        <button
          type="button"
          onClick={() => void loadStats()}
          className="mt-4 rounded-lg bg-rose-600 px-4 py-2 text-sm font-medium text-white hover:bg-rose-700"
        >
          Retry
        </button>
      </div>
    );
  }

  const activeWorkCount = stats.by_status.in_progress + stats.by_status.in_review;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Dashboard</h1>
          <p className="mt-1 text-sm text-slate-500">
            Real-time overview of task velocity, priority balance, and upcoming deadlines.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Link
            to="/tasks"
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50"
          >
            View All Tasks
          </Link>
          {isAdmin && (
            <button
              type="button"
              onClick={() => setCreateOpen(true)}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700"
            >
              <Plus className="h-4 w-4" />
              New Task
            </button>
          )}
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-500">Total Tasks</span>
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
              <Layers className="h-5 w-5" />
            </div>
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900">{stats.total}</p>
          <p className="mt-1 text-xs text-slate-500">{stats.by_status.todo} waiting in To Do</p>
        </div>

        <div className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-500">Active Work</span>
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
              <Clock className="h-5 w-5" />
            </div>
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900">{activeWorkCount}</p>
          <p className="mt-1 text-xs text-slate-500">
            {stats.by_status.in_progress} in progress · {stats.by_status.in_review} in review
          </p>
        </div>

        <div className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-500">Completion Rate</span>
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
              <TrendingUp className="h-5 w-5" />
            </div>
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900">{stats.completion_rate}%</p>
          <p className="mt-1 text-xs text-slate-500">
            {stats.by_status.done} of {stats.total} completed
          </p>
        </div>

        <div className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-500">Attention Needed</span>
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-rose-50 text-rose-600">
              <AlertCircle className="h-5 w-5" />
            </div>
          </div>
          <p className="mt-3 text-3xl font-bold text-slate-900">{stats.overdue}</p>
          <p className="mt-1 text-xs text-slate-500">
            overdue · {stats.due_soon} due within 7 days
          </p>
        </div>
      </div>

      {/* Breakdowns */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Status Distribution */}
        <section className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">Tasks by Status</h2>
            <span className="text-xs font-medium text-slate-500">{stats.total} total</span>
          </div>
          <div className="mt-5 space-y-4">
            {STATUS_OPTIONS.map((opt) => {
              const count = stats.by_status[opt.value];
              const pct = stats.total > 0 ? Math.round((count / stats.total) * 100) : 0;
              return (
                <div key={opt.value}>
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium text-slate-700">{opt.label}</span>
                    <span className="text-slate-500">
                      {count} <span className="text-xs text-slate-400">({pct}%)</span>
                    </span>
                  </div>
                  <div className="mt-1.5 h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className={`h-full rounded-full transition-all ${STATUS_STYLES[opt.value].bar}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* Priority Distribution */}
        <section className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">Tasks by Priority</h2>
            <span className="text-xs font-medium text-slate-500">Workload severity</span>
          </div>
          <div className="mt-5 space-y-4">
            {PRIORITY_OPTIONS.map((opt) => {
              const count = stats.by_priority[opt.value];
              const pct = stats.total > 0 ? Math.round((count / stats.total) * 100) : 0;
              return (
                <div key={opt.value}>
                  <div className="flex items-center justify-between text-sm">
                    <div className="flex items-center gap-2">
                      <PriorityBadge priority={opt.value} label={opt.label} />
                    </div>
                    <span className="text-slate-500">
                      {count} <span className="text-xs text-slate-400">({pct}%)</span>
                    </span>
                  </div>
                  <div className="mt-1.5 h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className={`h-full rounded-full transition-all ${PRIORITY_STYLES[opt.value].bar}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </section>
      </div>

      {/* Recent Tasks */}
      <section className="rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
        <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
          <div>
            <h2 className="text-base font-semibold text-slate-900">Recently Updated Tasks</h2>
            <p className="text-xs text-slate-500">Latest activity across the task backlog</p>
          </div>
          <Link
            to="/tasks"
            className="inline-flex items-center gap-1 text-sm font-medium text-indigo-600 hover:text-indigo-700"
          >
            Open task board
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        {stats.recent_tasks.length === 0 ? (
          <div className="px-6 py-10 text-center text-sm text-slate-500">
            <CheckCircle2 className="mx-auto h-8 w-8 text-slate-300" />
            <p className="mt-2">No tasks yet. Create your first task to see activity here.</p>
          </div>
        ) : (
          <ul className="divide-y divide-slate-100">
            {stats.recent_tasks.map((task) => (
              <li
                key={task.id}
                className="flex flex-col gap-3 px-6 py-4 transition-colors hover:bg-slate-50/80 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="min-w-0">
                  <Link
                    to={`/tasks/${task.id}`}
                    className="block truncate text-sm font-semibold text-slate-900 hover:text-indigo-600"
                  >
                    {task.title}
                  </Link>
                  <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                    <AssigneeBadge assignee={task.assignee_detail} />
                    <span>Due: {formatDate(task.due_date)}</span>
                    {task.is_overdue && (
                      <span className="font-medium text-rose-600">Overdue</span>
                    )}
                    {task.estimated_hours && <span>· {task.estimated_hours}h est.</span>}
                  </div>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  <PriorityBadge priority={task.priority} label={task.priority_label} />
                  <StatusBadge status={task.status} label={task.status_label} />
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <TaskFormModal
        isOpen={createOpen}
        teamMembers={teamMembers}
        isEmployee={isEmployee}
        currentUserId={user?.id ?? null}
        onClose={() => setCreateOpen(false)}
        onSubmit={handleCreateTask}
      />
    </div>
  );
}
