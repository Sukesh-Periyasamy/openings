import { FeedItem as FeedItemType } from "../lib/api";

interface FeedItemProps {
  item: FeedItemType;
}

const eventTypeStyles: Record<string, string> = {
  admission_opened:
    "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200",
  deadline_changed:
    "bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200",
  new_intake:
    "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200",
  status_changed:
    "bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200",
};

function formatTimestamp(isoString: string): string {
  const date = new Date(isoString);
  return date.toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function getEventLabel(eventType: string): string {
  switch (eventType) {
    case "admission_opened":
      return "Admission Opened";
    case "deadline_changed":
      return "Deadline Changed";
    case "new_intake":
      return "New Intake";
    case "status_changed":
      return "Status Changed";
    default:
      return eventType.replace(/_/g, " ");
  }
}

export default function FeedItem({ item }: FeedItemProps) {
  const badgeStyle =
    eventTypeStyles[item.event_type] ||
    "bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-200";

  return (
    <article className="rounded-lg border border-gray-200 bg-white p-4 dark:border-gray-700 dark:bg-gray-800">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span
              className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${badgeStyle}`}
            >
              {getEventLabel(item.event_type)}
            </span>
          </div>
          <h3 className="mt-1.5 text-sm font-medium text-gray-900 dark:text-gray-100">
            {item.title}
          </h3>
          <p className="mt-0.5 text-xs text-gray-500 dark:text-gray-400">
            {item.university_name} &middot; {item.program_name}
          </p>
        </div>
        <time
          dateTime={item.created_at}
          className="shrink-0 text-xs text-gray-400 dark:text-gray-500"
        >
          {formatTimestamp(item.created_at)}
        </time>
      </div>
    </article>
  );
}
