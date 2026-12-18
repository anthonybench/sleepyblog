import fs from "node:fs";
import path from "node:path";
import yaml from "js-yaml";
import type { NextConfig } from "next";

/**
 * `events_url_file` in app/_lib/data.yml: a public text file holding the current sleepy-events URL,
 * read by middleware.ts on each visit to /events. Inlined at build time as EVENTS_URL_FILE.
 */
function eventsUrlFile(): string {
    const data = yaml.load(
        fs.readFileSync(path.join(process.cwd(), "app/_lib/data.yml"), "utf8"),
    ) as { events_url_file?: string } | null;
    const url = data?.events_url_file?.trim() ?? "";
    if (url && !url.startsWith("https://")) {
        throw new Error(`data.yml: events_url_file must start with https:// (got "${url}")`);
    }
    return url;
}

const nextConfig: NextConfig = {
    env: {
        EVENTS_URL_FILE: eventsUrlFile(),
    },
};

export default nextConfig;
