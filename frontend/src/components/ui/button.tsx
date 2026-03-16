import { cva, type VariantProps } from "class-variance-authority"
import type { ButtonHTMLAttributes } from "react"

import { cn } from "@/lib/utils"

export const buttonVariants = cva(
  "inline-flex items-center justify-center rounded-lg border text-sm font-semibold transition-all duration-200 disabled:pointer-events-none disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--ring))] focus-visible:ring-offset-0",
  {
    variants: {
      variant: {
        default:
          "border-[hsl(var(--primary))] bg-[hsl(var(--primary))] text-[hsl(var(--primary-foreground))] shadow-[var(--button-shadow)] hover:bg-[hsl(var(--primary))] hover:brightness-[1.03]",
        outline:
          "border-[hsl(var(--border-soft))] bg-[hsl(var(--surface-soft))] text-[hsl(var(--foreground))] hover:bg-[hsl(var(--surface-softer))]",
        secondary:
          "border-[hsl(var(--border-soft))] bg-[hsl(var(--secondary))] text-[hsl(var(--secondary-foreground))] hover:brightness-[1.02]",
        destructive:
          "border-[hsl(var(--destructive))] bg-[hsl(var(--destructive))] text-[hsl(var(--destructive-foreground))] shadow-[0_4px_12px_rgba(225,29,72,0.16)] hover:brightness-[1.03]",
      },
      size: {
        default: "h-10 px-4 py-2",
        sm: "h-9 px-3",
        lg: "h-11 px-6 text-base",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  },
)

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & VariantProps<typeof buttonVariants>

export function Button({ className, variant, size, ...props }: ButtonProps) {
  return <button className={cn(buttonVariants({ variant, size }), className)} {...props} />
}
