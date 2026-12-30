import { NextRequest, NextResponse } from "next/server";

const BACKEND_URL = process.env.BACKEND_INTERNAL_URL || "http://127.0.0.1:8000";

/**
 * Catch-all route proxy for /api/* to Django backend.
 * Section E Bug 1: next.config.ts rewrites break Django's APPEND_SLASH.
 * Proxies server-side and preserves Set-Cookie and CSRF headers.
 */
export async function GET(req: NextRequest, { params }: { params: { path: string[] } }) {
  return proxyRequest(req, params.path);
}

export async function POST(req: NextRequest, { params }: { params: { path: string[] } }) {
  return proxyRequest(req, params.path);
}

export async function PATCH(req: NextRequest, { params }: { params: { path: string[] } }) {
  return proxyRequest(req, params.path);
}

export async function PUT(req: NextRequest, { params }: { params: { path: string[] } }) {
  return proxyRequest(req, params.path);
}

export async function DELETE(req: NextRequest, { params }: { params: { path: string[] } }) {
  return proxyRequest(req, params.path);
}

async function proxyRequest(req: NextRequest, pathSegments: string[]) {
  const path = pathSegments.join("/");
  const targetUrl = new URL(`/api/${path}/`, BACKEND_URL);
  
  // Forward search params
  req.nextUrl.searchParams.forEach((val, key) => {
    targetUrl.searchParams.set(key, val);
  });

  const headers = new Headers();
  req.headers.forEach((val, key) => {
    // Exclude host to let target URL govern
    if (key.toLowerCase() !== "host") {
      headers.set(key, val);
    }
  });

  // Normalize same-origin Vercel deployment/branch aliases to the primary frontend origin
  // while leaving any cross-site Origin untouched so Django's CSRF check rejects attackers.
  const vercelHosts = new Set(
    [
      process.env.VERCEL_URL,
      process.env.VERCEL_BRANCH_URL,
      process.env.VERCEL_PROJECT_PRODUCTION_URL,
    ]
      .map((host) => host?.trim())
      .filter((host): host is string => Boolean(host))
  );
  const reqHost = (req.headers.get("x-forwarded-host") || req.headers.get("host") || "")
    .split(",")[0]
    .trim();
  const canonicalProdHost = process.env.VERCEL_PROJECT_PRODUCTION_URL?.trim();
  if (reqHost && canonicalProdHost && vercelHosts.has(reqHost)) {
    const reqOrigin = `https://${reqHost}`;
    const canonicalOrigin = `https://${canonicalProdHost}`;
    if (headers.get("origin") === reqOrigin) {
      headers.set("origin", canonicalOrigin);
    }
    const referer = headers.get("referer");
    if (referer && referer.startsWith(`${reqOrigin}/`)) {
      headers.set("referer", `${canonicalOrigin}${referer.slice(reqOrigin.length)}`);
    } else if (referer === reqOrigin) {
      headers.set("referer", canonicalOrigin);
    }
  }

  const bypassSecret = process.env.BACKEND_PROTECTION_BYPASS_SECRET?.trim();
  if (bypassSecret) {
    headers.set("x-vercel-protection-bypass", bypassSecret);
  }

  let body: BodyInit | null = null;
  if (!["GET", "HEAD"].includes(req.method)) {
    const rawBody = await req.arrayBuffer();
    if (rawBody.byteLength > 0) {
      body = Buffer.from(rawBody);
    }
  }

  try {
    const backendRes = await fetch(targetUrl.toString(), {
      method: req.method,
      headers,
      body,
      redirect: "manual",
    });

    const resHeaders = new Headers();
    backendRes.headers.forEach((val, key) => {
      const lower = key.toLowerCase();
      if (
        lower !== "set-cookie" &&
        lower !== "content-encoding" &&
        lower !== "content-length" &&
        lower !== "transfer-encoding"
      ) {
        resHeaders.set(key, val);
      }
    });
    if (typeof backendRes.headers.getSetCookie === "function") {
      for (const cookie of backendRes.headers.getSetCookie()) {
        resHeaders.append("set-cookie", cookie);
      }
    } else {
      const rawCookie = backendRes.headers.get("set-cookie");
      if (rawCookie) {
        resHeaders.set("set-cookie", rawCookie);
      }
    }

    if ([204, 205, 304].includes(backendRes.status)) {
      return new NextResponse(null, {
        status: backendRes.status,
        statusText: backendRes.statusText,
        headers: resHeaders,
      });
    }

    const data = await backendRes.arrayBuffer();
    return new NextResponse(data, {
      status: backendRes.status,
      statusText: backendRes.statusText,
      headers: resHeaders,
    });
  } catch (error) {
    console.error("Backend proxy error:", error);
    return NextResponse.json(
      {
        success: false,
        error: {
          code: "BACKEND_UNAVAILABLE",
          message: "Unable to reach the GO StudentOS backend server. Please check that Django is running.",
          details: {},
        },
      },
      { status: 502 }
    );
  }
}
