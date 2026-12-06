"use client";

import { useEffect, useState } from "react";
import { createClient } from "@/utils/supabase/client";

type ErrorDetails = {
  name?: string;
  message?: string;
  status?: number;
  code?: string;
};

function toErrorDetails(error: unknown): ErrorDetails {
  if (error instanceof Error) {
    const status = (error as Error & { status?: number }).status;
    const code = (error as Error & { code?: string }).code;
    return {
      name: error.name,
      message: error.message,
      status,
      code,
    };
  }

  return { message: String(error) };
}

function formatError(error: ErrorDetails): string {
  const parts = [
    error.name && `name=${error.name}`,
    error.status != null && `status=${error.status}`,
    error.code && `code=${error.code}`,
    error.message && `message=${error.message}`,
  ].filter(Boolean);

  const isNetworkFailure =
    error.status === 0 ||
    (error.status == null && error.message === "Failed to fetch");

  if (isNetworkFailure) {
    const offline = typeof navigator !== "undefined" && navigator.onLine === false;
    parts.push(`offline=${offline}`);

    return `${parts.join(" | ")} — the request did not reach Supabase. ${
      offline
        ? "You appear to be offline."
        : "Check the Supabase URL, project status, and network reachability."
    }`;
  }

  return parts.join(" | ") || "Unknown error";
}

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [pending, setPending] = useState<"login" | "signup" | null>(null);

  useEffect(() => {
    console.log(
      "NEXT_PUBLIC_SUPABASE_URL:",
      process.env.NEXT_PUBLIC_SUPABASE_URL
    );
    console.log(
      "NEXT_PUBLIC_SUPABASE_ANON_KEY present:",
      Boolean(process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY)
    );
  }, []);

  async function handleLogin(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending("login");
    setMessage(null);

    try {
      const supabase = createClient();
      const { error } = await supabase.auth.signInWithPassword({
        email,
        password,
      });

      if (error) {
        const details = toErrorDetails(error);
        console.error("[signInWithPassword]", {
          name: details.name,
          status: details.status,
          code: details.code,
          message: details.message,
          offline: typeof navigator !== "undefined" && navigator.onLine === false,
        });
        setMessage(formatError(details));
        return;
      }

      window.location.href = "/";
    } catch (error) {
      const details = toErrorDetails(error);
      console.error("[signInWithPassword exception]", {
        name: details.name,
        status: details.status,
        code: details.code,
        message: details.message,
        offline: typeof navigator !== "undefined" && navigator.onLine === false,
      });
      setMessage(formatError(details));
    } finally {
      setPending(null);
    }
  }

  async function handleSignUp() {
    setPending("signup");
    setMessage(null);

    try {
      const supabase = createClient();
      const { data, error } = await supabase.auth.signUp({ email, password });

      if (error) {
        const details = toErrorDetails(error);
        console.error("[signUp]", {
          name: details.name,
          status: details.status,
          code: details.code,
          message: details.message,
          offline: typeof navigator !== "undefined" && navigator.onLine === false,
        });
        setMessage(formatError(details));
        return;
      }

      setMessage(
        data.session
          ? "Account created."
          : "Check your email to confirm your account."
      );
    } catch (error) {
      const details = toErrorDetails(error);
      console.error("[signUp exception]", {
        name: details.name,
        status: details.status,
        code: details.code,
        message: details.message,
        offline: typeof navigator !== "undefined" && navigator.onLine === false,
      });
      setMessage(formatError(details));
    } finally {
      setPending(null);
    }
  }

  return (
    <main className="relative flex min-h-svh flex-col items-center justify-center overflow-hidden px-6">
      <div
        aria-hidden
        className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-[32rem] bg-[radial-gradient(60%_50%_at_50%_0%,rgba(59,130,246,0.16),transparent_70%)]"
      />

      <div className="w-full max-w-sm">
        <a
          href="/"
          className="text-sm font-medium text-slate-500 transition-colors hover:text-slate-900"
        >
          ReviewFlow
        </a>

        <h1 className="mt-6 text-3xl font-semibold tracking-tight text-slate-900">
          Welcome back
        </h1>
        <p className="mt-2 text-slate-600">Sign in or create your account.</p>

        <form onSubmit={handleLogin} className="mt-8 space-y-4">
          <div>
            <label htmlFor="email" className="sr-only">
              Email
            </label>
            <input
              id="email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
              className="w-full rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/30"
            />
          </div>

          <div>
            <label htmlFor="password" className="sr-only">
              Password
            </label>
            <input
              id="password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Password"
              className="w-full rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/30"
            />
          </div>

          <div className="flex gap-3 pt-2">
            <button
              type="submit"
              disabled={pending !== null}
              className="flex-1 rounded-full bg-blue-500 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-blue-500/40 transition-colors duration-200 hover:bg-blue-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-500 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {pending === "login" ? "Signing in…" : "Login"}
            </button>
            <button
              type="button"
              onClick={handleSignUp}
              disabled={pending !== null}
              className="flex-1 rounded-full border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-slate-700 transition-colors duration-200 hover:border-slate-300 hover:bg-slate-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-400 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {pending === "signup" ? "Signing up…" : "Sign Up"}
            </button>
          </div>
        </form>

        {message ? (
          <p className="mt-4 text-sm text-slate-500">{message}</p>
        ) : null}
      </div>
    </main>
  );
}
