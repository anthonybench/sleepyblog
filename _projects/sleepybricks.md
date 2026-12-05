---
name: sleepybricks
tagline: Run Databricks operations across many workspaces from one terse CLI.
status: active
year: 2026
order: 1
featured: true
tech: [python, typer, databricks-sdk]
install: uv tool install sleepybricks
links:
    - display_text: PyPI
      url: https://pypi.org/project/sleepybricks/
    - display_text: GitHub
      url: https://github.com/anthonybench/bricks
media: []
---

## Motivation

If you run more than one Databricks workspace (dev, staging, any number of production regions), the same
chore happens over and over: open each workspace, run the same query, click the same
button, copy the same secret. `sleepybricks` does it once, everywhere, and prints a tidy
table per workspace.

It authenticates from the `~/.databrickscfg` you already have, so there's nothing new to
set up. Every command takes a comma-separated list of profiles, like `dev,stg,us`.

> There is an additional config file that the tool stubs automatically for you to customize, and other *sleepy-utils* I've made also use this one config file too, see the PyPI or GitHub pages for more details.

## What it can do

- **`sql`**: run SQL (one statement, several separated by `;`, or a `.sql` file) on each
  workspace's serverless warehouse, total a column across all of them with `--sum`, or
  collect every row into one CSV
- **`run-job`**: trigger a job by name in each workspace
- **`run-notebook`**: run a notebook on your personal cluster in each workspace, like
  clicking **Run all**, without creating a job. Pass widget values with `--param`, and
  `--wait` for the results
- **`grant`**: grant Unity Catalog privileges on a table, schema, or whole catalog
- **`write-secret` / `create-scope`**: keep secrets in sync everywhere
- **`put-file` / `propagate-file` / `pull-repo`**: ship notebooks and code to every workspace,
  with a link to each copy
- **`create-workspace-folder`**: create the same folder in each workspace, skipping any that already have it
- **`dash-links`**: find a dashboard by name and get its published link in each workspace
- **`groups-audit`**: audit account-level groups and their members
- **`update-clusters`**: make sure you have a pinned, latest-LTS personal cluster in each one
  (the one `run-notebook` uses)
- **`snippets`**: quick cheat sheets: Databricks path conventions (`paths`), or your configured
  workspaces and their regions (`workspaces`)
- **`about`**: print the PyPI and GitHub links, and **`-v`** for the version
- **`--json`** on any workspace command, for piping into other tools

## Quick start

```sh
uv tool install sleepybricks       # or: pipx install sleepybricks
databricks configure --token       # once per workspace, if you haven't already
```

> Setting an alias like `alias bricks=sleepybricks` is recommended for saving you precious key strokes 😎

```console
$ bricks sql -s "select region, count(*) tenants from tenants group by region" dev,stg

─── 👩‍💻 Development (dev) ───
region     tenants
---------  -------
us-west-2     1043
eu-west-1      512

─── 🔧 Staging (stg) ───
region     tenants
---------  -------
us-west-2       12
```

Several statements run in order in each workspace, and like the SQL editor, only the last
one's results are shown:

```console
$ bricks sql -s "use catalog main; use schema billing; select count(*) n from invoices" dev

─── 👩‍💻 Development (dev) ───
   n
----
1555
```
