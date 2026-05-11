import Link from "next/link";

export default function HomePage() {
  return (
    <main className="mx-auto min-h-screen max-w-4xl p-6">
      <header className="mb-8 flex items-center justify-between">
        <h1 className="text-2xl font-bold">RAGUS Chat</h1>
        <Link className="rounded bg-slate-900 px-4 py-2 text-sm text-white" href="/upload">
          Go to Upload
        </Link>
      </header>

      <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
        <div className="mb-4 h-72 overflow-y-auto rounded border border-dashed border-slate-300 p-4">
          <p className="text-sm text-slate-600">TODO: Render chat messages and citation chips.</p>
        </div>

        <form className="flex gap-2">
          <input
            className="flex-1 rounded border border-slate-300 px-3 py-2"
            placeholder="Dat cau hoi ve quy che truong dai hoc..."
            type="text"
          />
          <button className="rounded bg-blue-600 px-4 py-2 text-white" type="button">
            Send
          </button>
        </form>
      </section>
    </main>
  );
}
