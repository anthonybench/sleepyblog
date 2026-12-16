# Events Route

`/events` points at the current [sleepy-events](https://github.com/anthonybench/sleepy-events) deployment, a short-lived static site for a party we're hosting. Nothing on the site links to it; it's shared directly with guests.

## How It Works

`events_url` in `app/_lib/data.yml` controls it:

| `events_url`          | `/events`                                              |
| --------------------- | ------------------------------------------------------ |
| a URL (`https://...`) | 307 redirect to that URL (set up in `next.config.ts`)  |
| `""`                  | `app/events/page.tsx`: "No events planned" (`noindex`) |

The redirect is temporary (307) on purpose: the URL changes with every event, and browsers cache permanent redirects. A value that doesn't start with `http://` or `https://` fails the build.

## Workflow

1. Deploy sleepy-events from the terraform repo (`projects/sleepyevents`) and copy the `url` output.
2. Set `events_url: "<url>"` in `app/_lib/data.yml` and push.
3. After the event, `terraform destroy` sleepy-events, set `events_url: ""`, and push.

Redirects are read when the server starts, so restart `npm run dev` after changing `events_url` locally.
