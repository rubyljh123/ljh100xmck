import { createBrowserClient } from "@supabase/ssr";

type SupabaseBrowserClient = ReturnType<typeof createBrowserClient>;

let browserClient: SupabaseBrowserClient | null = null;

export function createClient(): SupabaseBrowserClient {
  if (browserClient) {
    return browserClient;
  }

  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

  console.log(
    "[supabase client] NEXT_PUBLIC_SUPABASE_URL:",
    supabaseUrl,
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

  browserClient = createBrowserClient(supabaseUrl, supabaseAnonKey);
  return browserClient;
}
