import React from 'react'
import { AlertTriangle, CheckCircle2, Clock, Play, Radio, Square, XCircle } from 'lucide-react'

export function Panel({ title, subtitle, right, children, className = '', bodyClass = '' }) {
  return (
    <section className={`panel ${className}`}>
      {(title || right) && (
        <header className="flex items-start justify-between gap-4 px-5 py-4 border-b border-[var(--border)]">
          <div>
            {title && <h2 className="text-[14px] font-semibold tracking-tight">{title}</h2>}
            {subtitle && <p className="text-[11px] text-[var(--muted)] mt-1">{subtitle}</p>}
          </div>
          {right}
        </header>
      )}
      <div className={`p-5 ${bodyClass}`}>{children}</div>
    </section>
  )
}

const STATUS_MAP = {
  success: { cls: 'badge-success', label: 'Success', icon: CheckCircle2 },
  failed: { cls: 'badge-failed', label: 'Failed', icon: XCircle },
  running: { cls: 'badge-running', label: 'Running', icon: Radio },
  terminated: { cls: 'badge-warning', label: 'Terminated', icon: Square },
  paused: { cls: 'badge-violet', label: 'Awaiting approval', icon: Clock },
}

export function StatusBadge({ status }) {
  const meta = STATUS_MAP[status] || { cls: 'badge-neutral', label: status, icon: Clock }
  const Icon = meta.icon
  return (
    <span className={`badge ${meta.cls}`}>
      <Icon size={12} strokeWidth={2.4} />
      {meta.label}
    </span>
  )
}

export function Button({ children, onClick, variant = 'ghost', disabled, icon: Icon, className = '' }) {
  return (
    <button className={`btn btn-${variant} ${className}`} onClick={onClick} disabled={disabled}>
      {Icon && <Icon size={15} strokeWidth={2.2} />}
      {children}
    </button>
  )
}

export function StatCard({ label, value, sub, tone = 'cyan', icon: Icon }) {
  const tones = {
    cyan: 'text-[var(--cyan)]', green: 'text-[var(--green)]',
    red: 'text-[var(--red)]', amber: 'text-[var(--amber)]', violet: 'text-[var(--violet)]',
  }
  return (
    <div className="panel-soft p-4 scanline">
      <div className="flex items-center justify-between">
        <span className="text-[11px] uppercase tracking-wider text-[var(--muted)]">{label}</span>
        {Icon && <Icon size={15} className={tones[tone]} />}
      </div>
      <div className={`text-[26px] font-semibold mt-2 leading-none ${tones[tone]}`}>{value}</div>
      {sub && <div className="text-[11px] text-[var(--muted)] mt-2">{sub}</div>}
    </div>
  )
}

export function Confidence({ value }) {
  const pct = Math.round((value || 0) * 100)
  const color = pct >= 90 ? 'var(--green)' : pct >= 60 ? 'var(--amber)' : 'var(--red)'
  return (
    <div className="flex items-center gap-3">
      <div className="h-1.5 w-36 rounded-full bg-[#1c2940] overflow-hidden">
        <div className="h-full rounded-full" style={{ width: `${pct}%`, background: color }} />
      </div>
      <span className="mono text-[13px] font-semibold" style={{ color }}>{pct}%</span>
    </div>
  )
}

export function EmptyState({ icon: Icon, title, hint, action }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      {Icon && <Icon size={30} className="text-[var(--muted)] mb-4" />}
      <p className="font-medium">{title}</p>
      {hint && <p className="text-[12px] text-[var(--muted)] mt-1 max-w-md">{hint}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  )
}

export function ErrorBanner({ message }) {
  if (!message) return null
  return (
    <div className="flex items-center gap-2 px-4 py-3 rounded-lg border border-[var(--red)]/30 bg-[var(--red)]/10 text-[#fda4af] text-[12px]">
      <AlertTriangle size={15} />
      {message}
    </div>
  )
}

export function SectionLabel({ children }) {
  return (
    <div className="text-[10px] uppercase tracking-[.18em] text-[var(--muted)] font-semibold mb-3">
      {children}
    </div>
  )
}

export { Play }
