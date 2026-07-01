// Reblet: progressive enhancement for votes.
document.addEventListener("click", async (e) => {
  const btn = e.target.closest(".votes button");
  if (!btn) return;
  const wrap = btn.closest(".votes");
  const kind = wrap.dataset.target;
  const id = wrap.dataset.id;
  const value = parseInt(btn.dataset.value, 10);
  try {
    const fd = new FormData();
    fd.append("value", value);
    const r = await fetch(`/vote/${kind}/${id}`, { method: "POST", body: fd });
    if (!r.ok) {
      if (r.status === 400) {
        const t = await r.text();
        alert(t || "Please set a nickname first.");
      } else {
        alert("Vote failed (" + r.status + ")");
      }
      return;
    }
    const data = await r.json();
    wrap.querySelector(".score").textContent = data.score;
    wrap.querySelectorAll("button").forEach((b) => b.classList.remove("active"));
    if (data.vote === 1)  wrap.querySelector(".up").classList.add("active");
    if (data.vote === -1) wrap.querySelector(".down").classList.add("active");
  } catch (err) {
    console.error(err);
  }
});
