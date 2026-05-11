import Link from "next/link";

export default function UploadPage() {
  return (
    <main className="mx-auto min-h-screen max-w-3xl p-6">
      <header className="mb-8 flex items-center justify-between">
        <h1 className="text-2xl font-bold">Upload Documents</h1>
        <Link className="rounded border border-slate-300 px-4 py-2 text-sm" href="/">
          Back to Chat
        </Link>
      </header>

      <section className="rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
        <p className="mb-4 text-sm text-slate-600">
          TODO: Connect this form to backend ingestion endpoint.
        </p>
        <input className="mb-4 block w-full rounded border border-slate-300 p-2" type="file" />
        <button className="rounded bg-emerald-600 px-4 py-2 text-white" type="button">
          Upload
        </button>
      </section>
    </main>
  );
}
