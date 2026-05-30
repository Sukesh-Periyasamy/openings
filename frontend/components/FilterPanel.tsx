"use client";

import { useState } from "react";
import { SearchFilters } from "../lib/api";

interface FilterPanelProps {
  initialFilters?: SearchFilters;
  onFiltersChange: (filters: SearchFilters) => void;
}

export default function FilterPanel({
  initialFilters = {},
  onFiltersChange,
}: FilterPanelProps) {
  const [country, setCountry] = useState(initialFilters.country || "");
  const [degree, setDegree] = useState(initialFilters.degree || "");
  const [ieltsMax, setIeltsMax] = useState<string>(
    initialFilters.ielts_max !== undefined
      ? String(initialFilters.ielts_max)
      : ""
  );
  const [greRequired, setGreRequired] = useState<string>(
    initialFilters.gre_required !== undefined
      ? String(initialFilters.gre_required)
      : ""
  );
  const [tuitionMin, setTuitionMin] = useState<string>(
    initialFilters.tuition_min !== undefined
      ? String(initialFilters.tuition_min)
      : ""
  );
  const [tuitionMax, setTuitionMax] = useState<string>(
    initialFilters.tuition_max !== undefined
      ? String(initialFilters.tuition_max)
      : ""
  );

  function applyFilters() {
    const filters: SearchFilters = {};
    if (country) filters.country = country;
    if (degree) filters.degree = degree;
    if (ieltsMax) filters.ielts_max = parseFloat(ieltsMax);
    if (greRequired) filters.gre_required = greRequired === "true";
    if (tuitionMin) filters.tuition_min = parseInt(tuitionMin, 10);
    if (tuitionMax) filters.tuition_max = parseInt(tuitionMax, 10);
    onFiltersChange(filters);
  }

  function clearFilters() {
    setCountry("");
    setDegree("");
    setIeltsMax("");
    setGreRequired("");
    setTuitionMin("");
    setTuitionMax("");
    onFiltersChange({});
  }

  return (
    <aside className="w-full rounded-lg border border-gray-200 bg-white p-4 dark:border-gray-700 dark:bg-gray-800 lg:w-64">
      <h2 className="mb-4 text-sm font-semibold text-gray-900 dark:text-gray-100">
        Filters
      </h2>

      <div className="space-y-4">
        {/* Country */}
        <div>
          <label
            htmlFor="filter-country"
            className="block text-xs font-medium text-gray-700 dark:text-gray-300"
          >
            Country
          </label>
          <input
            id="filter-country"
            type="text"
            value={country}
            onChange={(e) => setCountry(e.target.value)}
            placeholder="e.g. Germany"
            className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 placeholder-gray-400 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 dark:border-gray-600 dark:bg-gray-700 dark:text-gray-100 dark:placeholder-gray-500"
          />
        </div>

        {/* Degree */}
        <div>
          <label
            htmlFor="filter-degree"
            className="block text-xs font-medium text-gray-700 dark:text-gray-300"
          >
            Degree Type
          </label>
          <select
            id="filter-degree"
            value={degree}
            onChange={(e) => setDegree(e.target.value)}
            className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 dark:border-gray-600 dark:bg-gray-700 dark:text-gray-100"
          >
            <option value="">All</option>
            <option value="Masters">Masters</option>
            <option value="Bachelors">Bachelors</option>
            <option value="PhD">PhD</option>
          </select>
        </div>

        {/* IELTS Max */}
        <div>
          <label
            htmlFor="filter-ielts"
            className="block text-xs font-medium text-gray-700 dark:text-gray-300"
          >
            Max IELTS Score
          </label>
          <input
            id="filter-ielts"
            type="number"
            min="0"
            max="9"
            step="0.5"
            value={ieltsMax}
            onChange={(e) => setIeltsMax(e.target.value)}
            placeholder="e.g. 7.0"
            className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 placeholder-gray-400 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 dark:border-gray-600 dark:bg-gray-700 dark:text-gray-100 dark:placeholder-gray-500"
          />
        </div>

        {/* GRE Required */}
        <div>
          <label
            htmlFor="filter-gre"
            className="block text-xs font-medium text-gray-700 dark:text-gray-300"
          >
            GRE Required
          </label>
          <select
            id="filter-gre"
            value={greRequired}
            onChange={(e) => setGreRequired(e.target.value)}
            className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 dark:border-gray-600 dark:bg-gray-700 dark:text-gray-100"
          >
            <option value="">Any</option>
            <option value="true">Required</option>
            <option value="false">Not Required</option>
          </select>
        </div>

        {/* Tuition Range */}
        <div>
          <label className="block text-xs font-medium text-gray-700 dark:text-gray-300">
            Tuition Range
          </label>
          <div className="mt-1 flex gap-2">
            <input
              type="number"
              min="0"
              value={tuitionMin}
              onChange={(e) => setTuitionMin(e.target.value)}
              placeholder="Min"
              aria-label="Minimum tuition"
              className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 placeholder-gray-400 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 dark:border-gray-600 dark:bg-gray-700 dark:text-gray-100 dark:placeholder-gray-500"
            />
            <input
              type="number"
              min="0"
              value={tuitionMax}
              onChange={(e) => setTuitionMax(e.target.value)}
              placeholder="Max"
              aria-label="Maximum tuition"
              className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 placeholder-gray-400 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 dark:border-gray-600 dark:bg-gray-700 dark:text-gray-100 dark:placeholder-gray-500"
            />
          </div>
        </div>
      </div>

      {/* Action Buttons */}
      <div className="mt-5 flex gap-2">
        <button
          type="button"
          onClick={applyFilters}
          className="flex-1 rounded-md bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 dark:bg-blue-500 dark:hover:bg-blue-600"
        >
          Apply
        </button>
        <button
          type="button"
          onClick={clearFilters}
          className="flex-1 rounded-md border border-gray-300 px-3 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 dark:border-gray-600 dark:text-gray-300 dark:hover:bg-gray-700"
        >
          Clear
        </button>
      </div>
    </aside>
  );
}
