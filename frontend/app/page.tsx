"use client";

import { useState, useCallback } from "react";

// ─── Types ────────────────────────────────────────────────────────────────────

interface Source {
  source: string;
  page: number;
  chunk_id: string;
  text?: string;
}

interface ChatResponse {
  query: string;
  answer: string;
  sources: Source[];
}

type LoadingStage = "searching" | "generating" | null;

type AnswerPart =
  | { type: "text"; text: string }
  | { type: "citation"; citationIndex: number; source: string; page: number };

// ─── Constants ────────────────────────────────────────────────────────────────

const EXAMPLE_QUESTIONS = [
  "Trường được thành lập vào năm nào?",
  "Sinh viên năm cuối có cần đủ 14 tín chỉ để xét học bổng không?",
  "Sinh viên chương trình đại trà được đăng ký tối đa mấy tín chỉ?",
  "Điểm rèn luyện có dùng để xét tốt nghiệp không?",
];

const API_BASE = "/api/v1/chat/ask";

function getFilename(source: string) {
  return source.split(/[\\/]/).pop() ?? source;
}

function parseAnswerWithCitations(answer: string): AnswerPart[] {
  try {
    const citationRegex =
      /\[Nguồn:\s*page\s+(\d+),\s*source\s+([^,\]]+),\s*chunk_id\s+[^\]]+\]/gi;
    const parts: AnswerPart[] = [];
    let lastIndex = 0;
    let citationIndex = 1;
    let match: RegExpExecArray | null;

    while ((match = citationRegex.exec(answer)) !== null) {
      const [rawCitation, pageText, source] = match;

      if (match.index > lastIndex) {
        parts.push({
          type: "text",
          text: answer.slice(lastIndex, match.index),
        });
      }

      parts.push({
        type: "citation",
        citationIndex,
        source: source.trim(),
        page: Number(pageText),
      });

      citationIndex += 1;
      lastIndex = match.index + rawCitation.length;
    }

    if (lastIndex < answer.length) {
      parts.push({ type: "text", text: answer.slice(lastIndex) });
    }

    return parts.length > 0 ? parts : [{ type: "text", text: answer }];
  } catch {
    return [{ type: "text", text: answer }];
  }
}

// ─── Sub-components ───────────────────────────────────────────────────────────

function SourceCard({ source, index }: { source: Source; index: number }) {
  const [expanded, setExpanded] = useState(false);
  const filename = getFilename(source.source);

  return (
    <div className="border border-slate-200 rounded-lg bg-white overflow-hidden">
      <div className="flex items-start gap-3 px-4 py-3">
        <span className="flex-shrink-0 w-6 h-6 rounded-full bg-blue-600 text-white text-xs font-bold flex items-center justify-center mt-0.5">
          {index}
        </span>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-slate-800 truncate" title={filename}>
            {filename}
          </p>
          <div className="flex items-center gap-3 mt-1">
            <span className="text-xs text-slate-500">
              Page&nbsp;<span className="font-medium text-slate-700">{source.page}</span>
            </span>
          </div>
        </div>
        {source.text && (
          <button
            onClick={() => setExpanded((v) => !v)}
            className="flex-shrink-0 text-xs text-blue-600 hover:text-blue-800 font-medium transition-colors"
            aria-expanded={expanded}
          >
            {expanded ? "Hide" : "Preview"}
          </button>
        )}
      </div>

      {source.text && expanded && (
        <div className="border-t border-slate-100 px-4 py-3 bg-slate-50">
          <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">
            Retrieved context
          </p>
          <p className="text-sm text-slate-700 leading-relaxed whitespace-pre-wrap">
            {source.text}
          </p>
        </div>
      )}
    </div>
  );
}

function LoadingDots() {
  return (
    <span className="inline-flex gap-1 ml-1">
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          className="w-1.5 h-1.5 rounded-full bg-blue-400 animate-bounce"
          style={{ animationDelay: `${i * 0.15}s` }}
        />
      ))}
    </span>
  );
}

function CitationButton({
  citationIndex,
  source,
  page,
}: {
  citationIndex: number;
  source: string;
  page: number;
}) {
  const filename = getFilename(source);

  return (
    <span className="relative inline-flex group align-baseline">
      <button
        type="button"
        className="mx-0.5 inline-flex items-center rounded-full bg-blue-50 px-1.5 py-0.5 text-[11px] font-semibold leading-none text-blue-700 ring-1 ring-inset ring-blue-200 transition-colors hover:bg-blue-100 hover:text-blue-800"
        aria-label={`${filename}, page ${page}`}
      >
        [{citationIndex}]
      </button>
      <span className="pointer-events-none absolute bottom-full left-1/2 z-20 mb-2 hidden w-max max-w-[240px] -translate-x-1/2 rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 shadow-lg group-hover:block">
        <span className="block truncate">
          {filename} · page {page}
        </span>
      </span>
    </span>
  );
}

function AnswerText({ answer }: { answer: string }) {
  const parts = parseAnswerWithCitations(answer);

  return (
    <p className="text-sm text-slate-800 leading-relaxed whitespace-pre-wrap">
      {parts.map((part, index) => {
        if (part.type === "text") {
          return <span key={`text-${index}`}>{part.text}</span>;
        }

        return (
          <CitationButton
            key={`citation-${index}`}
            citationIndex={part.citationIndex}
            source={part.source}
            page={part.page}
          />
        );
      })}
    </p>
  );
}

// ─── Main Page ────────────────────────────────────────────────────────────────

export default function Home() {
  const [query, setQuery] = useState("");
  const [response, setResponse] = useState<ChatResponse | null>(null);
  const [loadingStage, setLoadingStage] = useState<LoadingStage>(null);
  const [error, setError] = useState<string | null>(null);

  const isLoading = loadingStage !== null;

  const handleAsk = useCallback(async (q?: string) => {
    const finalQuery = (q ?? query).trim();
    if (!finalQuery) return;

    setError(null);
    setResponse(null);
    setLoadingStage("searching");

    try {
      // Simulate a brief "searching" phase before generating
      const searchTimer = setTimeout(() => setLoadingStage("generating"), 1200);

      const res = await fetch(
        `${API_BASE}?q=${encodeURIComponent(finalQuery)}`
      );

      clearTimeout(searchTimer);

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}: ${res.statusText}`);
      }

      const data: ChatResponse = await res.json();
      setResponse(data);
    } catch {
      setError(
        "Could not connect to the backend. Make sure FastAPI is running on localhost:8000."
      );
    } finally {
      setLoadingStage(null);
    }
  }, [query]);

  const handleChipClick = (q: string) => {
    setQuery(q);
    handleAsk(q);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
      e.preventDefault();
      handleAsk();
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 font-sans">
      {/* ── Header ── */}
      <header className="bg-white border-b border-slate-200 px-6 py-4">
        <div className="max-w-6xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center">
              <svg viewBox="0 0 24 24" className="w-4 h-4 text-white fill-none stroke-current stroke-2">
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-3-3v6M4 6h16M4 18h16" />
              </svg>
            </div>
            <span className="text-lg font-bold tracking-tight text-slate-900">RAGUS</span>
          </div>
          <a
            href="/upload"
            className="text-sm text-slate-500 hover:text-blue-600 transition-colors font-medium"
          >
            Upload documents →
          </a>
        </div>
      </header>

      {/* ── Body ── */}
      <main className="max-w-6xl mx-auto px-4 py-10">
        <div className="grid grid-cols-1 lg:grid-cols-5 gap-8">

          {/* ── Left column ── */}
          <div className="lg:col-span-2 flex flex-col gap-6">

            {/* Intro */}
            <div>
              <h1 className="text-3xl font-extrabold tracking-tight text-slate-900 leading-tight">
                RAGUS
              </h1>
              <p className="mt-1 text-slate-500 text-sm leading-relaxed">
                OCR-based Vietnamese RAG for university documents.
                Ask questions grounded in indexed regulations, scholarships, and training rules.
              </p>
            </div>

            {/* Input card */}
            <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
              <label
                htmlFor="query-input"
                className="block text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2"
              >
                Your question
              </label>
              <textarea
                id="query-input"
                rows={4}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask about university regulations, scholarships, tuition, training rules..."
                disabled={isLoading}
                className="w-full resize-none rounded-lg border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-60 transition"
              />
              <p className="text-xs text-slate-400 mt-1 mb-3">
                Press <kbd className="bg-slate-100 border border-slate-200 rounded px-1 py-0.5 font-mono text-[10px]">⌘ Enter</kbd> to submit
              </p>
              <button
                onClick={() => handleAsk()}
                disabled={isLoading || !query.trim()}
                className="w-full bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white text-sm font-semibold rounded-lg py-2.5 transition-colors"
              >
                {isLoading ? (
                  <span className="flex items-center justify-center gap-2">
                    <svg className="w-4 h-4 animate-spin" viewBox="0 0 24 24" fill="none">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
                    </svg>
                    Processing…
                  </span>
                ) : (
                  "Ask RAGUS"
                )}
              </button>
            </div>

            {/* Example questions */}
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">
                Example questions
              </p>
              <div className="flex flex-col gap-2">
                {EXAMPLE_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    onClick={() => handleChipClick(q)}
                    disabled={isLoading}
                    className="text-left text-sm text-slate-700 bg-white border border-slate-200 rounded-lg px-3 py-2 hover:border-blue-400 hover:text-blue-700 hover:bg-blue-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* ── Right column ── */}
          <div className="lg:col-span-3 flex flex-col gap-6">

            {/* Answer card */}
            <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
              <div className="px-5 py-3 border-b border-slate-100 flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">
                  Answer
                </span>
                {response && (
                  <span className="text-xs text-slate-400">
                    {response.sources.length} source{response.sources.length !== 1 ? "s" : ""}
                  </span>
                )}
              </div>
              <div className="px-5 py-4 min-h-[120px]">
                {/* Loading */}
                {isLoading && (
                  <div className="flex flex-col gap-3">
                    <div className="flex items-center gap-2 text-sm text-blue-600">
                      {loadingStage === "searching" ? (
                        <>
                          <svg className="w-4 h-4 animate-spin flex-shrink-0" viewBox="0 0 24 24" fill="none">
                            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
                          </svg>
                          <span>Searching indexed documents</span>
                          <LoadingDots />
                        </>
                      ) : (
                        <>
                          <svg className="w-4 h-4 animate-spin flex-shrink-0" viewBox="0 0 24 24" fill="none">
                            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
                          </svg>
                          <span>Generating grounded answer</span>
                          <LoadingDots />
                        </>
                      )}
                    </div>
                    <div className="space-y-2 mt-1">
                      {[80, 95, 65].map((w, i) => (
                        <div
                          key={i}
                          className="h-3 bg-slate-100 rounded animate-pulse"
                          style={{ width: `${w}%` }}
                        />
                      ))}
                    </div>
                  </div>
                )}

                {/* Error */}
                {!isLoading && error && (
                  <div className="flex items-start gap-3 text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg p-3">
                    <svg className="w-4 h-4 mt-0.5 flex-shrink-0" viewBox="0 0 20 20" fill="currentColor">
                      <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm-.75-9.75a.75.75 0 011.5 0v3.5a.75.75 0 01-1.5 0v-3.5zm.75 6.25a.75.75 0 100-1.5.75.75 0 000 1.5z" clipRule="evenodd" />
                    </svg>
                    <span>{error}</span>
                  </div>
                )}

                {/* Answer text */}
                {!isLoading && !error && response && (
                  <AnswerText answer={response.answer} />
                )}

                {/* Empty state */}
                {!isLoading && !error && !response && (
                  <p className="text-sm text-slate-400 leading-relaxed">
                    Ask a question to retrieve grounded answers from indexed university documents.
                  </p>
                )}
              </div>
            </div>

            {/* Sources */}
            {!isLoading && response && response.sources.length > 0 && (
              <div>
                <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2 px-1">
                  Sources &amp; Retrieved Context
                </p>
                <div className="flex flex-col gap-2">
                  {response.sources.map((src, i) => (
                    <SourceCard key={src.chunk_id} source={src} index={i + 1} />
                  ))}
                </div>
              </div>
            )}

            {/* No sources note */}
            {!isLoading && response && response.sources.length === 0 && (
              <div className="text-sm text-slate-400 text-center py-4">
                No source documents were retrieved for this answer.
              </div>
            )}
          </div>
        </div>
      </main>

      {/* ── Footer ── */}
      <footer className="border-t border-slate-200 mt-16 py-6 text-center text-xs text-slate-400">
        RAGUS · OCR-based Vietnamese RAG · University Document QA
      </footer>
    </div>
  );
}
