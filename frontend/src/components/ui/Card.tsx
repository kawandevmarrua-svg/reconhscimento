import { type HTMLAttributes } from "react";
import { clsx } from "clsx";

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  padding?: "sm" | "md" | "lg" | "none";
}

export function Card({ padding = "md", className, children, ...props }: CardProps) {
  const paddings = { none: "", sm: "p-4", md: "p-6", lg: "p-8" };
  return (
    <div
      className={clsx(
        "bg-surface-800 border border-surface-700 rounded-xl",
        paddings[padding],
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}
