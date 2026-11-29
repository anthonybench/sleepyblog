#!/usr/bin/env python
"""Review the /furniture gallery one photo at a time in a browser, and revise each entry.

Walks through `_furniture/gallery.yml` in order and lets you change each photo's
category, caption, and featured flag, or remove it from the gallery (with an undo). Saving rewrites the gallery file, kept sorted by
category (in the tab order from add_media.py's FURNITURE_CATEGORIES; within a category,
photos keep their order). The photos themselves on R2 are never touched: a removed
photo's files stay there, and its URL is printed in the terminal in case you want to
delete them in the Cloudflare dashboard.

Reorder mode shows one category at a time laid out like the page (featured photos in a
stack, the rest in the same columns), and you drag photos, or select one and use the
arrow keys, to change their order. Each move is saved right away.

Each photo has a link to its tab on the Vercel preview, so you can check how it looks
once you've pushed. Your place is kept in the page URL (#12, or #reorder:shelving), so
reloading is safe.

Usage:
    ./_tools/organize_furniture.py            # opens http://localhost:8766
    ./_tools/organize_furniture.py --sort     # just sort gallery.yml by category and exit
"""

import sys

sys.dont_write_bytecode = True  # _tools/__pycache__ is tracked in git

import argparse  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import threading  # noqa: E402
import webbrowser  # noqa: E402
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # noqa: E402

import yaml  # noqa: E402

from add_media import FURNITURE_CATEGORIES, FURNITURE_GALLERY, get_project_root  # noqa: E402

PORT = 8766
PREVIEW_URL = "https://sleepyblog-git-feature-furniture-anthonybenchs-projects.vercel.app"
GALLERY_PATH = get_project_root() / FURNITURE_GALLERY
PHOTOS_START = re.compile(r"^photos:", re.MULTILINE)
FIELDS = ("url", "width", "height", "category", "caption", "featured")

gallery_lock = threading.Lock()  # one save at a time


def read_photos() -> list[dict]:
    """Return the gallery's photo entries, in file order."""
    return yaml.safe_load(GALLERY_PATH.read_text(encoding="utf-8")).get("photos") or []


def sort_by_category(photos: list[dict]) -> list[dict]:
    """Group photos by category in tab order; within a category, file order is kept."""
    order = {category: index for index, category in enumerate(FURNITURE_CATEGORIES)}
    return sorted(photos, key=lambda photo: order.get(photo["category"], len(order)))


def write_photos(photos: list[dict]) -> None:
    """Rewrite the gallery's `photos:` list, keeping the comment header above it.

    Entries are written in the same layout add_media.py appends: optional fields are
    left out when empty, and captions are double-quoted.
    """
    text = GALLERY_PATH.read_text(encoding="utf-8")
    header = text[: PHOTOS_START.search(text).start()]
    lines = ["photos:"]
    for photo in photos:
        lines += [
            f"  - url: {photo['url']}",
            f"    width: {photo['width']}",
            f"    height: {photo['height']}",
            f"    category: {photo['category']}",
        ]
        if photo.get("caption"):
            # a JSON string is a valid YAML double-quoted string
            lines.append(f"    caption: {json.dumps(photo['caption'], ensure_ascii=False)}")
        if photo.get("featured"):
            lines.append("    featured: true")
    if not photos:
        lines = ["photos: []"]
    new_text = header + "\n".join(lines) + "\n"

    written = yaml.safe_load(new_text)["photos"] or []
    expected = [{k: p[k] for k in FIELDS if p.get(k)} for p in photos]
    if [{k: v for k, v in p.items() if v} for p in written] != expected:
        raise RuntimeError("gallery.yml didn't round-trip; nothing was written")
    GALLERY_PATH.write_text(new_text, encoding="utf-8")


class Handler(BaseHTTPRequestHandler):
    """The page, the gallery entries, and saving one entry."""

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        pass

    def send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, data: object, status: int = 200) -> None:
        self.send(status, json.dumps(data).encode(), "application/json")

    def do_GET(self) -> None:
        if self.path == "/":
            self.send(200, PAGE.encode(), "text/html; charset=utf-8")
        elif self.path == "/api/photos":
            self.send_json(
                {
                    "photos": read_photos(),
                    "categories": FURNITURE_CATEGORIES,
                    "previewUrl": PREVIEW_URL,
                }
            )
        else:
            self.send_json({"error": "not found"}, 404)

    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        actions = {
            "/api/save": self.save,
            "/api/remove": self.remove,
            "/api/restore": self.restore,
            "/api/reorder": self.reorder,
        }
        if self.path not in actions:
            self.send_json({"error": "not found"}, 404)
            return
        with gallery_lock:
            actions[self.path](body)

    def write_and_reply(self, photos: list[dict]) -> bool:
        """Sort and write the gallery, then send back the new list. Returns whether it worked."""
        photos = sort_by_category(photos)
        try:
            write_photos(photos)
        except Exception as error:
            self.send_json({"error": str(error)}, 500)
            return False
        self.send_json({"photos": photos})
        return True

    def remove(self, body: dict) -> None:
        """Take a photo out of the gallery; the reply lets the page offer an undo."""
        photos = read_photos()
        index = next((i for i, p in enumerate(photos) if p["url"] == body.get("url")), None)
        if index is None:
            self.send_json({"error": "That photo isn't in gallery.yml anymore."}, 404)
            return
        removed = photos.pop(index)
        if self.write_and_reply(photos):
            print(f"Removed {removed['url']} ({removed['category']})", flush=True)

    def restore(self, body: dict) -> None:
        """Undo a removal: put the entry back where it was."""
        photo = body.get("photo") or {}
        photos = read_photos()
        if (
            not str(photo.get("url", "")).startswith("https://")
            or photo.get("category") not in FURNITURE_CATEGORIES
            or not isinstance(photo.get("width"), int)
            or not isinstance(photo.get("height"), int)
        ):
            self.send_json({"error": "Can't restore that entry."}, 400)
            return
        if any(p["url"] == photo["url"] for p in photos):
            self.send_json({"photos": photos})  # already back
            return
        entry = {k: photo[k] for k in FIELDS if k in photo}
        photos.insert(min(int(body.get("index", len(photos))), len(photos)), entry)
        if self.write_and_reply(photos):
            print(f"Restored {photo['url']}", flush=True)

    def reorder(self, body: dict) -> None:
        """Put one category's photos in the given order (a list of all of their URLs)."""
        category, urls = body.get("category"), body.get("urls") or []
        photos = read_photos()
        group = {p["url"]: p for p in photos if p["category"] == category}
        if category not in FURNITURE_CATEGORIES or sorted(urls) != sorted(group):
            # the file changed under the page (another tab, or a hand edit)
            self.send_json({"error": "gallery.yml changed since this page loaded. Reload."}, 409)
            return
        others = [p for p in photos if p["category"] != category]
        self.write_and_reply(others + [group[url] for url in urls])

    def save(self, body: dict) -> None:
        """Update one photo's category, caption, and featured flag."""
        if body.get("category") not in FURNITURE_CATEGORIES:
            self.send_json({"error": "Pick a category."}, 400)
            return
        photos = read_photos()
        photo = next((p for p in photos if p["url"] == body.get("url")), None)
        if not photo:
            self.send_json({"error": "That photo isn't in gallery.yml anymore."}, 404)
            return
        photo["category"] = body["category"]
        photo["caption"] = str(body.get("caption", "")).strip()
        photo["featured"] = bool(body.get("featured"))
        self.write_and_reply(photos)


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Organize Furniture</title>
<style>
  :root { --bg:#16181c; --panel:#1f2228; --line:#2e323a; --text:#e6e6e6; --dim:#9aa0aa;
          --accent:#d9a25f; --danger:#e0605a; --ok:#6cc58a; }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--text); font:15px/1.4 system-ui,sans-serif;
         height:100vh; display:grid; grid-template-columns:1fr 380px; grid-template-rows:auto 1fr; }
  nav { grid-column:1 / -1; display:flex; gap:6px; flex-wrap:wrap; padding:10px 16px;
        border-bottom:1px solid var(--line); }
  nav button { font-size:13px; padding:6px 10px; }
  nav button.current { border-color:var(--accent); color:var(--accent); }
  #stage { position:relative; display:flex; align-items:center; justify-content:center; padding:16px; min-height:0; }
  #stage img { max-width:100%; max-height:100%; object-fit:contain; border-radius:4px; }
  .arrow { position:absolute; top:50%; transform:translateY(-50%); font-size:22px; padding:14px 12px;
           background:#16181ccc; }
  .arrow.prev { left:16px; } .arrow.next { right:16px; }
  aside { background:var(--panel); border-left:1px solid var(--line); padding:20px;
          display:flex; flex-direction:column; gap:16px; overflow:auto; }
  .meta { color:var(--dim); font-size:13px; word-break:break-all; }
  .meta b { color:var(--text); font-size:15px; }
  .meta a { color:var(--accent); }
  label { display:block; font-size:13px; color:var(--dim); margin-bottom:6px; }
  textarea { width:100%; min-height:90px; padding:9px 10px; border-radius:6px; border:1px solid var(--line);
             background:var(--bg); color:var(--text); font:inherit; resize:vertical; }
  textarea:focus { outline:2px solid var(--accent); border-color:transparent; }
  .cats { display:grid; grid-template-columns:1fr 1fr; gap:6px; }
  .cats label { margin:0; padding:8px 10px; border:1px solid var(--line); border-radius:6px;
                color:var(--text); font-size:14px; cursor:pointer; display:flex; gap:8px; align-items:center; }
  .cats label:has(input:checked) { border-color:var(--accent); background:#d9a25f22; }
  .cats kbd { margin-left:auto; color:var(--dim); font-size:11px; }
  .check { display:flex; gap:8px; align-items:center; color:var(--text); font-size:14px; cursor:pointer; margin:0; }
  .buttons { display:grid; grid-template-columns:1fr 1fr 2fr; gap:8px; margin-top:auto; }
  button { padding:10px; border-radius:6px; border:1px solid var(--line); background:var(--bg);
           color:var(--text); font:inherit; cursor:pointer; }
  button:hover { border-color:var(--dim); }
  button.save { background:var(--accent); color:#1a1a1a; border:none; font-weight:600; }
  button.remove { color:var(--danger); }
  button.remove.armed { background:var(--danger); color:#1a1a1a; border-color:var(--danger); }
  .status button { padding:2px 8px; margin-left:6px; font-size:13px; }
  button:disabled { opacity:.5; cursor:default; }
  .status { font-size:13px; min-height:1em; }
  .status.error { color:var(--danger); } .status.ok { color:var(--ok); } .status.dirty { color:var(--accent); }
  .hint { color:var(--dim); font-size:12px; }
  /* reorder mode: one category, laid out like /furniture (same width, so the same columns) */
  nav .mode { font-weight:600; }
  nav .sep { width:1px; background:var(--line); margin:0 6px; }
  #reorder { display:none; grid-column:1 / -1; overflow:auto; padding:20px 16px 60px; }
  body.reordering #stage, body.reordering aside { display:none; }
  body.reordering #reorder { display:block; }
  .rwrap { max-width:980px; margin:0 auto; }
  .rwrap h2 { font-size:14px; color:var(--dim); font-weight:500; margin:22px 0 10px; }
  .rhead { display:flex; align-items:center; gap:12px; flex-wrap:wrap; }
  .rhead .status { flex:1; }
  .rfeatured { display:flex; flex-direction:column; gap:10px; }
  .rfeatured .tile img { width:100%; height:220px; object-fit:cover; }
  .rmasonry { columns:3 240px; column-gap:1rem; }
  .rmasonry .tile { margin:0 0 1rem; break-inside:avoid; }
  .rmasonry .tile img { width:100%; height:auto; }
  .tile { position:relative; border-radius:8px; overflow:hidden; cursor:grab; background:var(--panel);
          outline:2px solid transparent; outline-offset:2px; }
  .tile img { display:block; pointer-events:none; }
  .tile.selected { outline-color:var(--accent); }
  .tile.dragging { opacity:.35; }
  .tile .num { position:absolute; top:6px; left:6px; background:#16181ccc; border-radius:4px; padding:1px 7px;
               font-size:12px; font-weight:600; }
  .tile .cap { position:absolute; left:0; right:0; bottom:0; padding:4px 8px; font-size:12px;
               background:linear-gradient(transparent, #000c); color:#eee; white-space:nowrap;
               overflow:hidden; text-overflow:ellipsis; }
  @media (max-width:800px) { body { grid-template-columns:1fr; grid-template-rows:auto 50vh auto; height:auto; }
                             aside { border-left:none; border-top:1px solid var(--line); } }
</style>
</head>
<body>
<nav><button class="mode" id="modeEdit">Edit one by one</button><button class="mode" id="modeReorder">Reorder</button>
  <span class="sep"></span><span id="jump" style="display:contents"></span></nav>
<section id="reorder"><div class="rwrap">
  <div class="rhead"><b id="rtitle"></b><span class="status" id="rstatus"></span>
    <a id="rpreview" target="_blank" rel="noopener" style="color:var(--accent);font-size:13px">this tab on the preview ↗</a></div>
  <div class="hint" style="margin-top:6px">Drag photos to reorder, or click one and use ←/→ (↑/↓) to move it, Home/End for first/last.
    Double-click to edit it. Each move saves right away. Featured photos stay above the rest; change that in edit mode.</div>
  <div id="rbody"></div>
</div></section>
<main id="stage"></main>
<aside>
  <div class="meta">
    <b id="progress"></b><br>
    <span id="dims"></span><br>
    <a id="full" target="_blank" rel="noopener">full-size photo ↗</a> ·
    <a id="preview" target="_blank" rel="noopener">its tab on the preview ↗</a>
  </div>
  <div>
    <label>Category <span class="hint">(Alt+number)</span></label>
    <div class="cats" id="cats"></div>
  </div>
  <div>
    <label for="caption">Caption <span class="hint">(optional; also the alt text)</span></label>
    <textarea id="caption"></textarea>
  </div>
  <label class="check"><input type="checkbox" id="featured"> Featured (full width at the top) <span class="hint">Alt+F</span></label>
  <div class="status" id="status"></div>
  <div class="buttons">
    <button id="back" title="Alt+←">← Back</button>
    <button class="remove" id="remove" title="Remove from the gallery (click twice)">Remove</button>
    <button class="save" id="save" title="Ctrl/⌘+Enter">Save &amp; next →</button>
  </div>
  <div class="hint">Ctrl/⌘+Enter saves and moves on (just moves on if nothing changed). Alt+←/→ moves without saving.
    Changing a category moves the photo into that category's group in gallery.yml.
    Remove (click twice) takes the photo out of gallery.yml; its files stay on R2.</div>
</aside>
<script>
let photos = [], categories = [], previewUrl = "", index = 0, busy = false;
const $ = (id) => document.getElementById(id);
const thumb = (url) => url.replace(/(\.[a-z]+)$/i, "h$1");

function form() {
  return { category: document.querySelector("input[name=category]:checked").value,
           caption: $("caption").value.trim(), featured: $("featured").checked };
}
function isDirty() {
  if (mode !== "edit" || !photos[index] || !document.querySelector("input[name=category]:checked")) return false;
  const p = photos[index], f = form();
  return f.category !== p.category || f.caption !== (p.caption || "") || f.featured !== Boolean(p.featured);
}
function setStatus(text, kind) { $("status").textContent = text; $("status").className = "status " + (kind || ""); }

function renderJump() {
  $("jump").innerHTML = "";
  for (const c of categories) {
    const first = photos.findIndex((p) => p.category === c);
    const count = photos.filter((p) => p.category === c).length;
    const featured = photos.filter((p) => p.category === c && p.featured).length;
    const b = document.createElement("button");
    b.textContent = `${c} (${count}${featured ? `, ★${featured}` : ""})`;
    b.disabled = first < 0;
    if (photos[index] && photos[index].category === c) b.className = "current";
    if (mode === "reorder") {
      b.disabled = count === 0;
      b.className = c === rCategory ? "current" : "";
      b.onclick = () => openReorder(c);
    } else {
      b.onclick = () => go(first);
    }
    $("jump").appendChild(b);
  }
}

function show() {
  mode = "edit"; document.body.classList.remove("reordering");
  $("modeEdit").className = "mode current"; $("modeReorder").className = "mode";
  disarmRemove();
  if (!photos.length) { $("stage").textContent = "gallery.yml has no photos left."; return; }
  const p = photos[index];
  history.replaceState(null, "", "#" + (index + 1));
  const inCat = photos.filter((q) => q.category === p.category);
  $("progress").textContent = `Photo ${index + 1} of ${photos.length} · ${p.category} ${inCat.indexOf(p) + 1}/${inCat.length}`;
  $("dims").textContent = `${p.width} × ${p.height}${p.width > p.height ? " (landscape)" : p.width < p.height ? " (portrait)" : ""}`;
  $("full").href = p.url;
  $("preview").href = `${previewUrl}/furniture#${p.category}`;
  // thumbnail first (fast), then swap in the full-size photo once it's loaded
  const img = new Image();
  img.src = thumb(p.url);
  const full = new Image();
  full.onload = () => { if (photos[index] === p) img.src = p.url; };
  full.src = p.url;
  $("stage").replaceChildren(img, arrow("prev", "‹", -1), arrow("next", "›", 1));
  if (photos[index + 1]) new Image().src = thumb(photos[index + 1].url);
  document.querySelector(`input[name=category][value="${p.category}"]`).checked = true;
  $("caption").value = p.caption || "";
  $("featured").checked = Boolean(p.featured);
  $("back").disabled = index === 0;
  renderJump();
}
function arrow(cls, text, step) {
  const b = document.createElement("button");
  b.className = "arrow " + cls; b.textContent = text; b.disabled = !photos[index + step];
  b.onclick = () => go(index + step);
  return b;
}

function go(i, force) {
  if (i < 0 || i >= photos.length || busy) return;
  if (!force && isDirty() && !window.__confirmLeave) {
    setStatus("Unsaved changes: save them, or press the same key again to discard.", "dirty");
    window.__confirmLeave = true;
    return;
  }
  window.__confirmLeave = false;
  index = i; setStatus(""); show();
}

async function saveAndNext() {
  if (busy) return;
  window.__confirmLeave = false;
  if (!isDirty()) {
    if (index + 1 < photos.length) go(index + 1); else setStatus("That's the last one. All done!", "ok");
    return;
  }
  busy = true;
  const p = photos[index];
  const nextUrl = photos[index + 1] && photos[index + 1].url;
  try {
    const res = await fetch("/api/save", { method: "POST", headers: { "Content-Type": "application/json" },
                                           body: JSON.stringify({ url: p.url, ...form() }) });
    const body = await res.json();
    if (!res.ok) throw new Error(body.error || res.statusText);
    photos = body.photos;
    // a changed category moves the photo, so continue from whatever came after it
    const next = nextUrl ? photos.findIndex((q) => q.url === nextUrl) : -1;
    index = next >= 0 ? next : Math.min(index, photos.length - 1);
    show();
    setStatus("Saved.", "ok");
  } catch (e) { setStatus(e.message, "error"); }
  finally { busy = false; }
}

// remove takes two clicks (not confirm(), which a browser can be told to stop showing)
let removeArmed = null;
function disarmRemove() {
  clearTimeout(removeArmed); removeArmed = null;
  $("remove").textContent = "Remove"; $("remove").classList.remove("armed");
}
async function post(url, data) {
  const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" },
                                 body: JSON.stringify(data) });
  const body = await res.json();
  if (!res.ok) throw new Error(body.error || res.statusText);
  return body.photos;
}
async function removeCurrent() {
  if (!removeArmed) {
    $("remove").textContent = "Sure? Click again"; $("remove").classList.add("armed");
    removeArmed = setTimeout(disarmRemove, 3000);
    return;
  }
  if (busy) return;
  busy = true;
  const removed = photos[index], removedAt = index;
  try {
    photos = await post("/api/remove", { url: removed.url });
    // the next photo slides into this spot
    index = Math.max(0, Math.min(index, photos.length - 1));
    window.__confirmLeave = false;
    show();
    $("status").className = "status ok";
    $("status").textContent = "Removed.";
    const undo = document.createElement("button");
    undo.textContent = "Undo";
    undo.onclick = () => restore(removed, removedAt);
    $("status").appendChild(undo);
  } catch (e) { setStatus(e.message, "error"); }
  finally { busy = false; }
}
async function restore(photo, at) {
  if (busy) return;
  busy = true;
  try {
    photos = await post("/api/restore", { photo, index: at });
    index = Math.max(0, photos.findIndex((q) => q.url === photo.url));
    show();
    setStatus("Restored.", "ok");
  } catch (e) { setStatus(e.message, "error"); }
  finally { busy = false; }
}

$("remove").onclick = removeCurrent;
$("save").onclick = saveAndNext;
$("back").onclick = () => go(index - 1);
$("caption").addEventListener("input", () => { window.__confirmLeave = false; });
document.addEventListener("keydown", (e) => {
  if (mode === "reorder") { reorderKey(e); return; }
  if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) { e.preventDefault(); saveAndNext(); }
  else if (e.altKey && e.key === "ArrowRight") { e.preventDefault(); go(index + 1); }
  else if (e.altKey && e.key === "ArrowLeft") { e.preventDefault(); go(index - 1); }
  else if (e.altKey && /^Digit[1-9]$/.test(e.code)) {
    const box = document.querySelectorAll("input[name=category]")[Number(e.code.slice(5)) - 1];
    if (box) { box.checked = true; e.preventDefault(); }
  } else if (e.altKey && e.code === "KeyF") { $("featured").checked = !$("featured").checked; e.preventDefault(); }
});
window.addEventListener("beforeunload", (e) => { if (photos[index] && isDirty()) e.preventDefault(); });

// ---- reorder mode ----
let mode = "edit", rCategory = null, rSelected = null, rSaving = Promise.resolve();
const rStatus = (text, kind) => { $("rstatus").textContent = text; $("rstatus").className = "status " + (kind || ""); };

function openReorder(category) {
  if (mode === "edit" && photos.length && isDirty()) {
    setStatus("Unsaved changes: save them first (or undo them) before switching to reorder.", "dirty");
    return;
  }
  mode = "reorder"; document.body.classList.add("reordering");
  $("modeEdit").className = "mode"; $("modeReorder").className = "mode current";
  rCategory = category || rCategory || (photos[index] && photos[index].category) || categories[0];
  history.replaceState(null, "", "#reorder:" + rCategory);
  $("rtitle").textContent = rCategory;
  $("rpreview").href = `${previewUrl}/furniture#${rCategory}`;
  rStatus("");
  renderReorder();
  renderJump();
}

function tile(p, n) {
  const t = document.createElement("div");
  t.className = "tile" + (p.url === rSelected ? " selected" : "");
  t.draggable = true; t.dataset.url = p.url; t.title = p.caption || "";
  t.innerHTML = `<img src="${thumb(p.url)}" alt="" loading="lazy"><span class="num">${n}</span>` +
                (p.caption ? `<span class="cap"></span>` : "");
  if (p.caption) t.querySelector(".cap").textContent = p.caption;
  t.onclick = () => { rSelected = p.url; document.querySelectorAll(".tile.selected").forEach((x) => x.classList.remove("selected")); t.classList.add("selected"); };
  t.ondblclick = () => go(photos.findIndex((q) => q.url === p.url), true);
  t.ondragstart = (e) => { rSelected = p.url; t.classList.add("dragging"); e.dataTransfer.effectAllowed = "move"; };
  t.ondragend = () => { t.classList.remove("dragging"); commitOrder(); };
  return t;
}

function renderReorder() {
  const inCat = photos.filter((p) => p.category === rCategory);
  const featured = inCat.filter((p) => p.featured), rest = inCat.filter((p) => !p.featured);
  const body = $("rbody"); body.innerHTML = "";
  const group = (title, list, cls) => {
    if (!list.length) return;
    const h = document.createElement("h2"); h.textContent = title; body.appendChild(h);
    const g = document.createElement("div"); g.className = cls;
    list.forEach((p, i) => g.appendChild(tile(p, i + 1)));
    // dragging over a photo drops it before or after that photo, by which half you're over
    g.ondragover = (e) => {
      const dragged = document.querySelector(".tile.dragging");
      const over = e.target.closest(".tile");
      if (!dragged || dragged.parentElement !== g) return;  // featured and the rest stay separate
      e.preventDefault();
      if (!over || over === dragged) return;
      const r = over.getBoundingClientRect();
      g.insertBefore(dragged, e.clientY < r.top + r.height / 2 ? over : over.nextSibling);
    };
    body.appendChild(g);
  };
  group(`Featured: full width at the top, top to bottom (${featured.length})`, featured, "rfeatured");
  group(`The rest: in columns, top to bottom then left to right, like the page (${rest.length})`, rest, "rmasonry");
}

function domOrder() { return [...document.querySelectorAll("#rbody .tile")].map((t) => t.dataset.url); }

function commitOrder() {
  const urls = domOrder();
  const current = photos.filter((p) => p.category === rCategory).map((p) => p.url);
  if (urls.join() === current.join()) { renderReorder(); return; }
  // saves run one after another, so quick moves land in order
  rSaving = rSaving.then(async () => {
    rStatus("Saving…");
    try {
      photos = await post("/api/reorder", { category: rCategory, urls });
      rStatus("Saved.", "ok");
    } catch (e) { rStatus(e.message, "error"); }
    renderReorder();
  });
}

function reorderKey(e) {
  if (!rSelected || e.altKey || e.metaKey || e.ctrlKey) return;
  const t = document.querySelector(`.tile[data-url="${CSS.escape(rSelected)}"]`);
  if (!t) return;
  const g = t.parentElement;
  if (["ArrowLeft", "ArrowUp"].includes(e.key) && t.previousElementSibling) g.insertBefore(t, t.previousElementSibling);
  else if (["ArrowRight", "ArrowDown"].includes(e.key) && t.nextElementSibling) g.insertBefore(t.nextElementSibling, t);
  else if (e.key === "Home") g.insertBefore(t, g.firstElementChild);
  else if (e.key === "End") g.appendChild(t);
  else if (e.key === "Escape") { rSelected = null; t.classList.remove("selected"); return; }
  else return;
  e.preventDefault();
  commitOrder();
  const moved = document.querySelector(`.tile[data-url="${CSS.escape(rSelected)}"]`);
  if (moved) moved.scrollIntoView({ block: "nearest" });
}

$("modeEdit").onclick = () => { if (mode !== "edit" && photos.length) { index = Math.max(0, index); show(); } };
$("modeReorder").onclick = () => openReorder();

(async () => {
  const data = await (await fetch("/api/photos")).json();
  photos = data.photos; categories = data.categories; previewUrl = data.previewUrl;
  $("cats").innerHTML = categories.map((c, i) =>
    `<label><input type="radio" name="category" value="${c}"> ${c}<kbd>${i + 1}</kbd></label>`).join("");
  if (!photos.length) { $("stage").textContent = "gallery.yml has no photos yet."; return; }
  if (location.hash.startsWith("#reorder")) {
    const c = decodeURIComponent(location.hash.split(":")[1] || "");
    openReorder(categories.includes(c) ? c : null);
    return;
  }
  const fromHash = Number(location.hash.slice(1));
  index = fromHash >= 1 && fromHash <= photos.length ? fromHash - 1 : 0;
  show();
})();
</script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sort", action="store_true", help="sort gallery.yml by category and exit")
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()

    if args.sort:
        write_photos(sort_by_category(read_photos()))
        print(f"Sorted {FURNITURE_GALLERY} by category.")
        return

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://localhost:{args.port}"
    print(f"Reviewing {len(read_photos())} photos at {url}. Ctrl+C to stop (saves are immediate).")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    server.server_close()


if __name__ == "__main__":
    main()
