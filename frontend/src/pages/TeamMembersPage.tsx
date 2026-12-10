import { useCallback, useEffect, useState } from 'react';
import { AlertCircle, Calendar, Mail, MapPin, Search, Users } from 'lucide-react';
import { fetchTeamMembers } from '../api/client';
import { useAuth } from '../components/AuthProvider';
import type { Department, TeamMember } from '../types';
import {
  AVAILABILITY_STYLES,
  DEPARTMENT_OPTIONS,
  DEPARTMENT_STYLES,
  formatDate,
} from '../utils/taskStyles';

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/);
  if (parts.length === 0) return '?';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function TeamMembersPage() {
  const { isAdmin } = useAuth();
  const [members, setMembers] = useState<TeamMember[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [department, setDepartment] = useState<Department | ''>('');
  const [search, setSearch] = useState('');

  const loadMembers = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchTeamMembers({ department, search });
      setMembers(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load team directory.');
    } finally {
      setLoading(false);
    }
  }, [department, search]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadMembers();
    }, 150);
    return () => window.clearTimeout(timer);
  }, [loadMembers]);

  const activeCount = members.filter((m) => m.availability === 'active').length;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Team Members</h1>
          <p className="mt-1 text-sm text-slate-500">
            Organization directory and department overview.
          </p>
        </div>
        <div className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2 text-sm shadow-sm ring-1 ring-slate-200">
          <Users className="h-4 w-4 text-indigo-600" />
          <span className="font-semibold text-slate-900">{members.length}</span>
          <span className="text-slate-500">members</span>
          <span className="text-slate-300">·</span>
          <span className="font-medium text-emerald-600">{activeCount} active</span>
        </div>
      </div>

      {!isAdmin && (
        <div className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 text-center">
          <Users className="h-8 w-8 mx-auto mb-3 text-slate-400" />
          <h3 className="text-base font-semibold text-slate-900">Team directory access</h3>
          <p className="mt-1 text-sm text-slate-500">
            Viewing all team members is restricted to administrators.
          </p>
        </div>
      )}

      {isAdmin && (
        <>
          {/* Filters */}
          <div className="rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200 space-y-4">
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setDepartment('')}
            className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors ${
              department === ''
                ? 'bg-indigo-600 text-white'
                : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
            }`}
          >
            All Departments
          </button>
          {DEPARTMENT_OPTIONS.map((opt) => (
            <button
              key={opt.value}
              type="button"
              onClick={() => setDepartment(opt.value)}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                department === opt.value
                  ? 'bg-indigo-600 text-white'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>

        <div className="relative max-w-md">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by name, role, email, or location..."
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="flex items-center justify-between rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4" />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={() => void loadMembers()}
            className="font-semibold underline"
          >
            Retry
          </button>
        </div>
      )}

      {/* Directory Grid */}
      {loading ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {[1, 2, 3, 4, 5].map((item) => (
            <div key={item} className="h-52 animate-pulse rounded-2xl bg-white ring-1 ring-slate-200" />
          ))}
        </div>
      ) : members.length === 0 ? (
        <div className="rounded-2xl bg-white px-6 py-14 text-center shadow-sm ring-1 ring-slate-200">
          <p className="text-base font-semibold text-slate-900">No team members found</p>
          <p className="mt-1 text-sm text-slate-500">
            Adjust your department filter or search query.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
          {members.map((member) => {
            const availability = AVAILABILITY_STYLES[member.availability];
            return (
              <article
                key={member.id}
                className="flex flex-col justify-between rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 transition-shadow hover:shadow-sm"
              >
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-center gap-3.5">
                      <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-indigo-600 text-sm font-bold text-white shadow-sm">
                        {getInitials(member.full_name)}
                      </div>
                      <div className="min-w-0">
                        <h2 className="truncate text-base font-semibold text-slate-900">
                          {member.full_name}
                        </h2>
                        <p className="truncate text-sm text-slate-500">{member.role}</p>
                      </div>
                    </div>
                  </div>

                  <div className="mt-4 flex flex-wrap items-center gap-2">
                    <span
                      className={`inline-flex items-center rounded-md px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${
                        DEPARTMENT_STYLES[member.department]
                      }`}
                    >
                      {member.department_label}
                    </span>
                    <span
                      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${availability.badge}`}
                    >
                      <span className={`h-1.5 w-1.5 rounded-full ${availability.dot}`} />
                      {member.availability_label || availability.label}
                    </span>
                  </div>

                  {member.bio && (
                    <p className="mt-4 text-sm leading-relaxed text-slate-600">{member.bio}</p>
                  )}
                </div>

                <div className="mt-5 space-y-2 border-t border-slate-100 pt-4 text-xs text-slate-500">
                  <div className="flex items-center gap-2">
                    <Mail className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                    <a
                      href={`mailto:${member.email}`}
                      className="truncate text-slate-600 hover:text-indigo-600"
                    >
                      {member.email}
                    </a>
                  </div>
                  {member.location && (
                    <div className="flex items-center gap-2">
                      <MapPin className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                      <span>{member.location}</span>
                    </div>
                  )}
                  {member.joined_at && (
                    <div className="flex items-center gap-2">
                      <Calendar className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                      <span>Joined {formatDate(member.joined_at)}</span>
                    </div>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      )}
      </>
      )}
    </div>
  );
}
