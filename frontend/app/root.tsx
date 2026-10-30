import {
  isRouteErrorResponse,
  Link,
  Links,
  Meta,
  Outlet,
  Scripts,
  ScrollRestoration,
} from "react-router";

import type { Route } from "./+types/root";
import "./app.css";
import { SessionProvider, useSession } from "./session";

export const links: Route.LinksFunction = () => [
  { rel: "preconnect", href: "https://fonts.googleapis.com" },
  {
    rel: "preconnect",
    href: "https://fonts.gstatic.com",
    crossOrigin: "anonymous",
  },
  {
    rel: "stylesheet",
    href: "https://fonts.googleapis.com/css2?family=Inter:ital,opsz,wght@0,14..32,100..900;1,14..32,100..900&display=swap",
  },
];

export function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <title>Casino</title>
        <Meta />
        <Links />
      </head>
      <body>
        {children}
        <ScrollRestoration />
        <Scripts />
      </body>
    </html>
  );
}

function Balance() {
  const { session } = useSession();
  return (
    <span className="rounded-full bg-green-600 px-4 py-1 font-semibold text-white">
      {session ? `€${(session.balance / 100).toFixed(2)}` : "…"}
    </span>
  );
}

function Header() {
  return (
    <header className="grid grid-cols-3 items-center gap-4 border-b border-gray-200 p-4 dark:border-gray-800">
      <div>
        <Link
          to="/vip"
          className="rounded-lg bg-gray-900 px-4 py-2 text-white hover:bg-gray-700 dark:bg-gray-100 dark:text-gray-900 dark:hover:bg-gray-300"
        >
          VIP section
        </Link>
      </div>
      <h1 className="text-center text-2xl font-bold">
        <Link to="/">Casino</Link>
      </h1>
      <div className="flex justify-end">
        <Balance />
      </div>
    </header>
  );
}

export default function App() {
  return (
    <SessionProvider>
      <Header />
      <Outlet />
    </SessionProvider>
  );
}

export function ErrorBoundary({ error }: Route.ErrorBoundaryProps) {
  let message = "Oops!";
  let details = "An unexpected error occurred.";
  let stack: string | undefined;

  if (isRouteErrorResponse(error)) {
    message = error.status === 404 ? "404" : "Error";
    details =
      error.status === 404
        ? "The requested page could not be found."
        : error.statusText || details;
  } else if (import.meta.env.DEV && error && error instanceof Error) {
    details = error.message;
    stack = error.stack;
  }

  return (
    <SessionProvider>
      <Header />
      <main className="flex min-h-screen flex-col items-center justify-center gap-6 p-4">
        <h1 className="text-4xl font-bold">{message}</h1>
        <p className="text-lg">{details}</p>
        {stack && (
          <pre className="w-full p-4 overflow-x-auto">
            <code>{stack}</code>
          </pre>
        )}
      </main>
    </SessionProvider>
  );
}
