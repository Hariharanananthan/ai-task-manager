import type { AvailabilityStatus, Department, TaskPriority, TaskStatus } from '../types';

export const STATUS_OPTIONS: { value: TaskStatus; label: string }[] = [
  { value: 'todo', label: 'To Do' },
  { value: 'in_progress', label: 'In Progress' },
  { value: 'in_review', label: 'In Review' },
  { value: 'done', label: 'Done' },
];

export const PRIORITY_OPTIONS: { value: TaskPriority; label: string }[] = [
  { value: 'low', label: 'Low' },
  { value: 'medium', label: 'Medium' },
  { value: 'high', label: 'High' },
  { value: 'urgent', label: 'Urgent' },
];

export const DEPARTMENT_OPTIONS: { value: Department; label: string }[] = [
  { value: 'engineering', label: 'Engineering' },
  { value: 'design', label: 'Design' },
  { value: 'product', label: 'Product' },
  { value: 'qa', label: 'QA & Testing' },
  { value: 'operations', label: 'Operations' },
];

export const STATUS_STYLES: Record<
  TaskStatus,
  { badge: string; dot: string; bar: string; label: string }
> = {
  todo: {
    badge: 'bg-slate-100 text-slate-700 ring-slate-200',
    dot: 'bg-slate-400',
    bar: 'bg-slate-500',
    label: 'To Do',
  },
  in_progress: {
    badge: 'bg-blue-50 text-blue-700 ring-blue-200',
    dot: 'bg-blue-500',
    bar: 'bg-blue-600',
    label: 'In Progress',
  },
  in_review: {
    badge: 'bg-amber-50 text-amber-800 ring-amber-200',
    dot: 'bg-amber-500',
    bar: 'bg-amber-500',
    label: 'In Review',
  },
  done: {
    badge: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
    dot: 'bg-emerald-500',
    bar: 'bg-emerald-600',
    label: 'Done',
  },
};

export const PRIORITY_STYLES: Record<
  TaskPriority,
  { badge: string; bar: string; label: string }
> = {
  low: {
    badge: 'bg-slate-100 text-slate-600 ring-slate-200',
    bar: 'bg-slate-400',
    label: 'Low',
  },
  medium: {
    badge: 'bg-sky-50 text-sky-700 ring-sky-200',
    bar: 'bg-sky-500',
    label: 'Medium',
  },
  high: {
    badge: 'bg-orange-50 text-orange-700 ring-orange-200',
    bar: 'bg-orange-500',
    label: 'High',
  },
  urgent: {
    badge: 'bg-rose-50 text-rose-700 ring-rose-200',
    bar: 'bg-rose-600',
    label: 'Urgent',
  },
};

export const DEPARTMENT_STYLES: Record<Department, string> = {
  engineering: 'bg-indigo-50 text-indigo-700 ring-indigo-200',
  design: 'bg-fuchsia-50 text-fuchsia-700 ring-fuchsia-200',
  product: 'bg-cyan-50 text-cyan-700 ring-cyan-200',
  qa: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  operations: 'bg-amber-50 text-amber-800 ring-amber-200',
};

export const AVAILABILITY_STYLES: Record<
  AvailabilityStatus,
  { badge: string; dot: string; label: string }
> = {
  active: {
    badge: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
    dot: 'bg-emerald-500',
    label: 'Active',
  },
  busy: {
    badge: 'bg-amber-50 text-amber-800 ring-amber-200',
    dot: 'bg-amber-500',
    label: 'In Focus',
  },
  away: {
    badge: 'bg-slate-100 text-slate-600 ring-slate-200',
    dot: 'bg-slate-400',
    label: 'Away',
  },
};

export function formatDate(value: string | null): string {
  if (!value) return 'No due date';
  const [year, month, day] = value.split('-').map(Number);
  if (year && month && day && value.length === 10) {
    const localDate = new Date(year, month - 1, day);
    return localDate.toLocaleDateString(undefined, {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    });
  }
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

export function formatDateTime(value: string): string {
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}
