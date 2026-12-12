---
name: SleepyTeX
tagline: Overleaf's edit-and-preview loop, on your own machine.
status: active
year: 2026
order: 9
featured: false
tech: [latex, python, pymupdf, docker]
install: docker pull sleepyboy/sleepytex
links:
    - display_text: GitHub
      url: https://github.com/anthonybench/sleepytex
    - display_text: Docker Hub
      url: https://hub.docker.com/r/sleepyboy/sleepytex
media:
    [
        "https://raw.githubusercontent.com/anthonybench/sleepytex/main/docs/assets/example.png",
        "https://raw.githubusercontent.com/anthonybench/sleepytex/main/docs/assets/previewer-panel.png",
        "https://raw.githubusercontent.com/anthonybench/sleepytex/main/docs/assets/page-2.png",
    ]
---

## Motivation

Overleaf's best feature is the loop: type, and the PDF updates beside you. Getting that
locally usually means installing a multi-gigabyte TeX distribution, chasing missing packages
with `tlmgr`, and wiring up an editor plugin. SleepyTeX is that loop in one container: mount
any LaTeX project, edit it in whatever editor you like, and watch the PDF rebuild in your
browser every time you save.

## What it does

- **Everything included**: full TeX Live, the same distribution Overleaf uses. No
  `tlmgr install`, no missing packages.
- **Live preview**: save a file and the PDF rebuilds and refreshes in the browser. No reload
  button.
- **Readable errors**: compile errors are listed by file and line, beside the preview.
- **Color palette**: every color drawn in the PDF, labeled with the `\definecolor` name it
  came from.
- **Counts and metadata**: word count, page size, file size, and the PDF's metadata.
- **Export**: one button saves the PDF, with your browser's native Save dialog where it has
  one.
- **Read-only**: your project is mounted read-only, so build files stay inside the container
  and never clutter your repo.
- **Any engine**: `pdflatex`, `xelatex`, or `lualatex`, built through `latexmk` (so your
  `.latexmkrc` is honored).

## Quick start

From the folder that holds your `.tex` files:

```sh
docker run -d --name sleepytex \
  -p 127.0.0.1:8080:8080 \
  -v "$PWD":/doc:ro \
  -e MAIN_TEX=main.tex \
  sleepyboy/sleepytex:latest
```

Open <http://localhost:8080>, then edit and save.

> The first pull is large, since full TeX Live is several GB, but after that it starts in
> seconds and works offline. The repo includes an example document worth a look: a
> three-page illustrated essay on the brachistochrone, with TikZ figures, `tcolorbox`, and a
> named palette. Clone it and run `docker compose up -d` to preview it.
