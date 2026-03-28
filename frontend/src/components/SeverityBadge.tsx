import { clsx } from "clsx";

interface SeverityBadgeProps {
  severity: string;
}

const severityStyles: Record<string, string> = {
  info: "badge-info",
  warning: "badge-warning",
  error: "badge-error",
  critical: "badge-critical",
};

export default function SeverityBadge({ severity }: SeverityBadgeProps) {
  return (
    <span className={clsx("badge", severityStyles[severity] ?? "badge-info")}>
      {severity}
    </span>
  );
}
