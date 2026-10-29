import { Link } from "react-router";

const buttonClass =
  "rounded-lg bg-gray-900 px-6 py-3 text-white hover:bg-gray-700 dark:bg-gray-100 dark:text-gray-900 dark:hover:bg-gray-300";

export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-8 p-4">
      <h1 className="text-4xl font-bold">The House Always Wins</h1>
      <div className="flex gap-4">
        <Link to="/slots" className={buttonClass}>
          Slots
        </Link>
        <Link to="/roulette" className={buttonClass}>
          Roulette
        </Link>
      </div>
    </main>
  );
}
