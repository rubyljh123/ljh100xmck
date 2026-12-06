import { createBrowserClient } from "@supabase/ssr";

type SupabaseBrowserClient = ReturnType<typeof createBrowserClient>;

let browserClient: SupabaseBrowserClient | null = null;

const PROXY_PREFIX = "/api/supabase";

function createRewritingFetch(supabaseUrl: string): typeof fetch {
  return (input, init) => {
    let currentUrl: string;
    let body = init?.body;

    if (typeof input === "string") {
      currentUrl = input;
    } else if (input instanceof URL) {
      currentUrl = input.href;
    } else {
      currentUrl = input.url;
      body = body ?? input.body;
    }

    if (currentUrl.startsWith(supabaseUrl)) {
      const rewritten = `${PROXY_PREFIX}${currentUrl.slice(supabaseUrl.length)}`;
      return fetch(rewritten, { ...init, body });
    }

    return fetch(input, init);
  };
}

export function createClient(): SupabaseBrowserClient {
  if (browserClient) {
    return browserClient;
  }

  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

  console.log(
    "[supabase client] NEXT_PUBLIC_SUPABASE_URL:",
    supabaseUrl,
    "| proxy:",
    PROXY_PREFIX,
    "| anonKey present:",
    Boolean(supabaseAnonKey)
  );

  if (!supabaseUrl || !supabaseAnonKey) {
    throw new Error(
      `Missing Supabase environment variables (url=${Boolean(
        supabaseUrl
      )}, anonKey=${Boolean(supabaseAnonKey)})`
    );
  }

  browserClient = createBrowserClient(supabaseUrl, supabaseAnonKey, {
    global: {
      fetch: createRewritingFetch(supabaseUrl),
    },
  });
  return browserClient;
}
