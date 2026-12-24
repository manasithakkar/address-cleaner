import { useEffect, useState, type FormEvent } from "react";
import { clean, cleanFile, history, type Result } from "./api";

const field =
  "w-full rounded border border-slate-300 bg-white p-2";

const button =
  "rounded bg-blue-700 px-4 py-2 font-medium text-white disabled:opacity-50";

export default function App() {
  const [address, setAddress] = useState("");
  const [city, setCity] = useState("");
  const [method, setMethod] = useState<"rules" | "ai">("rules");
  const [result, setResult] = useState<Result>();
  const [recent, setRecent] = useState<Result[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run(task: () => Promise<void>) {
    setBusy(true);
    setError("");

    try {
      await task();
    } catch (error) {
      setError((error as Error).message);
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    run(async () => {
      setRecent(await history());
    });
  }, []);

  function submit(event: FormEvent) {
    event.preventDefault();

    run(async () => {
      setResult(
        await clean({
          address,
          city: city || null,
          method,
        })
      );

      setRecent(await history());
    });
  }

  function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const form = new FormData(event.currentTarget);

    run(async () => {
      const file = await cleanFile(form);
      const url = URL.createObjectURL(file);
      const link = document.createElement("a");

      link.href = url;
      link.download = "cleaned_addresses.csv";
      link.click();

      URL.revokeObjectURL(url);
    });
  }

  return (
    <main className="mx-auto max-w-3xl space-y-8 p-6 text-slate-900">
      <h1 className="text-3xl font-bold">Address Cleaner</h1>

      {error && (
        <p role="alert" className="rounded bg-red-50 p-3 text-red-800">
          {error}
        </p>
      )}

      <form onSubmit={submit} className="space-y-3">
        <label className="block">
          Street address
          <input
            className={field}
            required
            maxLength={300}
            value={address}
            onChange={(event) => setAddress(event.target.value)}
            placeholder="45 n king rd #2"
          />
        </label>

        <label className="block">
          City (optional, enables map check)
          <input
            className={field}
            maxLength={100}
            value={city}
            onChange={(event) => setCity(event.target.value)}
          />
        </label>

        <label className="block">
          Method
          <select
            className={field}
            value={method}
            onChange={(event) =>
              setMethod(event.target.value as "rules" | "ai")
            }
          >
            <option value="rules">Rules</option>
            <option value="ai">AI (Ollama)</option>
          </select>
        </label>

        <button className={button} disabled={busy}>
          {busy ? "Working…" : "Clean address"}
        </button>
      </form>

      {result && (
        <section aria-live="polite" className="border-l-4 border-blue-700 pl-4">
          <p className="text-slate-500 line-through">
            {result.original_address}
          </p>

          <p className="text-2xl font-semibold">
            {result.normalized.formatted_address || "No street found"}
          </p>

          <p>
            Method: {result.method}. Confidence:{" "}
            {Math.round(result.confidence * 100)}%. Map check:{" "}
            {result.geocoding.status.replace(/_/g, " ")}.
          </p>

          {result.geocoding.display_name && (
            <p className="text-slate-600">
              {result.geocoding.display_name}
            </p>
          )}

          <ul className="text-amber-800">
            {result.normalized.warnings.map((warning) => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </section>
      )}

      <form onSubmit={upload} className="space-y-3">
        <h2 className="text-xl font-semibold">Clean a CSV file</h2>

        <input type="file" name="file" accept=".csv" required />

        <label className="block">
          Address column name
          <input
            className={field}
            name="column"
            defaultValue="address"
            required
          />
        </label>

        <button className={button} disabled={busy}>
          Clean and download
        </button>
      </form>

      <section>
        <h2 className="text-xl font-semibold">Recent addresses</h2>

        {recent.length === 0 && (
          <p>Nothing yet. Clean an address to start your history.</p>
        )}

        <ul className="divide-y divide-slate-200">
          {recent.map((record) => (
            <li key={record.id} className="py-2">
              {record.original_address}{" "}
              <span className="text-slate-500">became</span>{" "}
              {record.normalized.formatted_address}
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}