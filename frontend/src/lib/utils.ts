import { type ClassValue, clsx } from "clsx"
import { formatDistanceToNow } from "date-fns"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs))
}

export function formatDate(value: string): string {
  return new Date(value).toLocaleString()
}

export function timeAgo(value: string): string {
  return formatDistanceToNow(new Date(value), { addSuffix: true })
}

export function formatDuration(value: number | null): string {
  if (value == null) {
    return "In progress"
  }

  if (value < 60) {
    return `${value.toFixed(1)}s`
  }

  const minutes = Math.floor(value / 60)
  const seconds = Math.round(value % 60)
  return `${minutes}m ${seconds}s`
}
