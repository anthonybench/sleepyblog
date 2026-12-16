import type { Metadata } from "next";
import type { JSX } from "react";

export const metadata: Metadata = {
    title: "Events",
    robots: { index: false, follow: false },
};

/**
 * /events placeholder. Not linked anywhere on the site. While `events_url` is set in
 * app/_lib/data.yml, next.config.ts redirects /events to it and this page is never shown.
 */
export default function EventsPage(): JSX.Element {
    return (
        <article className="post-page">
            <header className="post-header">
                <h1 className="post-title">Events</h1>
            </header>
            <div className="no-posts">No events planned. Check back later! 🎉</div>
        </article>
    );
}
