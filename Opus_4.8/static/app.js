"use strict";

// --------------------------------------------------------------------------- //
// Nickname handling (stored in the browser only — no accounts, no auth)
// --------------------------------------------------------------------------- //
function getNick() {
  return localStorage.getItem("reblet_nick") || "";
}
function ensureNick(force) {
  let nick = getNick();
  if (!nick || force) {
    const suggestion = nick || "guest_" + Math.floor(Math.random() * 9000 + 1000);
    const entered = window.prompt("Pick a nickname to post as:", suggestion);
    if (entered && entered.trim()) {
      nick = entered.trim().slice(0, 40);
      localStorage.setItem("reblet_nick", nick);
    }
  }
  renderNick();
  return nick;
}
function renderNick() {
  const nick = getNick();
  document.getElementById("nick-label").textContent = nick ? "u/" + nick : "(no nickname)";
}

// --------------------------------------------------------------------------- //
// API helpers
// --------------------------------------------------------------------------- //
async function api(path, opts = {}) {
  const headers = Object.assign(
    { "Content-Type": "application/json", "X-Nickname": getNick() },
    opts.headers || {}
  );
  const res = await fetch(path, Object.assign({}, opts, { headers }));
  if (!res.ok) {
    let msg = "Request failed";
    try { msg = (await res.json()).error || msg; } catch (e) {}
    throw new Error(msg);
  }
  return res.status === 204 ? null : res.json();
}

function timeAgo(ts) {
  const s = Math.floor(Date.now() / 1000 - ts);
  if (s < 60) return s + "s ago";
  const m = Math.floor(s / 60);
  if (m < 60) return m + "m ago";
  const h = Math.floor(m / 60);
  if (h < 24) return h + "h ago";
  const d = Math.floor(h / 24);
  return d + "d ago";
}

function hostOf(url) {
  try { return new URL(url).hostname.replace(/^www\./, ""); } catch (e) { return ""; }
}

function esc(s) {
  const d = document.createElement("div");
  d.textContent = s == null ? "" : String(s);
  return d.innerHTML;
}

// --------------------------------------------------------------------------- //
// Router
// --------------------------------------------------------------------------- //
function route() {
  const hash = location.hash || "#/";
  const m = hash.match(/^#\/post\/(\d+)/);
  if (m) return renderDetail(parseInt(m[1], 10));
  return renderHome();
}

// --------------------------------------------------------------------------- //
// Voting widget (shared logic)
// --------------------------------------------------------------------------- //
async function castVote(targetType, targetId, desired, current) {
  if (!ensureNick()) return null;
  const value = current === desired ? 0 : desired;
  return api("/api/vote", {
    method: "POST",
    body: JSON.stringify({
      author: getNick(),
      target_type: targetType,
      target_id: targetId,
      value: value,
    }),
  });
}

// --------------------------------------------------------------------------- //
// Home / feed
// --------------------------------------------------------------------------- //
let currentSort = "hot";

async function renderHome() {
  const app = document.getElementById("app");
  app.innerHTML = `
    <div class="new-post-form">
      <label>Create a post</label>
      <input id="np-title" type="text" placeholder="An interesting title" maxlength="300" />
      <input id="np-url" type="text" placeholder="Link URL (optional)" maxlength="2000" />
      <textarea id="np-body" placeholder="Text (optional)" maxlength="20000"></textarea>
      <button class="btn primary" id="np-submit">Post</button>
      <span id="np-error" style="color:#c00;font-size:13px;margin-left:8px;"></span>
    </div>
    <div class="toolbar">
      <div class="sorts">
        ${["hot", "new", "top"].map(s =>
          `<button class="btn ${s === currentSort ? "active" : ""}" data-sort="${s}">${s}</button>`
        ).join("")}
      </div>
    </div>
    <div id="feed"></div>
  `;

  document.getElementById("np-submit").onclick = async () => {
    if (!ensureNick()) return;
    const title = document.getElementById("np-title").value.trim();
    const url = document.getElementById("np-url").value.trim();
    const body = document.getElementById("np-body").value.trim();
    const err = document.getElementById("np-error");
    err.textContent = "";
    if (!title) { err.textContent = "Title is required."; return; }
    try {
      await api("/api/posts", {
        method: "POST",
        body: JSON.stringify({ author: getNick(), title, url, body }),
      });
      document.getElementById("np-title").value = "";
      document.getElementById("np-url").value = "";
      document.getElementById("np-body").value = "";
      loadFeed();
    } catch (e) { err.textContent = e.message; }
  };

  app.querySelectorAll("[data-sort]").forEach(btn => {
    btn.onclick = () => { currentSort = btn.dataset.sort; renderHome(); };
  });

  loadFeed();
}

async function loadFeed() {
  const feed = document.getElementById("feed");
  feed.innerHTML = `<div class="empty">Loading…</div>`;
  const posts = await api("/api/posts?sort=" + currentSort);
  if (!posts.length) {
    feed.innerHTML = `<div class="empty">No posts yet. Be the first!</div>`;
    return;
  }
  feed.innerHTML = "";
  posts.forEach(p => feed.appendChild(postRow(p)));
}

function postRow(p) {
  const card = document.createElement("div");
  card.className = "card";
  const host = p.url ? hostOf(p.url) : "";
  card.innerHTML = `
    <article class="post">
      <div class="votes">
        <button class="up ${p.my_vote === 1 ? "on" : ""}">▲</button>
        <span class="score">${p.score}</span>
        <button class="down ${p.my_vote === -1 ? "on" : ""}">▼</button>
      </div>
      <div class="content">
        <a class="title" href="#/post/${p.id}">${esc(p.title)}${host ? `<span class="host">(${esc(host)})</span>` : ""}</a>
        <div class="meta">by u/${esc(p.author)} · ${timeAgo(p.created_at)} · 💬 ${p.comments} comments</div>
      </div>
    </article>
  `;
  wireVotes(card.querySelector(".votes"), "post", p, p.score, p.my_vote);
  return card;
}

function wireVotes(container, type, target, score, myVote) {
  const up = container.querySelector(".up");
  const down = container.querySelector(".down");
  const scoreEl = container.querySelector(".score");
  let state = { score, myVote };
  async function go(desired) {
    const res = await castVote(type, target.id, desired, state.myVote);
    if (!res) return;
    state = { score: res.score, myVote: res.my_vote };
    scoreEl.textContent = res.score;
    up.classList.toggle("on", res.my_vote === 1);
    down.classList.toggle("on", res.my_vote === -1);
  }
  up.onclick = () => go(1);
  down.onclick = () => go(-1);
}

// --------------------------------------------------------------------------- //
// Post detail + threaded comments
// --------------------------------------------------------------------------- //
async function renderDetail(id) {
  const app = document.getElementById("app");
  app.innerHTML = `<div class="empty">Loading…</div>`;
  let post, comments;
  try {
    post = await api("/api/posts/" + id);
    comments = await api(`/api/posts/${id}/comments`);
  } catch (e) {
    app.innerHTML = `<a class="back" href="#/">← back</a><div class="empty">${esc(e.message)}</div>`;
    return;
  }

  const host = post.url ? hostOf(post.url) : "";
  app.innerHTML = `
    <a class="back" href="#/">← back to feed</a>
    <div class="detail">
      <div class="detail-head">
        <div class="votes">
          <button class="up ${post.my_vote === 1 ? "on" : ""}">▲</button>
          <span class="score">${post.score}</span>
          <button class="down ${post.my_vote === -1 ? "on" : ""}">▼</button>
        </div>
        <div style="flex:1">
          <h1>${esc(post.title)}</h1>
          <div class="meta">by u/${esc(post.author)} · ${timeAgo(post.created_at)}</div>
          ${post.url ? `<div><a class="ext" href="${esc(post.url)}" target="_blank" rel="noopener">${esc(post.url)}</a> <span class="meta">(${esc(host)})</span></div>` : ""}
          ${post.body ? `<div class="body">${esc(post.body)}</div>` : ""}
        </div>
      </div>
    </div>

    <div class="comment-form">
      <label>Add a comment</label>
      <textarea id="c-body" placeholder="What are your thoughts?"></textarea>
      <button class="btn primary" id="c-submit">Comment</button>
      <span id="c-error" style="color:#c00;font-size:13px;margin-left:8px;"></span>
    </div>

    <div class="comments" id="comments"></div>
  `;

  wireVotes(app.querySelector(".detail-head .votes"), "post", post, post.score, post.my_vote);

  document.getElementById("c-submit").onclick = async () => {
    if (!ensureNick()) return;
    const body = document.getElementById("c-body").value.trim();
    const err = document.getElementById("c-error");
    err.textContent = "";
    if (!body) { err.textContent = "Comment cannot be empty."; return; }
    try {
      await api(`/api/posts/${id}/comments`, {
        method: "POST",
        body: JSON.stringify({ author: getNick(), body }),
      });
      renderDetail(id);
    } catch (e) { err.textContent = e.message; }
  };

  const box = document.getElementById("comments");
  if (!comments.length) {
    box.innerHTML = `<div class="empty">No comments yet.</div>`;
  } else {
    comments.forEach(c => box.appendChild(commentNode(c, id)));
  }
}

function commentNode(c, postId) {
  const el = document.createElement("div");
  el.className = "comment";
  el.innerHTML = `
    <div class="chead"><span class="author">u/${esc(c.author)}</span> · ${timeAgo(c.created_at)}</div>
    <div class="cbody">${esc(c.body)}</div>
    <div class="cactions">
      <span class="cvotes">
        <button class="up ${c.my_vote === 1 ? "on" : ""}">▲</button>
        <span class="score">${c.score}</span>
        <button class="down ${c.my_vote === -1 ? "on" : ""}">▼</button>
      </span>
      <button class="link reply-btn">reply</button>
    </div>
    <div class="reply-box"></div>
    <div class="children"></div>
  `;

  wireVotes(el.querySelector(".cvotes"), "comment", c, c.score, c.my_vote);

  const replyBox = el.querySelector(".reply-box");
  el.querySelector(".reply-btn").onclick = () => {
    if (replyBox.dataset.open) { replyBox.innerHTML = ""; replyBox.dataset.open = ""; return; }
    replyBox.dataset.open = "1";
    replyBox.innerHTML = `
      <textarea placeholder="Reply…"></textarea>
      <button class="btn primary">Reply</button>
      <span class="rerr" style="color:#c00;font-size:12px;"></span>
    `;
    replyBox.querySelector("button").onclick = async () => {
      if (!ensureNick()) return;
      const body = replyBox.querySelector("textarea").value.trim();
      if (!body) return;
      try {
        await api(`/api/posts/${postId}/comments`, {
          method: "POST",
          body: JSON.stringify({ author: getNick(), body, parent_id: c.id }),
        });
        renderDetail(postId);
      } catch (e) { replyBox.querySelector(".rerr").textContent = e.message; }
    };
  };

  const kids = el.querySelector(".children");
  (c.children || []).forEach(child => kids.appendChild(commentNode(child, postId)));
  return el;
}

// --------------------------------------------------------------------------- //
// Boot
// --------------------------------------------------------------------------- //
document.getElementById("change-nick").onclick = () => ensureNick(true);
document.querySelector(".logo").onclick = () => { location.hash = "#/"; };
window.addEventListener("hashchange", route);

renderNick();
if (!getNick()) ensureNick();
route();
