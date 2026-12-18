import { NextResponse } from "next/server";

/**
 * /events: redirect to the live sleepy-events site, if there is one; otherwise fall through to
 * app/events/page.tsx ("No events planned"). Done here rather than in the page because the root
 * loading.tsx streams pages, which would turn a page-level redirect() into a client-side one.
 *
 * The URL comes from the text file at `events_url_file` (data.yml, inlined as EVENTS_URL_FILE),
 * which aws-tf writes once the site is live and deletes on destroy. The target is probed too,
 * so a stale file never sends guests to a dead page.
 */

const TIMEOUT_MS = 3000;
const CACHE_MS = 60_000; // per server instance; keeps bursts of visits off the bucket

let cached: { url: string | undefined; at: number } | undefined;

async function liveEventUrl(): Promise<string | undefined> {
    const file = process.env.EVENTS_URL_FILE;
    if (!file) return undefined;
    try {
        const res = await fetch(file, {
            cache: "no-store",
            signal: AbortSignal.timeout(TIMEOUT_MS),
        });
        if (!res.ok) return undefined; // missing file: S3 answers 403 without list access
        const url = new URL((await res.text()).trim());
        if (url.protocol !== "https:") return undefined;

        const probe = await fetch(url, {
            method: "HEAD",
            redirect: "manual",
            cache: "no-store",
            signal: AbortSignal.timeout(TIMEOUT_MS),
        });
        // 401: up but password-protected (basic auth); the guest's browser will prompt.
        return probe.status < 400 || probe.status === 401 ? url.href : undefined;
    } catch {
        return undefined; // unreachable, timed out, or not a URL
    }
}

export async function middleware(): Promise<NextResponse> {
    if (!cached || Date.now() - cached.at > CACHE_MS) {
        cached = { url: await liveEventUrl(), at: Date.now() };
    }
    // 307: the target changes every event, so browsers must not cache it.
    return cached.url ? NextResponse.redirect(cached.url, 307) : NextResponse.next();
}

export const config = {
    matcher: "/events",
};
