import { clsx } from "clsx";

interface StatusBadgeProps {
  status: string;
}

const statusStyles: Record<string, string> = {
  pending: "bg-gray-100 text-gray-700",
  in_progress: "bg-blue-50 text-blue-700",
  completed: "bg-green-50 text-green-700",
  failed: "bg-red-50 text-red-700",
};

const statusLabels: Record<string, string> = {
  pending: "Pending",
  in_progress: "In Progress",
  completed: "Completed",
  failed: "Failed",
};

export default function StatusBadge({ status }: StatusBadgeProps) {
  return (
    <span className={clsx("badge", statusStyles[status] ?? "badge-info")}>
      {statusLabels[status] ?? status}
    </span>
  );
}
