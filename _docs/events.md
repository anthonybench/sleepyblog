# Events Route

`/events` points at the current [sleepy-events](https://github.com/anthonybench/sleepy-events) deployment, a short-lived static site for a party we're hosting. Nothing on the site links to it; it's shared directly with guests.

## How It Works

`events_url_file` in `app/_lib/data.yml` names a public text file in the `sleepysoft-global-fileserver` bucket. On each visit to `/events`, `middleware.ts` reads it:

| file                                    | `/events`                       |
| --------------------------------------- | ------------------------------- |
| holds an `https://` URL that responds   | 307 redirect to that URL        |
| missing, empty, invalid, or URL is down | "No events planned" (`noindex`) |

"Responds" means a `HEAD` request gets a status below 400, or 401 for a password-protected site. The result is cached for 60 seconds per server instance. The check runs in middleware, not the page, because the root `loading.tsx` streams pages and would turn a page-level redirect into a client-side one.

Terraform (`aws-tf`, `projects/sleepyevents`) writes the file once the site's first build is live, and deletes it on `terraform destroy`. **Nothing in this repo changes per event.**

## Workflow

1. `terraform apply` in `aws-tf/projects/sleepyevents`. `/events` redirects within about a minute of it finishing.
2. After the event, `terraform destroy`. `/events` shows "No events planned" again.

`events_url_file` is inlined at build time (`next.config.ts`), so restart `npm run dev` after changing it locally.
