export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const SUPABASE_ORIGIN = "https://sfikhpiqtfhgspzwbil.supabase.co";

const CORS_HEADERS: Record<string, string> = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS, HEAD",
  "Access-Control-Allow-Headers":
    "apikey, authorization, content-type, x-client-info, prefer, accept, origin, user-agent, x-supabase-api-version, range",
  "Access-Control-Expose-Headers": "*",
};

const HOP_BY_HOP_HEADERS = new Set([
  "connection",
  "keep-alive",
  "transfer-encoding",
  "te",
  "trailer",
  "upgrade",
  "proxy-authorization",
  "proxy-authenticate",
]);

function json(body: unknown, status: number) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      ...CORS_HEADERS,
    },
  });
}

function describeUpstreamError(error: unknown): string {
  if (error instanceof Error) {
    const cause = (error as Error & { cause?: unknown }).cause;
    if (cause instanceof Error) {
      const causeCode = (cause as Error & { code?: string }).code;
      if (causeCode) {
        return `${causeCode}: ${cause.message}`;
      }
      return cause.message;
    }

    const code = (error as Error & { code?: string }).code;
    if (code) {
      return `${code}: ${error.message}`;
    }

    return error.message;
  }

  return String(error);
}

async function proxy(request: Request) {
  const url = new URL(request.url);
  const path = url.pathname.replace(/^\/api\/supabase/, "");
  const targetUrl = `${SUPABASE_ORIGIN}${path}${url.search}`;

  const headers = new Headers();
  request.headers.forEach((value, key) => {
    const lower = key.toLowerCase();
    if (lower === "host" || lower === "content-length") {
      return;
    }
    headers.set(key, value);
  });
  headers.set("host", new URL(SUPABASE_ORIGIN).host);

  const method = request.method;
  const hasBody = !["GET", "HEAD", "OPTIONS"].includes(method);
  const body = hasBody ? await request.arrayBuffer() : undefined;

  let upstream: Response;
  try {
    upstream = await fetch(targetUrl, {
      method,
      headers,
      body,
      redirect: "follow",
    });
  } catch (error) {
    return json(
      {
        error: "upstream_fetch_failed",
        message: `upstream_fetch_failed: ${describeUpstreamError(error)}`,
      },
      502
    );
  }

  const responseHeaders = new Headers();
  upstream.headers.forEach((value, key) => {
    const lower = key.toLowerCase();
    if (
      HOP_BY_HOP_HEADERS.has(lower) ||
      lower === "content-encoding" ||
      lower === "content-length"
    ) {
      return;
    }
    responseHeaders.set(key, value);
  });

  for (const [key, value] of Object.entries(CORS_HEADERS)) {
    responseHeaders.set(key, value);
  }

  if (typeof upstream.headers.getSetCookie === "function") {
    for (const cookie of upstream.headers.getSetCookie()) {
      responseHeaders.append("Set-Cookie", cookie);
    }
  } else {
    const setCookie = upstream.headers.get("set-cookie");
    if (setCookie) {
      responseHeaders.set("Set-Cookie", setCookie);
    }
  }

  const bodyBuffer = await upstream.arrayBuffer();

  return new Response(bodyBuffer, {
    status: upstream.status,
    statusText: upstream.statusText,
    headers: responseHeaders,
  });
}

export async function GET(request: Request) {
  return proxy(request);
}

export async function POST(request: Request) {
  return proxy(request);
}

export async function PUT(request: Request) {
  return proxy(request);
}

export async function PATCH(request: Request) {
  return proxy(request);
}

export async function DELETE(request: Request) {
  return proxy(request);
}

export async function OPTIONS() {
  return new Response(null, {
    status: 204,
    headers: CORS_HEADERS,
  });
}
