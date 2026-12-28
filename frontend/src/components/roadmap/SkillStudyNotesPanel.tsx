"use client";

import React, { useState } from "react";
import {
  BookOpen,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Circle,
  Code2,
  Hammer,
  HelpCircle,
  Layers,
} from "lucide-react";
import type { StudyNote, StudyStage } from "./types";

interface SkillStudyNotesPanelProps {
  studyNotes: StudyNote | null | undefined;
  skillName: string;
  defaultExpanded?: boolean;
  stages?: StudyStage[];
  onToggleStage?: (taskId: string, completed: boolean) => void;
  isUpdatingStage?: boolean;
}

function renderInlineCode(text: string): React.ReactNode {
  const parts = text.split(/(`[^`]+`)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("`") && part.endsWith("`") && part.length >= 2) {
      return (
        <code
          key={idx}
          className="mx-0.5 rounded bg-slate-200/80 dark:bg-slate-800 px-1.5 py-0.5 font-mono text-[11px] text-[#4338CA] dark:text-[#A5B4FC] break-all"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

export function SkillStudyNotesPanel({
  studyNotes,
  skillName,
  defaultExpanded = false,
  stages,
  onToggleStage,
  isUpdatingStage = false,
}: SkillStudyNotesPanelProps) {
  const [expanded, setExpanded] = useState(defaultExpanded);
  const [revealedQuestions, setRevealedQuestions] = useState<Record<number, boolean>>({});

  if (!studyNotes) {
    return (
      <div className="rounded-lg border border-dashed border-slate-300 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-900/40 px-4 py-3 text-xs text-slate-600 dark:text-slate-400">
        Written study notes are not available yet for {skillName}. You can still mark this milestone complete above.
      </div>
    );
  }

  const stageByKey = new Map<string, StudyStage>();
  if (stages) {
    for (const s of stages) {
      stageByKey.set(s.stage_key, s);
    }
  }
  const completedStagesCount = stages ? stages.filter((s) => s.status === "completed").length : 0;
  const totalStagesCount = stages ? stages.length : 0;

  const totalTopics =
    studyNotes.roadmap.beginner.length +
    studyNotes.roadmap.intermediate.length +
    studyNotes.roadmap.advanced.length;

  const toggleQuestion = (index: number) => {
    setRevealedQuestions((prev) => ({ ...prev, [index]: !prev[index] }));
  };

  const revealAllQuestions = () => {
    const next: Record<number, boolean> = {};
    studyNotes.interview_questions.forEach((_, i) => {
      next[i] = true;
    });
    setRevealedQuestions(next);
  };

  const panelId = `study-notes-${studyNotes.slug}`;

  return (
    <div className="rounded-xl border border-indigo-200/80 dark:border-indigo-900/60 bg-slate-50/80 dark:bg-slate-900/60 overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 bg-indigo-50/70 dark:bg-indigo-950/40 border-b border-indigo-200/60 dark:border-indigo-900/50">
        <div className="flex items-center gap-2.5 min-w-0">
          <span className="inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-[#4338CA] text-white dark:bg-[#A5B4FC] dark:text-[#0F172A]">
            <BookOpen className="h-4 w-4" aria-hidden="true" />
          </span>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-bold text-[#0F172A] dark:text-[#F1F5F9]">
                Written Study Notes: {studyNotes.name}
              </span>
              <span className="rounded-full bg-white dark:bg-slate-800 border border-indigo-200 dark:border-indigo-800 px-2 py-0.5 text-[10px] font-semibold text-[#4338CA] dark:text-[#A5B4FC]">
                {studyNotes.category}
              </span>
              {totalStagesCount > 0 && (
                <span className="rounded-full bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 px-2 py-0.5 text-[10px] font-semibold text-slate-700 dark:text-slate-300">
                  {completedStagesCount}/{totalStagesCount} sections done
                </span>
              )}
            </div>
            <p className="text-[11px] text-slate-600 dark:text-slate-400">
              {totalTopics} topics &bull; {studyNotes.key_notes.length} key notes &bull; 1 practice project &bull;{" "}
              {studyNotes.interview_questions.length} interview Q&amp;As
            </p>
          </div>
        </div>

        <button
          type="button"
          aria-expanded={expanded}
          aria-controls={panelId}
          onClick={() => setExpanded((v) => !v)}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[#4338CA] dark:border-[#A5B4FC] bg-white dark:bg-slate-900 px-3 py-1.5 text-xs font-semibold text-[#4338CA] dark:text-[#A5B4FC] hover:bg-indigo-50 dark:hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] focus-visible:ring-offset-2 transition-colors"
        >
          <span>{expanded ? "Hide Study Notes" : "Read Study Notes"}</span>
          {expanded ? (
            <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
          ) : (
            <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
          )}
        </button>
      </div>

      {expanded && (
        <div id={panelId} className="p-4 space-y-4 text-sm text-[#0F172A] dark:text-[#F1F5F9]">
          {/* Overview */}
          <p className="text-xs leading-relaxed text-slate-700 dark:text-slate-300">
            {studyNotes.overview}
          </p>

          {/* Structured Notes Stages */}
          <div>
            <div className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-600 dark:text-slate-400">
              <Layers className="h-3.5 w-3.5 text-[#4338CA] dark:text-[#A5B4FC]" aria-hidden="true" />
              <span>Syllabus Notes Progression</span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              {(
                [
                  { key: "beginner", label: "Beginner", items: studyNotes.roadmap.beginner },
                  { key: "intermediate", label: "Intermediate", items: studyNotes.roadmap.intermediate },
                  { key: "advanced", label: "Advanced", items: studyNotes.roadmap.advanced },
                ] as const
              ).map((stage) => {
                const matchedStage = stageByKey.get(stage.key);
                const isStageDone = matchedStage?.status === "completed";
                return (
                  <div
                    key={stage.label}
                    className={`rounded-lg border p-3 transition-colors ${
                      isStageDone
                        ? "border-green-300 dark:border-green-800 bg-green-50/60 dark:bg-green-950/20"
                        : "border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800/80"
                    }`}
                  >
                    <div className="mb-2 flex items-center justify-between gap-2">
                      <div>
                        <span className="text-xs font-bold text-[#4338CA] dark:text-[#A5B4FC]">
                          {stage.label}
                        </span>
                        <span className="ml-1.5 text-[10px] text-slate-500 dark:text-slate-400">
                          ({stage.items.length} topics)
                        </span>
                      </div>
                      {matchedStage && onToggleStage && (
                        <button
                          type="button"
                          role="checkbox"
                          aria-checked={isStageDone}
                          aria-label={`${stage.label} study notes for ${studyNotes.name}`}
                          disabled={isUpdatingStage}
                          onClick={() => onToggleStage(matchedStage.task_id, !isStageDone)}
                          className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[10px] font-semibold border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] disabled:opacity-50 ${
                            isStageDone
                              ? "border-green-400 dark:border-green-700 bg-green-100 dark:bg-green-900/50 text-[#166534] dark:text-[#4ADE80]"
                              : "border-slate-300 dark:border-slate-600 bg-slate-50 dark:bg-slate-900 text-slate-700 dark:text-slate-300 hover:border-[#4338CA]"
                          }`}
                        >
                          {isStageDone ? (
                            <CheckCircle2 className="h-3 w-3 shrink-0" aria-hidden="true" />
                          ) : (
                            <Circle className="h-3 w-3 shrink-0" aria-hidden="true" />
                          )}
                          <span>{isStageDone ? "Done" : "Mark Done"}</span>
                        </button>
                      )}
                    </div>
                    <ul className="space-y-1.5 text-xs text-slate-700 dark:text-slate-300 list-disc list-inside">
                      {stage.items.map((topic) => (
                        <li key={topic} className="break-words">
                          {topic}
                        </li>
                      ))}
                    </ul>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Key Notes */}
          <div className="rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800/80 p-3.5">
            <div className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-700 dark:text-slate-300">
              <Code2 className="h-3.5 w-3.5 text-[#4338CA] dark:text-[#A5B4FC]" aria-hidden="true" />
              <span>Key Study Notes</span>
            </div>
            <ul className="space-y-1.5 text-xs text-slate-700 dark:text-slate-300">
              {studyNotes.key_notes.map((note, idx) => (
                <li key={idx} className="flex items-start gap-2 leading-relaxed">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#4338CA] dark:bg-[#A5B4FC]" aria-hidden="true" />
                  <span className="min-w-0 break-words">{renderInlineCode(note)}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Practice Project */}
          {(() => {
            const projectStage = stageByKey.get("practice_project");
            const isProjectDone = projectStage?.status === "completed";
            return (
              <div
                className={`rounded-lg border p-3.5 transition-colors ${
                  isProjectDone
                    ? "border-green-300 dark:border-green-800 bg-green-50/70 dark:bg-green-950/25"
                    : "border-indigo-200 dark:border-indigo-800/70 bg-indigo-50/70 dark:bg-indigo-950/40"
                }`}
              >
                <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 text-xs font-bold text-[#4338CA] dark:text-[#A5B4FC]">
                    <Hammer className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Practice Project</span>
                  </div>
                  {projectStage && onToggleStage && (
                    <button
                      type="button"
                      role="checkbox"
                      aria-checked={isProjectDone}
                      aria-label={`Practice project for ${studyNotes.name}`}
                      disabled={isUpdatingStage}
                      onClick={() => onToggleStage(projectStage.task_id, !isProjectDone)}
                      className={`inline-flex items-center gap-1 rounded-md px-2.5 py-0.5 text-[11px] font-semibold border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] disabled:opacity-50 ${
                        isProjectDone
                          ? "border-green-400 dark:border-green-700 bg-green-100 dark:bg-green-900/50 text-[#166534] dark:text-[#4ADE80]"
                          : "border-indigo-300 dark:border-indigo-700 bg-white dark:bg-slate-900 text-[#4338CA] dark:text-[#A5B4FC] hover:bg-indigo-50"
                      }`}
                    >
                      {isProjectDone ? (
                        <CheckCircle2 className="h-3 w-3 shrink-0" aria-hidden="true" />
                      ) : (
                        <Circle className="h-3 w-3 shrink-0" aria-hidden="true" />
                      )}
                      <span>{isProjectDone ? "Project Completed" : "Mark Project Done"}</span>
                    </button>
                  )}
                </div>
                <p className="text-xs text-slate-800 dark:text-slate-200 break-words">
                  {studyNotes.practice_project}
                </p>
              </div>
            );
          })()}

          {/* Interview Questions */}
          <div className="rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800/80 p-3.5 space-y-2.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-700 dark:text-slate-300">
                <HelpCircle className="h-3.5 w-3.5 text-[#4338CA] dark:text-[#A5B4FC]" aria-hidden="true" />
                <span>Interview Self-Check Q&amp;A</span>
              </div>
              <button
                type="button"
                onClick={revealAllQuestions}
                className="text-[11px] font-semibold text-[#4338CA] dark:text-[#A5B4FC] hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] rounded px-1"
              >
                Reveal all answers
              </button>
            </div>
            <div className="space-y-2">
              {studyNotes.interview_questions.map((qa, qIdx) => {
                const isOpen = !!revealedQuestions[qIdx];
                return (
                  <div
                    key={qa.question}
                    className="rounded-md border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-900/50 p-2.5"
                  >
                    <button
                      type="button"
                      aria-expanded={isOpen}
                      onClick={() => toggleQuestion(qIdx)}
                      className="flex w-full items-center justify-between gap-2 text-left text-xs font-semibold text-[#0F172A] dark:text-[#F1F5F9] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] rounded"
                    >
                      <span>{qa.question}</span>
                      <span className="shrink-0 text-[11px] font-medium text-[#4338CA] dark:text-[#A5B4FC]">
                        {isOpen ? "Hide answer" : "Show answer"}
                      </span>
                    </button>
                    {isOpen && (
                      <p className="mt-2 border-t border-slate-200 dark:border-slate-700 pt-2 text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                        {renderInlineCode(qa.answer)}
                      </p>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
