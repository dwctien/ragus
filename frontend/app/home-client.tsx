"use client";

import ReactMarkdown, { type Components } from "react-markdown";
import { useState, useCallback, useEffect } from "react";

// ─── Types ────────────────────────────────────────────────────────────────────

interface Source {
  source: string;
  page: number;
  chunk_id: string;
  text?: string;
  rank?: number;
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

type CitationMap = Record<string, Extract<AnswerPart, { type: "citation" }>>;

// ─── Constants ────────────────────────────────────────────────────────────────

const EXAMPLE_QUESTIONS = [
  "Tôi có thể liên hệ phòng công tác sinh viên như thế nào?",
  "Cách tính điểm trung bình tích lũy?",
  "Khi nào sinh viên bị buộc thôi học?",
  "Sinh viên chương trình đại trà được đăng ký tối đa mấy tín chỉ?",
  "Sinh viên có cần nộp đơn xét cấp học bổng khuyến khích học tập không?",
];

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "").replace(/\/$/, "");
const API_V1_BASE = `${API_BASE_URL}/api/v1`;
const FILES_BASE = `${API_BASE_URL}/files`;
const THEME_STORAGE_KEY = "ragus-theme";

function getStoredTheme() {
  if (typeof window === "undefined") return "light";

  const documentTheme = document.documentElement.dataset.theme;
  const localTheme = window.localStorage.getItem(THEME_STORAGE_KEY);
  const cookieTheme = document.cookie
    .split("; ")
    .find((cookie) => cookie.startsWith(`${THEME_STORAGE_KEY}=`))
    ?.split("=")[1];

  return documentTheme === "dark" || localTheme === "dark" || cookieTheme === "dark" ? "dark" : "light";
}

function storeTheme(theme: "dark" | "light") {
  if (typeof window === "undefined") return;

  window.localStorage.setItem(THEME_STORAGE_KEY, theme);
  document.cookie = `${THEME_STORAGE_KEY}=${theme}; path=/; max-age=31536000; SameSite=Lax`;
}

function getInitialDarkMode() {
  const theme = getStoredTheme();

  applyTheme(theme);

  return theme === "dark";
}

function applyTheme(theme: "dark" | "light") {
  if (typeof document === "undefined") return;

  document.documentElement.dataset.theme = theme;
  document.documentElement.style.colorScheme = theme;
}

function getFilename(source: string) {
  const filename = source.split(/[\\/]/).pop() ?? source;

  return filename
    .replace(/^\s*\d+\s*,\s*/i, "")
    .replace(/^(?:tài\s*liệu|tai\s*lieu)[\s:_-]+/i, "")
    .trim();
}

function getDisplayFilename(source: string) {
  return getFilename(source);
}

function getSourcePdfUrl(source: string) {
  return `${FILES_BASE}/${encodeURIComponent(getFilename(source))}`;
}

function cn(...classes: Array<string | false | null | undefined>) {
  return classes.filter(Boolean).join(" ");
}

function removeSourceDetails(text: string) {
  return text.replace(/\[Nguồn:[^\]]+\]/gi, "").replace(/\n{3,}/g, "\n\n");
}

function parseAnswerWithCitations(answer: string): AnswerPart[] {
  try {
    const citationRegex =
      /\[Nguồn:\s*(?:page|trang)\s+(\d+)(?:\s*[-–]\s*\d+)?,\s*(?:source\s*[:=]?\s*)?(?:\d+\s*,\s*)?(.+?)(?:,\s*chunk_id\s*[:=]?\s*[^\]]+)?\]/gi;
    const parts: AnswerPart[] = [];
    const citationIndexes = new Map<string, number>();
    let lastIndex = 0;
    let match: RegExpExecArray | null;

    while ((match = citationRegex.exec(answer)) !== null) {
      const [rawCitation, pageText, source] = match;
      const sourceText = source.trim();
      const page = Number(pageText);
      const citationKey = `${getFilename(sourceText).toLowerCase()}::${page}`;
      let citationIndex = citationIndexes.get(citationKey);

      if (match.index > lastIndex) {
        parts.push({
          type: "text",
          text: removeSourceDetails(answer.slice(lastIndex, match.index)),
        });
      }

      if (!citationIndex) {
        citationIndex = citationIndexes.size + 1;
        citationIndexes.set(citationKey, citationIndex);
      }

      parts.push({
        type: "citation",
        citationIndex,
        source: sourceText,
        page,
      });

      lastIndex = match.index + rawCitation.length;
    }

    if (lastIndex < answer.length) {
      parts.push({ type: "text", text: removeSourceDetails(answer.slice(lastIndex)) });
    }

    return parts.length > 0 ? parts : [{ type: "text", text: answer }];
  } catch {
    return [{ type: "text", text: removeSourceDetails(answer) }];
  }
}

function getCitationSources(answer: string): Array<Pick<Source, "source" | "page">> {
  const parts = parseAnswerWithCitations(answer);
  const seen = new Set<string>();
  const citations: Array<Pick<Source, "source" | "page">> = [];

  parts.forEach((part) => {
    if (part.type !== "citation") return;

    const filename = getFilename(part.source);
    const key = `${filename.toLowerCase()}::${part.page}`;

    if (seen.has(key)) return;

    seen.add(key);
    citations.push({
      source: part.source,
      page: part.page,
    });
  });

  return citations;
}

function prepareAnswerMarkdown(answer: string) {
  const parts = parseAnswerWithCitations(answer);
  const citations: CitationMap = {};
  let markdown = "";

  parts.forEach((part, index) => {
    if (part.type === "text") {
      markdown += part.text;
      return;
    }

    const id = String(index);
    citations[id] = part;
    markdown += `\`citation:${id}\``;
  });

  return { markdown, citations };
}

// ─── Sub-components ───────────────────────────────────────────────────────────

function SourceListItem({
  source,
  index,
  isDarkMode,
}: {
  source: Pick<Source, "source" | "page">;
  index: number;
  isDarkMode: boolean;
}) {
  const filename = getFilename(source.source);
  const displayFilename = getDisplayFilename(source.source);

  return (
    <div
      className={cn(
        "flex items-center gap-3 rounded-lg border px-3 py-2",
        isDarkMode ? "border-slate-700 bg-slate-900" : "border-slate-200 bg-white"
      )}
    >
      <span className="flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full bg-blue-600 text-xs font-bold text-white">
        {index}
      </span>
      <p
        className={cn(
          "min-w-0 flex-1 truncate text-sm",
          isDarkMode ? "text-slate-200" : "text-slate-700"
        )}
        title={`${displayFilename} · page ${source.page}`}
      >
        <a
          href={getSourcePdfUrl(source.source)}
          target="_blank"
          rel="noopener noreferrer"
          className={cn(
            "font-medium underline-offset-2 hover:underline",
            isDarkMode ? "text-blue-300 hover:text-blue-200" : "text-blue-700 hover:text-blue-800"
          )}
        >
          {displayFilename}
        </a>
        <span className={cn("mx-1.5", isDarkMode ? "text-slate-500" : "text-slate-400")}>·</span>
        <span className={isDarkMode ? "text-slate-400" : "text-slate-500"}>page {source.page}</span>
      </p>
    </div>
  );
}

function RetrievalChunkCard({
  source,
  index,
  isDarkMode,
}: {
  source: Source;
  index: number;
  isDarkMode: boolean;
}) {
  const filename = getFilename(source.source);
  const displayFilename = getDisplayFilename(source.source);
  const rank = source.rank ?? index;
  const preview = source.text?.trim();

  return (
    <div
      className={cn(
        "rounded-lg border px-4 py-3",
        isDarkMode ? "border-slate-800 bg-slate-950" : "border-slate-200 bg-slate-50"
      )}
    >
      <div className="grid gap-2 text-xs sm:grid-cols-2">
        <div>
          <span className={isDarkMode ? "text-slate-500" : "text-slate-400"}>rank</span>
          <span className={cn("ml-2 font-semibold", isDarkMode ? "text-slate-200" : "text-slate-700")}>
            {rank}
          </span>
        </div>
        <div className="min-w-0">
          <span className={isDarkMode ? "text-slate-500" : "text-slate-400"}>source</span>
          <span
            className={cn("ml-2 font-semibold", isDarkMode ? "text-slate-200" : "text-slate-700")}
            title={displayFilename}
          >
            {displayFilename}
          </span>
        </div>
        <div>
          <span className={isDarkMode ? "text-slate-500" : "text-slate-400"}>page</span>
          <span className={cn("ml-2 font-semibold", isDarkMode ? "text-slate-200" : "text-slate-700")}>
            {source.page}
          </span>
        </div>
        <div className="min-w-0">
          <span className={isDarkMode ? "text-slate-500" : "text-slate-400"}>chunk_id</span>
          <span
            className={cn("ml-2 break-all font-mono text-[11px]", isDarkMode ? "text-slate-300" : "text-slate-600")}
            title={source.chunk_id}
          >
            {source.chunk_id}
          </span>
        </div>
      </div>

      {preview && (
        <p
          className={cn(
            "mt-3 line-clamp-3 whitespace-pre-wrap text-sm leading-relaxed",
            isDarkMode ? "text-slate-300" : "text-slate-700"
          )}
        >
          {preview}
        </p>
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
  isDarkMode,
}: {
  citationIndex: number;
  source: string;
  page: number;
  isDarkMode: boolean;
}) {
  const filename = getFilename(source);

  return (
    <span className="relative inline-flex align-baseline">
      <button
        type="button"
        className={cn(
          "mx-0.5 inline-flex h-5 w-5 items-center justify-center rounded-full text-[11px] font-semibold leading-none ring-1 ring-inset transition-colors",
          isDarkMode
            ? "bg-blue-950 text-blue-200 ring-blue-800 hover:bg-blue-900 hover:text-blue-100"
            : "bg-blue-50 text-blue-700 ring-blue-200 hover:bg-blue-100 hover:text-blue-800"
        )}
        aria-label={`${filename}, page ${page}`}
      >
        {citationIndex}
      </button>
    </span>
  );
}

function AnswerText({ answer, isDarkMode }: { answer: string; isDarkMode: boolean }) {
  const { markdown, citations } = prepareAnswerMarkdown(answer);
  const markdownComponents: Components = {
    p: ({ children }) => (
      <p className={cn("mb-3 whitespace-pre-line text-sm leading-7 last:mb-0", isDarkMode ? "text-slate-200" : "text-neutral-800")}>
        {children}
      </p>
    ),
    ul: ({ children }) => (
      <ul className="mb-3 list-disc space-y-1 pl-6 text-sm last:mb-0">
        {children}
      </ul>
    ),
    ol: ({ children }) => (
      <ol className="mb-3 list-decimal space-y-1 pl-6 text-sm last:mb-0">
        {children}
      </ol>
    ),
    li: ({ children }) => (
      <li className={cn("leading-7", isDarkMode ? "text-slate-200" : "text-neutral-800")}>
        {children}
      </li>
    ),
    strong: ({ children }) => (
      <strong className={cn("font-semibold", isDarkMode ? "text-slate-100" : "text-neutral-900")}>
        {children}
      </strong>
    ),
    em: ({ children }) => <em className="italic">{children}</em>,
    h1: ({ children }) => (
      <h1 className={cn("mb-2 mt-4 text-xl font-semibold", isDarkMode ? "text-slate-100" : "text-neutral-900")}>
        {children}
      </h1>
    ),
    h2: ({ children }) => (
      <h2 className={cn("mb-2 mt-4 text-lg font-semibold", isDarkMode ? "text-slate-100" : "text-neutral-900")}>
        {children}
      </h2>
    ),
    h3: ({ children }) => (
      <h3 className={cn("mb-2 mt-4 text-base font-semibold", isDarkMode ? "text-slate-100" : "text-neutral-900")}>
        {children}
      </h3>
    ),
    h4: ({ children }) => (
      <h4 className={cn("mb-2 mt-4 text-sm font-semibold", isDarkMode ? "text-slate-100" : "text-neutral-900")}>
        {children}
      </h4>
    ),
    br: () => <br />,
    code: ({ children }) => {
      const value = String(children);

      if (value.startsWith("citation:")) {
        const citation = citations[value.slice("citation:".length)];

        if (citation) {
          return (
            <CitationButton
              citationIndex={citation.citationIndex}
              source={citation.source}
              page={citation.page}
              isDarkMode={isDarkMode}
            />
          );
        }
      }

      return (
        <code className={cn("rounded px-1 py-0.5 text-[0.9em]", isDarkMode ? "bg-slate-800 text-slate-100" : "bg-slate-100 text-neutral-900")}>
          {children}
        </code>
      );
    },
    a: ({ href, children }) => {
      return (
        <a
          href={href}
          target="_blank"
          rel="noopener noreferrer"
          className={cn(
            "font-medium underline underline-offset-2",
            isDarkMode ? "text-blue-300 hover:text-blue-200" : "text-blue-700 hover:text-blue-800"
          )}
        >
          {children}
        </a>
      );
    },
  };

  return (
    // LLM responses already contain lightweight markdown formatting, so render it safely without raw HTML.
    <div className="text-sm">
      <ReactMarkdown components={markdownComponents}>{markdown}</ReactMarkdown>
    </div>
  );
}

// ─── Main Page ────────────────────────────────────────────────────────────────

export default function HomeClient({ initialTheme }: { initialTheme: "dark" | "light" }) {
  const [query, setQuery] = useState("");
  const [response, setResponse] = useState<ChatResponse | null>(null);
  const [loadingStage, setLoadingStage] = useState<LoadingStage>(null);
  const [error, setError] = useState<string | null>(null);
  const [isDarkMode, setIsDarkMode] = useState(initialTheme === "dark");

  const isLoading = loadingStage !== null;

  useEffect(() => {
    const theme = getStoredTheme();
    setIsDarkMode(theme === "dark");
    storeTheme(theme);
    applyTheme(theme);
  }, []);

  const handleThemeToggle = () => {
    const nextTheme = isDarkMode ? "light" : "dark";

    storeTheme(nextTheme);
    applyTheme(nextTheme);
    setIsDarkMode(nextTheme === "dark");
  };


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
        `${API_V1_BASE}/chat/ask?q=${encodeURIComponent(finalQuery)}`,
        { cache: "no-store" }
      );

      clearTimeout(searchTimer);

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}: ${res.statusText}`);
      }

      const data: ChatResponse = await res.json();
      setResponse(data);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Unknown error";
      setError(`Could not get an answer from the backend. ${message}`);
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

  const citedSources = response ? getCitationSources(response.answer) : [];

  return (
    <div className={cn("min-h-screen font-sans transition-colors", isDarkMode ? "bg-slate-950" : "bg-slate-50")}>
      {/* ── Header ── */}
      <header
        className={cn(
          "border-b px-6 py-4 transition-colors",
          isDarkMode ? "border-slate-800 bg-slate-950" : "border-slate-200 bg-white"
        )}  
      >
        <div className="max-w-6xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-600">
              <svg viewBox="0 0 640 512" className="h-6 w-7 text-white" fill="currentColor" aria-hidden="true">
                <path d="M320 0c17.7 0 32 14.3 32 32v64h120c39.8 0 72 32.2 72 72v272c0 39.8-32.2 72-72 72H168c-39.8 0-72-32.2-72-72V168c0-39.8 32.2-72 72-72h120V32c0-17.7 14.3-32 32-32zM208 384c-8.8 0-16 7.2-16 16s7.2 16 16 16h224c8.8 0 16-7.2 16-16s-7.2-16-16-16H208zm-16-96a48 48 0 1 0 0-96 48 48 0 1 0 0 96zm304-48a48 48 0 1 0-96 0 48 48 0 1 0 96 0zM32 224c17.7 0 32 14.3 32 32v128c0 17.7-14.3 32-32 32S0 401.7 0 384V256c0-17.7 14.3-32 32-32zm576 0c17.7 0 32 14.3 32 32v128c0 17.7-14.3 32-32 32s-32-14.3-32-32V256c0-17.7 14.3-32 32-32z" />
              </svg>
            </div>
            <div className="flex flex-col leading-tight">
              <span
                className={cn(
                  "text-xl font-black tracking-tight",
                  isDarkMode ? "text-slate-100" : "text-slate-900"
                )}
              >
                RAGUS
              </span>
              <span className={cn("text-xs sm:text-sm", isDarkMode ? "text-slate-400" : "text-slate-500")}>
                AI-powered Q&A for University of Science, VNU-HCM
              </span>
            </div>
          </div>
          <button
            type="button"
            onClick={handleThemeToggle}
            className={cn(
              "relative inline-flex h-8 w-14 items-center rounded-full border p-1 shadow-sm transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2",
              isDarkMode
                ? "border-blue-400 bg-blue-600 focus-visible:ring-offset-slate-950"
                : "border-slate-400 bg-slate-200 focus-visible:ring-offset-white"
            )}
            aria-pressed={isDarkMode}
            aria-label="Toggle dark mode"
          >
            <span
              className={cn(
                "inline-flex h-6 w-6 items-center justify-center rounded-full bg-white text-xs font-semibold shadow transition-transform",
                isDarkMode ? "translate-x-6 text-blue-700" : "translate-x-0 text-slate-700"
              )}
            >
              {isDarkMode ? (
                <svg className="h-3 w-3" viewBox="0 0 384 512" fill="currentColor" aria-hidden="true">
                  <path d="M223.5 32c-123.5 0-224 100.3-224 224s100.5 224 224 224c60.6 0 116.6-24.2 157.4-63.4 5-4.8 6.3-12.3 3.1-18.4s-10.1-9.3-16.9-7.8c-10.2 2.2-20.9 3.4-31.8 3.4-82.8 0-150-67.2-150-150 0-64.9 41.3-120.2 99-141.1 6.5-2.4 10.8-8.6 10.5-15.6s-5-12.8-11.7-14.6C264 37.3 244.1 32 223.5 32z" />
                </svg>
              ) : (
                <svg className="h-3.5 w-3.5" viewBox="0 0 512 512" fill="currentColor" aria-hidden="true">
                  <path d="M361.5 1.2c5 2.1 8.6 6.6 9.6 11.9L391 121l107.9 19.8c5.3 1 9.8 4.6 11.9 9.6s1.5 10.7-1.6 15.2L446.9 256l62.3 90.3c3.1 4.5 3.7 10.2 1.6 15.2s-6.6 8.6-11.9 9.6L391 391l-19.8 107.9c-1 5.3-4.6 9.8-9.6 11.9s-10.7 1.5-15.2-1.6L256 446.9l-90.3 62.3c-4.5 3.1-10.2 3.7-15.2 1.6s-8.6-6.6-9.6-11.9L121 391 13.1 371.1c-5.3-1-9.8-4.6-11.9-9.6s-1.5-10.7 1.6-15.2L65.1 256 2.8 165.7c-3.1-4.5-3.7-10.2-1.6-15.2s6.6-8.6 11.9-9.6L121 121l19.8-107.9c1-5.3 4.6-9.8 9.6-11.9s10.7-1.5 15.2 1.6L256 65.1l90.3-62.3c4.5-3.1 10.2-3.7 15.2-1.6zM160 256a96 96 0 1 1 192 0 96 96 0 1 1-192 0zm224 0a128 128 0 1 0-256 0 128 128 0 1 0 256 0z" />
                </svg>
              )}
            </span>
          </button>
        </div>
      </header>

      {/* ── Body ── */}
      <main className="max-w-6xl mx-auto px-4 py-10">
        <div className="grid grid-cols-1 lg:grid-cols-5 gap-8">

          {/* ── Left column ── */}
          <div className="lg:col-span-2 flex flex-col gap-6">

            {/* Input card */}
            <div
              className={cn(
                "rounded-xl border p-4 shadow-sm transition-colors",
                isDarkMode ? "border-slate-800 bg-slate-900" : "border-slate-200 bg-white"
              )}
            >
              <label
                htmlFor="query-input"
                className={cn(
                  "mb-2 block text-xs font-bold uppercase tracking-wide",
                  isDarkMode ? "text-blue-300" : "text-blue-700"
                )}
              >
                Your question
              </label>
              <textarea
                id="query-input"
                rows={4}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask anything about University of Science, VNU-HCM..."
                disabled={isLoading}
                className={cn(
                  "mb-3 w-full resize-none rounded-lg border px-3 py-2.5 text-sm focus:border-transparent focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-60 transition",
                  isDarkMode
                    ? "border-slate-700 bg-slate-950 text-slate-100 placeholder-slate-500"
                    : "border-slate-200 bg-slate-50 text-slate-800 placeholder-slate-400"
                )}
              />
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
              <p
                className={cn(
                  "mb-2 text-xs font-bold uppercase tracking-wide",
                  isDarkMode ? "text-blue-300" : "text-blue-700"
                )}
              >
                Example questions
              </p>
              <div className="flex flex-col gap-2">
                {EXAMPLE_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    onClick={() => handleChipClick(q)}
                    disabled={isLoading}
                    className={cn(
                      "rounded-lg border px-3 py-2 text-left text-sm transition-colors disabled:cursor-not-allowed disabled:opacity-50",
                      isDarkMode
                        ? "border-slate-700 bg-slate-900 text-slate-300 hover:border-blue-500 hover:bg-slate-800 hover:text-blue-200"
                        : "border-slate-200 bg-white text-slate-700 hover:border-blue-400 hover:bg-blue-50 hover:text-blue-700"
                    )}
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
            <div
              className={cn(
                "relative z-10 overflow-visible rounded-xl border shadow-sm transition-colors",
                isDarkMode ? "border-slate-800 bg-slate-900" : "border-slate-200 bg-white"
              )}
            >
              <div
                className={cn(
                  "flex items-center justify-between border-b px-5 py-3",
                  isDarkMode ? "border-slate-800" : "border-slate-100"
                )}
              >
                <span
                  className={cn(
                    "text-xs font-bold uppercase tracking-wide",
                    isDarkMode ? "text-blue-300" : "text-blue-700"
                  )}
                >
                  Answer
                </span>
                {response && (
                  <span className={cn("text-xs", isDarkMode ? "text-slate-500" : "text-slate-400")}>
                    {citedSources.length} source{citedSources.length !== 1 ? "s" : ""}
                  </span>
                )}
              </div>
              <div className="px-5 py-4 min-h-[120px]">
                {/* Loading */}
                {isLoading && (
                  <div className="flex flex-col gap-3">
                    <div className={cn("flex items-center gap-2 text-sm", isDarkMode ? "text-blue-300" : "text-blue-600")}>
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
                          className={cn("h-3 rounded animate-pulse", isDarkMode ? "bg-slate-800" : "bg-slate-100")}
                          style={{ width: `${w}%` }}
                        />
                      ))}
                    </div>
                  </div>
                )}

                {/* Error */}
                {!isLoading && error && (
                  <div
                    className={cn(
                      "flex items-start gap-3 rounded-lg border p-3 text-sm",
                      isDarkMode
                        ? "border-red-900 bg-red-950 text-red-200"
                        : "border-red-200 bg-red-50 text-red-700"
                    )}
                  >
                    <svg className="w-4 h-4 mt-0.5 flex-shrink-0" viewBox="0 0 20 20" fill="currentColor">
                      <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm-.75-9.75a.75.75 0 011.5 0v3.5a.75.75 0 01-1.5 0v-3.5zm.75 6.25a.75.75 0 100-1.5.75.75 0 000 1.5z" clipRule="evenodd" />
                    </svg>
                    <span>{error}</span>
                  </div>
                )}

                {/* Answer text */}
                {!isLoading && !error && response && (
                  <AnswerText answer={response.answer} isDarkMode={isDarkMode} />
                )}

                {/* Empty state */}
                {!isLoading && !error && !response && (
                  <p className={cn("text-sm leading-relaxed", isDarkMode ? "text-slate-500" : "text-slate-400")}>
                    Ask a question to retrieve grounded answers from indexed university documents.
                  </p>
                )}
              </div>
            </div>

            {/* Sources */}
            {!isLoading && response && (
              <div className="flex flex-col gap-3">
                <p
                  className={cn(
                    "px-1 text-xs font-bold uppercase tracking-wide",
                    isDarkMode ? "text-blue-300" : "text-blue-700"
                  )}
                >
                  Sources
                </p>
                {citedSources.length > 0 ? (
                  <div className="flex flex-col gap-2">
                    {citedSources.map((src, i) => (
                      <SourceListItem
                        key={`${getFilename(src.source).toLowerCase()}-${src.page}`}
                        source={src}
                        index={i + 1}
                        isDarkMode={isDarkMode}
                      />
                    ))}
                  </div>
                ) : (
                  <div className={cn("rounded-lg border px-4 py-3 text-sm", isDarkMode ? "border-slate-800 bg-slate-900 text-slate-400" : "border-slate-200 bg-white text-slate-500")}>
                    No explicit source citations were found in this answer.
                  </div>
                )}

                {response.sources.length > 0 && (
                  <details
                    className={cn(
                      "rounded-lg border",
                      isDarkMode ? "border-slate-800 bg-slate-900" : "border-slate-200 bg-white"
                    )}
                  >
                    <summary
                      className={cn(
                        "cursor-pointer px-4 py-3 text-sm font-semibold",
                        isDarkMode ? "text-slate-200" : "text-slate-800"
                      )}
                    >
                      Retrieval details
                    </summary>
                    <div
                      className={cn(
                        "border-t px-4 py-4",
                        isDarkMode ? "border-slate-800" : "border-slate-100"
                      )}
                    >
                      <p className={cn("mb-3 text-sm", isDarkMode ? "text-slate-400" : "text-slate-500")}>
                        These are the top retrieved chunks used for debugging. Not all retrieved chunks are necessarily cited in the final answer.
                      </p>
                      <div className="flex flex-col gap-2">
                        {response.sources.map((src, i) => (
                          <RetrievalChunkCard
                            key={src.chunk_id || `${src.source}-${src.page}-${i}`}
                            source={src}
                            index={i + 1}
                            isDarkMode={isDarkMode}
                          />
                        ))}
                      </div>
                    </div>
                  </details>
                )}
              </div>
            )}
          </div>
        </div>
      </main>

      {/* ── Footer ── */}
      <footer
        className={cn(
          "mt-16 border-t py-6 text-center text-xs",
          isDarkMode ? "border-slate-800 text-slate-500" : "border-slate-200 text-slate-400"
        )}
      >
        RAGUS · AI-powered Q&A for University of Science, VNU-HCM
      </footer>
    </div>
  );
}
