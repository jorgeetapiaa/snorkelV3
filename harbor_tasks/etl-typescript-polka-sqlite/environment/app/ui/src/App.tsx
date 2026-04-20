import { useEffect, useMemo, useState } from "react";
import { CSV_URL } from "./config";
import { parseCsv, ParsedCsv } from "./csv";

type Status = "loading" | "ready" | "error" | "not-configured";

const ID_COLUMN = "user_id";

function App(): JSX.Element {
  const [status, setStatus] = useState<Status>("loading");
  const [data, setData] = useState<ParsedCsv>({ header: [], rows: [] });
  const [errorMessage, setErrorMessage] = useState<string>("");

  useEffect(() => {
    if (!CSV_URL || CSV_URL === "TODO") {
      setStatus("not-configured");
      return;
    }

    let cancelled = false;
    setStatus("loading");

    fetch(CSV_URL)
      .then((resp) => {
        if (!resp.ok) {
          throw new Error(`HTTP ${resp.status}`);
        }
        return resp.text();
      })
      .then((text) => {
        if (cancelled) return;
        const parsed = parseCsv(text);
        setData(parsed);
        setStatus("ready");
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setErrorMessage(err instanceof Error ? err.message : String(err));
        setStatus("error");
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const idIndex = useMemo(
    () => data.header.indexOf(ID_COLUMN),
    [data.header]
  );

  return (
    <main className="app">
      <h1>User Activity</h1>
      <p>
        Status: <span data-testid="status">{status}</span>
      </p>
      <p>
        Rows: <span data-testid="row-count">{data.rows.length}</span>
      </p>
      {status === "error" && (
        <p data-testid="error-message">{errorMessage}</p>
      )}
      {status === "not-configured" && (
        <p data-testid="hint">
          Set CSV_URL in src/config.ts to the Polka endpoint that serves
          user_activity.csv.
        </p>
      )}
      {status === "ready" && data.header.length > 0 && (
        <table data-testid="activity-table">
          <thead>
            <tr>
              {data.header.map((col) => (
                <th key={col} data-testid={`header-${col}`}>
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.rows.map((row) => {
              const userId = idIndex >= 0 ? row[idIndex] : "";
              return (
                <tr key={userId} data-testid={`row-${userId}`}>
                  {row.map((cell, j) => {
                    const col = data.header[j];
                    return (
                      <td
                        key={col}
                        data-testid={`cell-${userId}-${col}`}
                      >
                        {cell}
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </main>
  );
}

export default App;
