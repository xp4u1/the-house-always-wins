import { useEffect, useState } from "react";
import { useSession } from "../session";

type StripInfo = { symbols: string[]; window: number; reels: number };
type SpinResult = { reels: string[][]; win: number; balance: number };

// Reels land one after another, left to right.
const STOP_DELAY_MS = 400;
// How often the fake symbols change while the reels spin.
const TICK_MS = 80;
// Same rule as the backend's payout.py: a payline pays from 3 equal symbols on.
const MIN_PAYING_RUN = 3;

// Mark every cell in a paying run of equal symbols, wherever the run starts.
function winningCells(reels: string[][]) {
  const won = reels.map((column) => column.map(() => false));
  for (let row = 0; row < reels[0].length; row++) {
    let start = 0;
    for (let reel = 1; reel <= reels.length; reel++) {
      if (reel === reels.length || reels[reel][row] !== reels[start][row]) {
        if (reel - start >= MIN_PAYING_RUN)
          for (let i = start; i < reel; i++) won[i][row] = true;
        start = reel;
      }
    }
  }
  return won;
}

function randomColumns({ symbols, window, reels }: StripInfo) {
  return Array.from({ length: reels }, () =>
    Array.from(
      { length: window },
      () => symbols[Math.floor(Math.random() * symbols.length)]
    )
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
      setTimeout(() => {
        setLanded(index + 1);
        if (index === result.reels.length - 1) setSpinning(false);
      }, (index + 1) * STOP_DELAY_MS)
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
        }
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
  const won = result && done ? winningCells(result.reels) : null;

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
                  className={`grid size-16 place-items-center rounded-lg text-3xl text-black shadow-inner sm:size-20 sm:text-4xl ${
                    won?.[reel][row]
                      ? "bg-yellow-300 ring-4 ring-yellow-500"
                      : "bg-white"
                  }`}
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

      <p className={`h-7 text-lg ${spinning ? "invisible" : ""}`}>
        {result
          ? result.win > 0
            ? `You win €${(result.win / 100).toFixed(2)}!`
            : "No win this time."
          : "Line up 3, 4 or 5 identical symbols in a row to win."}
      </p>
      <p className={`h-7 text-red-600 ${message ? "" : "invisible"}`}>
        {message}
      </p>
    </main>
  );
}
