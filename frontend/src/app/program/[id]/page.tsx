import { notFound } from "next/navigation";
import {
  getProgram,
  getUniversities,
  ProgramRecord,
  University,
} from "../../../../lib/api";
import StatusBadge from "../../../../components/StatusBadge";
import Link from "next/link";

interface ProgramPageProps {
  params: Promise<{ id: string }>;
}

export default async function ProgramPage({ params }: ProgramPageProps) {
  const { id } = await params;

  let program: ProgramRecord;
  let university: University | null = null;
  try {
    program = await getProgram(id);
  } catch {
    notFound();
  }

  try {
    const universities = await getUniversities();
    university =
      universities.find((u) => u._id === program.university_id) || null;
  } catch {
    // University info is optional — continue without it
  }

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 lg:px-8">
        {/* Back link */}
        <Link
          href="/"
          className="mb-6 inline-flex items-center gap-1 text-sm text-gray-600 hover:text-gray-900 dark:text-gray-400 dark:hover:text-gray-200"
        >
          <svg
            xmlns="http://www.w3.org/2000/svg"
            className="h-4 w-4"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M15 19l-7-7 7-7"
            />
          </svg>
          Back to Home
        </Link>

        {/* Header */}
        <div className="mb-8">
          <div className="flex items-start justify-between gap-4">
            <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100 sm:text-3xl">
              {program.program_name}
            </h1>
            <StatusBadge status={program.admission_status} />
          </div>
          {program.last_updated_at && (
            <p className="mt-2 text-sm text-gray-500 dark:text-gray-400">
              Last updated:{" "}
              {new Date(program.last_updated_at).toLocaleDateString("en-US", {
                year: "numeric",
                month: "long",
                day: "numeric",
              })}
            </p>
          )}
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          {/* University Info */}
          <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm dark:border-gray-700 dark:bg-gray-800">
            <h2 className="mb-4 text-lg font-semibold text-gray-900 dark:text-gray-100">
              University Info
            </h2>
            <dl className="space-y-3">
              <div>
                <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                  University
                </dt>
                <dd className="text-sm text-gray-900 dark:text-gray-100">
                  {program.university_name}
                </dd>
              </div>
              {university?.country && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    Country
                  </dt>
                  <dd className="text-sm text-gray-900 dark:text-gray-100">
                    {university.country}
                  </dd>
                </div>
              )}
              {university?.city && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    City
                  </dt>
                  <dd className="text-sm text-gray-900 dark:text-gray-100">
                    {university.city}
                  </dd>
                </div>
              )}
              {university?.website && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    Website
                  </dt>
                  <dd>
                    <a
                      href={university.website}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 text-sm text-blue-600 hover:underline dark:text-blue-400"
                    >
                      {university.website}
                      <ExternalLinkIcon />
                    </a>
                  </dd>
                </div>
              )}
            </dl>
          </section>

          {/* Program Info */}
          <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm dark:border-gray-700 dark:bg-gray-800">
            <h2 className="mb-4 text-lg font-semibold text-gray-900 dark:text-gray-100">
              Program Info
            </h2>
            <dl className="space-y-3">
              <div>
                <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                  Program Name
                </dt>
                <dd className="text-sm text-gray-900 dark:text-gray-100">
                  {program.program_name}
                </dd>
              </div>
              {program.degree_type && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    Degree Type
                  </dt>
                  <dd className="text-sm text-gray-900 dark:text-gray-100">
                    {program.degree_type}
                  </dd>
                </div>
              )}
              {program.department && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    Department
                  </dt>
                  <dd className="text-sm text-gray-900 dark:text-gray-100">
                    {program.department}
                  </dd>
                </div>
              )}
              {program.intake && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    Intake
                  </dt>
                  <dd className="text-sm text-gray-900 dark:text-gray-100">
                    {program.intake}
                  </dd>
                </div>
              )}
              <div>
                <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                  Admission Status
                </dt>
                <dd className="mt-1">
                  <StatusBadge status={program.admission_status} />
                </dd>
              </div>
            </dl>
          </section>

          {/* Requirements */}
          <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm dark:border-gray-700 dark:bg-gray-800">
            <h2 className="mb-4 text-lg font-semibold text-gray-900 dark:text-gray-100">
              Requirements
            </h2>
            <dl className="space-y-3">
              {program.requirements.ielts_required !== null && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    IELTS
                  </dt>
                  <dd className="text-sm text-gray-900 dark:text-gray-100">
                    {program.requirements.ielts_required
                      ? `Required${program.requirements.ielts_score !== null ? ` (min ${program.requirements.ielts_score})` : ""}`
                      : "Not required"}
                  </dd>
                </div>
              )}
              {program.requirements.toefl_required !== null && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    TOEFL
                  </dt>
                  <dd className="text-sm text-gray-900 dark:text-gray-100">
                    {program.requirements.toefl_required
                      ? `Required${program.requirements.toefl_score !== null ? ` (min ${program.requirements.toefl_score})` : ""}`
                      : "Not required"}
                  </dd>
                </div>
              )}
              {program.requirements.gre_required !== null && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    GRE
                  </dt>
                  <dd className="text-sm text-gray-900 dark:text-gray-100">
                    {program.requirements.gre_required
                      ? "Required"
                      : "Not required"}
                  </dd>
                </div>
              )}
              {program.requirements.minimum_gpa !== null && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    Minimum GPA
                  </dt>
                  <dd className="text-sm text-gray-900 dark:text-gray-100">
                    {program.requirements.minimum_gpa}
                  </dd>
                </div>
              )}
              {program.requirements.lor_count !== null && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    Letters of Recommendation
                  </dt>
                  <dd className="text-sm text-gray-900 dark:text-gray-100">
                    {program.requirements.lor_count}
                  </dd>
                </div>
              )}
              {program.requirements.sop_required !== null && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    Statement of Purpose
                  </dt>
                  <dd className="text-sm text-gray-900 dark:text-gray-100">
                    {program.requirements.sop_required
                      ? "Required"
                      : "Not required"}
                  </dd>
                </div>
              )}
              {program.requirements.work_experience_required !== null && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    Work Experience
                  </dt>
                  <dd className="text-sm text-gray-900 dark:text-gray-100">
                    {program.requirements.work_experience_required
                      ? "Required"
                      : "Not required"}
                  </dd>
                </div>
              )}
            </dl>
          </section>

          {/* Finance */}
          <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm dark:border-gray-700 dark:bg-gray-800">
            <h2 className="mb-4 text-lg font-semibold text-gray-900 dark:text-gray-100">
              Finance
            </h2>
            <dl className="space-y-3">
              {program.finance.application_fee &&
                program.finance.application_fee.amount !== null && (
                  <div>
                    <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                      Application Fee
                    </dt>
                    <dd className="text-sm text-gray-900 dark:text-gray-100">
                      {program.finance.application_fee.amount}{" "}
                      {program.finance.application_fee.currency || ""}
                    </dd>
                  </div>
                )}
              {program.finance.tuition_fee &&
                program.finance.tuition_fee.amount !== null && (
                  <div>
                    <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                      Tuition Fee
                    </dt>
                    <dd className="text-sm text-gray-900 dark:text-gray-100">
                      {program.finance.tuition_fee.amount}{" "}
                      {program.finance.tuition_fee.currency || ""}
                    </dd>
                  </div>
                )}
              {!program.finance.application_fee?.amount &&
                !program.finance.tuition_fee?.amount && (
                  <p className="text-sm text-gray-500 dark:text-gray-400">
                    No fee information available.
                  </p>
                )}
            </dl>
          </section>

          {/* Dates */}
          <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm dark:border-gray-700 dark:bg-gray-800">
            <h2 className="mb-4 text-lg font-semibold text-gray-900 dark:text-gray-100">
              Important Dates
            </h2>
            <dl className="space-y-3">
              {program.dates.application_open_date && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    Application Opens
                  </dt>
                  <dd className="text-sm text-gray-900 dark:text-gray-100">
                    {program.dates.application_open_date}
                  </dd>
                </div>
              )}
              {program.dates.application_deadline && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    Application Deadline
                  </dt>
                  <dd className="text-sm font-semibold text-red-600 dark:text-red-400">
                    {program.dates.application_deadline}
                  </dd>
                </div>
              )}
              {program.dates.decision_date && (
                <div>
                  <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
                    Decision Date
                  </dt>
                  <dd className="text-sm text-gray-900 dark:text-gray-100">
                    {program.dates.decision_date}
                  </dd>
                </div>
              )}
              {!program.dates.application_open_date &&
                !program.dates.application_deadline &&
                !program.dates.decision_date && (
                  <p className="text-sm text-gray-500 dark:text-gray-400">
                    No date information available.
                  </p>
                )}
            </dl>
          </section>

          {/* Links */}
          <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm dark:border-gray-700 dark:bg-gray-800">
            <h2 className="mb-4 text-lg font-semibold text-gray-900 dark:text-gray-100">
              Links
            </h2>
            <ul className="space-y-3">
              {program.links.program_page && (
                <li>
                  <a
                    href={program.links.program_page}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-sm text-blue-600 hover:underline dark:text-blue-400"
                  >
                    Program Page
                    <ExternalLinkIcon />
                  </a>
                </li>
              )}
              {program.links.admission_page && (
                <li>
                  <a
                    href={program.links.admission_page}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-sm text-blue-600 hover:underline dark:text-blue-400"
                  >
                    Admission Page
                    <ExternalLinkIcon />
                  </a>
                </li>
              )}
              {program.links.apply_link && (
                <li>
                  <a
                    href={program.links.apply_link}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-sm text-blue-600 hover:underline dark:text-blue-400"
                  >
                    Apply Now
                    <ExternalLinkIcon />
                  </a>
                </li>
              )}
              {program.source_url && (
                <li>
                  <a
                    href={program.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-sm text-blue-600 hover:underline dark:text-blue-400"
                  >
                    Source URL
                    <ExternalLinkIcon />
                  </a>
                </li>
              )}
              {!program.links.program_page &&
                !program.links.admission_page &&
                !program.links.apply_link &&
                !program.source_url && (
                  <p className="text-sm text-gray-500 dark:text-gray-400">
                    No links available.
                  </p>
                )}
            </ul>
          </section>
        </div>
      </div>
    </div>
  );
}

function ExternalLinkIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="h-3.5 w-3.5"
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
      strokeWidth={2}
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"
      />
    </svg>
  );
}
