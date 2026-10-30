import { useEffect, useState } from "react";
import { useSession } from "../session";

type Status =
  | { state: "loading" }
  | { state: "open"; flag: string }
  | { state: "error"; message: string };

export default function Vip() {
  const { session } = useSession();
  const sessionId = session?.session_id;
  const [status, setStatus] = useState<Status>({ state: "loading" });

  useEffect(() => {
    if (!sessionId) return;
    fetch(`/api/vip/${encodeURIComponent(sessionId)}`)
      .then(async (response) => {
        const body = await response.json();
        if (!response.ok)
          return setStatus({ state: "error", message: body.detail });
        const { flag } = body;
        setStatus({ state: "open", flag });
      })
      .catch(() =>
        setStatus({ state: "error", message: "Could not reach the server." })
      );
  }, [sessionId]);

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-6 p-4">
      <h1 className="text-4xl font-bold">VIP Section</h1>
      {status.state === "loading" && (
        <p className="text-lg">Checking your balance...</p>
      )}
      {status.state === "open" && (
        <p className="text-lg font-semibold">{status.flag}</p>
      )}
      {status.state === "error" && (
        <p className="text-lg text-red-600">{status.message}</p>
      )}
    </main>
  );
}
