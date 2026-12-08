import { User } from 'lucide-react';
import type { TaskAssigneeSummary } from '../types';

interface AssigneeBadgeProps {
  assignee: TaskAssigneeSummary | null;
  showRole?: boolean;
}

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/);
  if (parts.length === 0) return '?';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function AssigneeBadge({ assignee, showRole = false }: AssigneeBadgeProps) {
  if (!assignee) {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-500 ring-1 ring-inset ring-slate-200">
        <User className="h-3 w-3 text-slate-400" />
        Unassigned
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-2 rounded-full bg-indigo-50/80 py-0.5 pl-1 pr-2.5 text-xs font-medium text-indigo-800 ring-1 ring-inset ring-indigo-200/80">
      <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-indigo-600 text-[10px] font-bold text-white">
        {getInitials(assignee.full_name)}
      </span>
      <span className="truncate">
        {assignee.full_name}
        {showRole && assignee.role ? (
          <span className="ml-1 font-normal text-indigo-600">· {assignee.role}</span>
        ) : null}
      </span>
    </span>
  );
}
