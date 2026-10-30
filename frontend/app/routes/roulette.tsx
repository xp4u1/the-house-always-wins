import { useEffect, useState } from "react";
import { useSession } from "../session";

type RouletteResult = {
  pocket: number;
  won: boolean;
  balance: number;
  bet: number;
};

// Same limits as the backend: stakes from 1 cent up to the table limit, pockets 0 to 36.
const TABLE_LIMIT_CENTS = 500_000;
const POCKETS = Array.from({ length: 37 }, (_, pocket) => pocket);
const RED_POCKETS = [
  1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36,
];
// The backend pays 36 times the stake, stake included, so the profit is 35 times the stake.
const PROFIT_MULTIPLIER = 35;
// How often the ball flickers to a random pocket while the wheel spins.
const TICK_MS = 80;
// Keeps the wheel turning long enough to see, even when the server answers quickly.
const MIN_SPIN_MS = 1500;

function pocketColor(pocket: number) {
  if (pocket === 0) return "bg-green-600";
  return RED_POCKETS.includes(pocket) ? "bg-red-600" : "bg-gray-900";
}

export default function Roulette() {
  const { session, setBalance } = useSession();
  const [picked, setPicked] = useState<number | null>(null);
  const [amount, setAmount] = useState("10.00");
  const [fake, setFake] = useState(0);
  const [result, setResult] = useState<RouletteResult | null>(null);
  const [spinning, setSpinning] = useState(false);
  const [message, setMessage] = useState("");

  // Fake spin: the ball flickers through random pockets until the server's pocket is shown.
  useEffect(() => {
    if (!spinning) return;
    const timer = setInterval(
      () => setFake(Math.floor(Math.random() * POCKETS.length)),
      TICK_MS
    );
    return () => clearInterval(timer);
  }, [spinning]);

  async function spin() {
    if (!session) return;
    const bet = Math.round(Number(amount) * 100);
    if (picked === null) return setMessage("Pick a number first.");
    if (!Number.isInteger(bet) || bet < 1 || bet > TABLE_LIMIT_CENTS)
      return setMessage(`Bet between €0.01 and €${TABLE_LIMIT_CENTS / 100}.`);
    if (bet > session.balance) return setMessage("Insufficient balance.");

    setSpinning(true);
    setResult(null);
    setMessage("");
    try {
      const [response] = await Promise.all([
        fetch(`/api/roulette/${encodeURIComponent(session.session_id)}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ bet, number: picked }),
        }),
        new Promise((resolve) => setTimeout(resolve, MIN_SPIN_MS)),
      ]);
      const body = await response.json();
      if (!response.ok) return setMessage(body.detail);
      setBalance(body.balance);
      setResult({ ...body, bet });
    } catch {
      setMessage("Could not reach the server.");
    } finally {
      setSpinning(false);
    }
  }

  const shownPocket = spinning ? fake : result?.pocket;

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-6 p-4">
      <p className="text-lg">
        Balance: €{((session?.balance ?? 0) / 100).toFixed(2)}
      </p>

      <div
        className={`grid size-32 place-items-center rounded-full border-8 border-yellow-500 text-4xl font-bold text-white shadow-inner ${
          shownPocket === undefined ? "bg-gray-500" : pocketColor(shownPocket)
        } ${spinning ? "animate-pulse" : ""}`}
      >
        {shownPocket ?? "–"}
      </div>

      <div className="flex max-w-xl flex-wrap justify-center gap-1">
        {POCKETS.map((pocket) => (
          <button
            key={pocket}
            onClick={() => setPicked(pocket)}
            disabled={spinning}
            className={`grid size-10 cursor-pointer place-items-center rounded text-white disabled:cursor-not-allowed disabled:opacity-50 ${pocketColor(
              pocket
            )} ${picked === pocket ? "ring-4 ring-yellow-400" : ""}`}
          >
            {pocket}
          </button>
        ))}
      </div>

      <label className="flex items-center gap-2">
        Bet €
        <input
          type="number"
          min="0.01"
          max={TABLE_LIMIT_CENTS / 100}
          step="0.01"
          value={amount}
          onChange={(event) => setAmount(event.target.value)}
          disabled={spinning}
          className="w-28 rounded border border-gray-400 px-2 py-1 text-black"
        />
      </label>

      <button
        onClick={spin}
        disabled={!session || spinning}
        className="rounded-lg bg-gray-900 px-6 py-3 text-white hover:bg-gray-700 disabled:opacity-50 dark:bg-gray-100 dark:text-gray-900 dark:hover:bg-gray-300 cursor-pointer"
      >
        {spinning ? "Spinning..." : "Spin"}
      </button>

      <p className={`h-7 text-lg ${spinning ? "invisible" : ""}`}>
        {result
          ? result.won
            ? `You win €${((result.bet * PROFIT_MULTIPLIER) / 100).toFixed(2)}!`
            : "No win this time."
          : "Pick a number, set your bet and spin."}
      </p>
      <p className={`h-7 text-red-600 ${message ? "" : "invisible"}`}>
        {message}
      </p>
    </main>
  );
}
