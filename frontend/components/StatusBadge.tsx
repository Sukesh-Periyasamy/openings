import { AdmissionStatus } from "../lib/api";

interface StatusBadgeProps {
  status: AdmissionStatus;
}

const statusStyles: Record<AdmissionStatus, string> = {
  [AdmissionStatus.OPEN]:
    "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200",
  [AdmissionStatus.CLOSED]:
    "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200",
  [AdmissionStatus.UPCOMING]:
    "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200",
  [AdmissionStatus.EXTENDED]:
    "bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200",
};

export default function StatusBadge({ status }: StatusBadgeProps) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${statusStyles[status]}`}
    >
      {status}
    </span>
  );
}
