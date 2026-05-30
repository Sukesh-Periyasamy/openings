import Link from "next/link";

export default function ProgramNotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-gray-50 px-4 dark:bg-gray-900">
      <h1 className="text-6xl font-bold text-gray-300 dark:text-gray-700">
        404
      </h1>
      <h2 className="mt-4 text-xl font-semibold text-gray-900 dark:text-gray-100">
        Program Not Found
      </h2>
      <p className="mt-2 text-sm text-gray-600 dark:text-gray-400">
        The program you are looking for does not exist or may have been removed.
      </p>
      <Link
        href="/"
        className="mt-6 rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
      >
        Back to Home
      </Link>
    </div>
  );
}
