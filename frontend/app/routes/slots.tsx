import { useEffect, useState } from "react";
import { useSession } from "../session";

type StripInfo = { symbols: string[]; window: number; reels: number };
type SpinResult = { reels: string[][]; win: number; balance: number };

// Reels land one after another, left to right.
const STOP_DELAY_MS = 400;
// How often the fake symbols change while the reels spin.
const TICK_MS = 80;

function randomColumns({ symbols, window, reels }: StripInfo) {
  return Array.from({ length: reels }, () =>
    Array.from(
      { length: window },
      () => symbols[Math.floor(Math.random() * symbols.length)],
    ),
  );
}

export default function Slots() {
  const { session, setBalance } = useSession();
  const [config, setConfig] = useState<StripInfo | null>(null);
  const [fake, setFake] = useState<string[][]>([]);
  const [result, setResult] = useState<SpinResult | null>(null);
  const [landed, setLanded] = useState(0);
  const [spinning, setSpinning] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    fetch("/api/strip")
      .then((res) => res.json() as Promise<StripInfo>)
      .then((data) => {
        setConfig(data);
        setFake(randomColumns(data));
      })
      .catch(console.error);
  }, []);

  // Fake spin: every reel flickers random symbols until it lands on the real column.
  useEffect(() => {
    if (!spinning || !config) return;
    const timer = setInterval(() => setFake(randomColumns(config)), TICK_MS);
    return () => clearInterval(timer);
  }, [spinning, config]);

  // Stop the reels one by one once the server has answered.
  useEffect(() => {
    if (!result) return;
    const timers = result.reels.map((_, index) =>
      setTimeout(
        () => {
          setLanded(index + 1);
          if (index === result.reels.length - 1) setSpinning(false);
        },
        (index + 1) * STOP_DELAY_MS,
      ),
    );
    return () => timers.forEach(clearTimeout);
  }, [result]);

  async function spin() {
    if (!session) return;
    setSpinning(true);
    setLanded(0);
    setResult(null);
    setMessage("");
    try {
      const response = await fetch(
        `/api/slot/${encodeURIComponent(session.session_id)}`,
        {
          method: "POST",
        },
      );
      const body = await response.json();
      if (!response.ok) {
        setSpinning(false);
        return setMessage(body.detail);
      }
      setBalance(body.balance);
      setResult(body);
    } catch {
      setSpinning(false);
      setMessage("Could not reach the server.");
    }
  }

  // Reels that have landed show the server's column, the others keep flickering.
  const shown = (reel: number) =>
    result && reel < landed ? result.reels[reel] : fake[reel];
  const done = result !== null && !spinning;

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-6 p-4">
      <p className="text-lg">
        Balance: €{((session?.balance ?? 0) / 100).toFixed(2)}
      </p>

      {config ? (
        <div className="flex gap-2 rounded-xl border-4 border-gray-900 p-3 dark:border-gray-100">
          {Array.from({ length: config.reels }, (_, reel) => (
            <div key={reel} className="flex flex-col gap-2">
              {shown(reel)?.map((symbol, row) => (
                <div
                  key={row}
                  className="grid size-16 place-items-center rounded-lg bg-white text-3xl text-black shadow-inner sm:size-20 sm:text-4xl"
                >
                  {symbol}
                </div>
              ))}
            </div>
          ))}
        </div>
      ) : (
        <p>Loading reels...</p>
      )}

      <button
        onClick={spin}
        disabled={!session || !config || spinning}
        className="rounded-lg bg-gray-900 px-6 py-3 text-white hover:bg-gray-700 disabled:opacity-50 dark:bg-gray-100 dark:text-gray-900 dark:hover:bg-gray-300 cursor-pointer"
      >
        {spinning ? "Spinning..." : "Spin"}
      </button>

      <p className={`h-7 text-lg ${done ? "" : "invisible"}`}>
        {result &&
          (result.win > 0
            ? `You win €${(result.win / 100).toFixed(2)}!`
            : "No win this time.")}
      </p>
      <p className={`h-7 text-red-600 ${message ? "" : "invisible"}`}>{message}</p>
    </main>
  );
}
