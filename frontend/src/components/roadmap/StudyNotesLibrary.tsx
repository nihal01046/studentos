"use client";

import React, { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { BookMarked, BookOpen, Search, X } from "lucide-react";
import { apiClient } from "@/lib/api";
import { SkillStudyNotesPanel } from "./SkillStudyNotesPanel";
import type { StudyNoteDetailResponse, StudyNotesCatalogResponse } from "./types";

export function StudyNotesLibrary() {
  const [isOpen, setIsOpen] = useState(false);
  const [selectedCategory, setSelectedCategory] = useState<string>("All");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [activeSlug, setActiveSlug] = useState<string | null>(null);

  const {
    data: catalog,
    isLoading,
    error,
  } = useQuery<StudyNotesCatalogResponse>({
    queryKey: ["roadmap-study-notes-catalog"],
    queryFn: () => apiClient<StudyNotesCatalogResponse>("/api/v1/roadmap/notes/"),
    enabled: isOpen,
    staleTime: 5 * 60 * 1000,
  });

  const { data: selectedNoteDetail, isLoading: detailLoading } =
    useQuery<StudyNoteDetailResponse>({
      queryKey: ["roadmap-study-note-detail", activeSlug],
      queryFn: () =>
        apiClient<StudyNoteDetailResponse>(`/api/v1/roadmap/notes/${activeSlug}/`),
      enabled: isOpen && !!activeSlug,
    });

  const filteredNotes = useMemo(() => {
    if (!catalog?.notes) return [];
    const q = searchQuery.trim().toLowerCase();
    return catalog.notes.filter((note) => {
      if (selectedCategory !== "All" && note.category !== selectedCategory) {
        return false;
      }
      if (!q) return true;
      return (
        note.name.toLowerCase().includes(q) ||
        note.slug.toLowerCase().includes(q) ||
        note.overview.toLowerCase().includes(q)
      );
    });
  }, [catalog, selectedCategory, searchQuery]);

  const categories = useMemo(
    () => ["All", ...(catalog?.categories ?? [])],
    [catalog]
  );

  return (
    <section
      aria-labelledby="study-notes-library-heading"
      className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#1E293B] p-5 shadow-sm"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-start gap-3">
          <span className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-indigo-50 dark:bg-indigo-950/60 text-[#4338CA] dark:text-[#A5B4FC]">
            <BookMarked className="h-5 w-5" aria-hidden="true" />
          </span>
          <div>
            <h2
              id="study-notes-library-heading"
              className="text-base font-bold text-[#0F172A] dark:text-[#F1F5F9]"
            >
              Complete Study Notes Library
            </h2>
            <p className="text-xs text-[#475569] dark:text-[#94A3B8]">
              Browse written study notes, key code concepts, practice projects, and interview Q&amp;As across all 61 catalog skills.
            </p>
          </div>
        </div>

        <button
          type="button"
          aria-expanded={isOpen}
          onClick={() => setIsOpen((v) => !v)}
          className="inline-flex items-center gap-2 rounded-lg bg-[#4338CA] hover:bg-indigo-800 dark:bg-[#A5B4FC] dark:hover:bg-indigo-300 px-3.5 py-2 text-xs font-semibold text-white dark:text-[#0F172A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] focus-visible:ring-offset-2 transition-colors"
        >
          {isOpen ? "Collapse Library" : "Browse All 61 Skill Notes"}
        </button>
      </div>

      {isOpen && (
        <div className="mt-5 space-y-4 border-t border-slate-200 dark:border-slate-700 pt-4">
          {isLoading && (
            <p className="text-xs text-slate-600 dark:text-slate-400">
              Loading study notes library...
            </p>
          )}

          {error && (
            <div
              role="alert"
              className="rounded-lg border border-red-300 dark:border-red-800 bg-red-50 dark:bg-red-950/30 p-3 text-xs text-[#B91C1C] dark:text-[#FCA5A5]"
            >
              Failed to load study notes library. Please try again.
            </div>
          )}

          {catalog && (
            <>
              <div className="flex flex-col sm:flex-row gap-3 sm:items-center sm:justify-between">
                <div className="relative w-full sm:max-w-xs">
                  <label htmlFor="notes-library-search" className="sr-only">
                    Search skill study notes
                  </label>
                  <Search
                    className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
                    aria-hidden="true"
                  />
                  <input
                    id="notes-library-search"
                    type="search"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Search skill notes (e.g. Python, Docker)..."
                    className="w-full rounded-lg border border-[#64748B] bg-white dark:bg-slate-900 py-2 pl-9 pr-3 text-xs text-[#0F172A] dark:text-[#F1F5F9] placeholder:text-slate-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
                  />
                </div>

                <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter notes by category">
                  {categories.map((cat) => {
                    const active = selectedCategory === cat;
                    return (
                      <button
                        key={cat}
                        type="button"
                        aria-pressed={active}
                        onClick={() => setSelectedCategory(cat)}
                        className={`rounded-full px-3 py-1 text-xs font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] ${
                          active
                            ? "bg-[#4338CA] text-white dark:bg-[#A5B4FC] dark:text-[#0F172A]"
                            : "bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700"
                        }`}
                      >
                        {cat}
                      </button>
                    );
                  })}
                </div>
              </div>

              {filteredNotes.length === 0 ? (
                <p className="text-xs text-slate-600 dark:text-slate-400 py-4">
                  No study notes match your current filter.
                </p>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
                  {filteredNotes.map((note) => {
                    const selected = activeSlug === note.slug;
                    return (
                      <button
                        key={note.slug}
                        type="button"
                        onClick={() =>
                          setActiveSlug((prev) => (prev === note.slug ? null : note.slug))
                        }
                        className={`rounded-lg border p-3 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] ${
                          selected
                            ? "border-[#4338CA] dark:border-[#A5B4FC] bg-indigo-50/70 dark:bg-indigo-950/50"
                            : "border-slate-200 dark:border-slate-700 bg-slate-50/60 dark:bg-slate-900/40 hover:border-indigo-300 dark:hover:border-indigo-700"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-bold text-[#0F172A] dark:text-[#F1F5F9]">
                            {note.name}
                          </span>
                          <span className="text-[10px] font-medium text-[#4338CA] dark:text-[#A5B4FC]">
                            {note.category}
                          </span>
                        </div>
                        <p className="mt-1 line-clamp-2 text-[11px] text-slate-600 dark:text-slate-400">
                          {note.overview}
                        </p>
                      </button>
                    );
                  })}
                </div>
              )}

              {activeSlug && (
                <div className="mt-4 rounded-xl border border-indigo-200 dark:border-indigo-800 bg-slate-50 dark:bg-slate-900/60 p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2 text-xs text-slate-700 dark:text-slate-300">
                      <BookOpen className="h-4 w-4 text-[#4338CA] dark:text-[#A5B4FC]" aria-hidden="true" />
                      {detailLoading ? (
                        <span>Loading skill status...</span>
                      ) : selectedNoteDetail?.student_progress?.required_level !== null &&
                        selectedNoteDetail?.student_progress?.required_level !== undefined ? (
                        <span>
                          Target role skill &bull; Current proficiency:{" "}
                          <strong>{selectedNoteDetail.student_progress.current_level}%</strong> / Target:{" "}
                          <strong>{selectedNoteDetail.student_progress.required_level}%</strong>
                        </span>
                      ) : (
                        <span>
                          Not currently part of your target job role &mdash; current proficiency:{" "}
                          <strong>{selectedNoteDetail?.student_progress?.current_level ?? 0}%</strong>.
                        </span>
                      )}
                    </div>
                    <button
                      type="button"
                      onClick={() => setActiveSlug(null)}
                      aria-label="Close selected study note"
                      className="rounded-md p-1 text-slate-500 hover:bg-slate-200 dark:hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
                    >
                      <X className="h-4 w-4" aria-hidden="true" />
                    </button>
                  </div>

                  {selectedNoteDetail && (
                    <SkillStudyNotesPanel
                      key={selectedNoteDetail.slug}
                      studyNotes={selectedNoteDetail}
                      skillName={selectedNoteDetail.name}
                      defaultExpanded={true}
                    />
                  )}
                </div>
              )}
            </>
          )}
        </div>
      )}
    </section>
  );
}
