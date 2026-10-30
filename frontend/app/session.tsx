import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

const STORAGE_KEY = "casino-session";

export type Session = { session_id: string; balance: number };

type SessionContextValue = {
  session: Session | null;
  setBalance: (balance: number) => void;
};

const SessionContext = createContext<SessionContextValue | null>(null);

// localStorage can be blocked (private mode, disabled site data), so fall back to no saved session.
function loadSession(): Session | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as Session) : null;
  } catch {
    return null;
  }
}

function saveSession(session: Session) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
  } catch {
    // Without storage the session lasts until a reload, which is acceptable.
  }
}

export function SessionProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);

  // Runs only in the browser: the server render has no localStorage and no session yet.
  useEffect(() => {
    // A cached session is kept only if the server still knows it; its balance is the server's.
    const restore = async (saved: Session) => {
      const res = await fetch(
        `/api/balance/${encodeURIComponent(saved.session_id)}`
      );
      if (!res.ok) return null;
      const { balance } = (await res.json()) as { balance: number };
      return { ...saved, balance };
    };
    const saved = loadSession();
    (saved ? restore(saved).catch(() => null) : Promise.resolve(null))
      .then(async (restored) => {
        if (restored) return setSession(restored);
        const res = await fetch("/api/session", { method: "POST" });
        setSession((await res.json()) as Session);
      })
      .catch(console.error);
  }, []);

  useEffect(() => {
    if (session) saveSession(session);
  }, [session]);

  const value = useMemo(
    () => ({
      session,
      setBalance: (balance: number) =>
        setSession((current) => current && { ...current, balance }),
    }),
    [session]
  );

  return <SessionContext value={value}>{children}</SessionContext>;
}

export function useSession() {
  const context = useContext(SessionContext);
  if (!context)
    throw new Error("useSession must be used inside SessionProvider");
  return context;
}
