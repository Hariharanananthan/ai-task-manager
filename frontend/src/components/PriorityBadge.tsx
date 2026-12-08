import type { TaskPriority } from '../types';
import { PRIORITY_STYLES } from '../utils/taskStyles';

interface PriorityBadgeProps {
  priority: TaskPriority;
  label?: string;
}

export function PriorityBadge({ priority, label }: PriorityBadgeProps) {
  const style = PRIORITY_STYLES[priority];
  return (
    <span
      className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${style.badge}`}
    >
      {label || style.label}
    </span>
  );
}
