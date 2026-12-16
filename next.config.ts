import fs from "node:fs";
import path from "node:path";
import yaml from "js-yaml";
import type { NextConfig } from "next";

/**
 * `events_url` in app/_lib/data.yml: while it's set, /events redirects there (the current
 * sleepy-events deployment); while it's empty, /events shows app/events/page.tsx instead.
 */
function eventsUrl(): string | undefined {
    const data = yaml.load(
        fs.readFileSync(path.join(process.cwd(), "app/_lib/data.yml"), "utf8"),
    ) as { events_url?: string } | null;
    const url = data?.events_url?.trim();
    if (!url) return undefined;
    if (!/^https?:\/\//.test(url)) {
        throw new Error(`data.yml: events_url must start with https:// (got "${url}")`);
    }
    return url;
}

const nextConfig: NextConfig = {
    async redirects() {
        const url = eventsUrl();
        // Temporary (307): the target changes with every event, so browsers must not cache it.
        return url ? [{ source: "/events", destination: url, permanent: false }] : [];
    },
};

export default nextConfig;
