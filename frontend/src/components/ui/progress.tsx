interface ProgressProps {
  value: number
}

export function Progress({ value }: ProgressProps) {
  return (
    <div className="h-2.5 w-full overflow-hidden rounded-full bg-[hsl(var(--surface-softer))] ring-1 ring-[hsl(var(--border-soft))]">
      <div
        className="h-full rounded-full bg-[linear-gradient(90deg,hsl(var(--primary)),#10b981)] transition-all"
        style={{ boxShadow: "0 0 22px rgba(8, 145, 178, 0.22)", width: `${value}%` }}
      />
    </div>
  )
}
