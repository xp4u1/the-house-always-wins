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
        setStatus({ state: "error", message: "Could not reach the server." }),
      );
  }, [sessionId]);

  return (
    <main className="p-4">
      {status.state === "loading" && <p>Checking your balance...</p>}
      {status.state === "open" && <p>{status.flag}</p>}
      {status.state === "error" && <p>{status.message}</p>}
    </main>
  );
}
