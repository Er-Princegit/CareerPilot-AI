/**
 * CareerPilot AI — Interview Preparation Controller
 */
document.addEventListener("DOMContentLoaded", () => {
  const catSelect = document.getElementById("q-category");
  const jdGroup = document.getElementById("q-jd-group");
  const genForm = document.getElementById("gen-q-form");
  const sessionForm = document.getElementById("session-form");
  const qList = document.getElementById("questions-list");
  const sList = document.getElementById("sessions-list");
  const fCat = document.getElementById("filter-q-cat");
  const fDiff = document.getElementById("filter-q-diff");
  const fSaved = document.getElementById("filter-q-saved");

  document.getElementById("session_date").value = new Date().toISOString().slice(0, 10);

  catSelect.addEventListener("change", () => {
    jdGroup.hidden = catSelect.value !== "Job Description";
  });

  async function loadQuestions() {
    const params = new URLSearchParams();
    if (fCat.value) params.set("category", fCat.value);
    if (fDiff.value) params.set("difficulty", fDiff.value);
    if (fSaved.checked) params.set("saved", "true");

    try {
      const data = await CP.api(`/api/interviews/questions?${params.toString()}`);
      const items = data.questions || [];
      if (!items.length) {
        qList.innerHTML = `<div class="empty-state"><strong>No questions yet</strong><p>Use the generator above to create Technical, HR, System Design, or JD-based interview questions.</p></div>`;
        return;
      }
      qList.innerHTML = items
        .map((q) => {
          const diffClass = q.difficulty === "Easy" ? "badge-success" : q.difficulty === "Hard" ? "badge-danger" : "badge-warning";
          return `
            <div class="q-card">
              <div class="q-meta">
                <div class="q-badges">
                  <span class="badge badge-primary">${CP.esc(q.category)}</span>
                  <span class="badge ${diffClass}">${CP.esc(q.difficulty)}</span>
                  <span class="badge badge-muted">${CP.esc(q.topic)}</span>
                </div>
                <div class="row-actions">
                  <button type="button" class="btn btn-secondary btn-sm" data-save-q="${q.id}">${q.is_saved ? "★ Saved" : "☆ Save"}</button>
                  <button type="button" class="btn btn-danger btn-sm" data-del-q="${q.id}">Delete</button>
                </div>
              </div>
              <div class="q-text">${CP.esc(q.question_text)}</div>
              <details>
                <summary class="text-sm" style="cursor:pointer;color:var(--primary);font-weight:600;">View Model Answer</summary>
                <div class="q-answer" style="margin-top:0.55rem;">${CP.esc(q.model_answer)}</div>
              </details>
            </div>`;
        })
        .join("");

      qList.querySelectorAll("[data-save-q]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            const res = await CP.api(`/api/interviews/questions/${btn.dataset.saveQ}/save`, { method: "PATCH" });
            btn.textContent = res.is_saved ? "★ Saved" : "☆ Save";
            CP.toast(res.is_saved ? "Question bookmarked." : "Removed from saved.", "info");
          } catch (err) {
            CP.toast(err.message, "error");
          }
        });
      });
      qList.querySelectorAll("[data-del-q]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await CP.api(`/api/interviews/questions/${btn.dataset.delQ}`, { method: "DELETE" });
            CP.toast("Question deleted.", "success");
            await loadQuestions();
          } catch (err) {
            CP.toast(err.message, "error");
          }
        });
      });
    } catch (err) {
      CP.toast(err.message, "error");
    }
  }

  async function loadSessions() {
    try {
      const data = await CP.api("/api/interviews/sessions");
      const items = data.sessions || [];
      if (!items.length) {
        sList.innerHTML = `<div class="empty-state"><strong>No mock sessions logged</strong><p>Record practice sessions to plot your interview performance trend in Analytics.</p></div>`;
        return;
      }
      sList.innerHTML = items
        .map(
          (s) => `
          <div class="list-row">
            <div>
              <strong>${CP.esc(s.session_title)}</strong>
              <span>${CP.esc(s.category)} &middot; ${CP.esc(String(s.session_date).slice(0, 10))} &middot; ${s.duration_minutes} min</span>
            </div>
            <div class="row-actions">
              <span class="badge ${s.score >= 75 ? "badge-success" : "badge-warning"}">${s.score}%</span>
              <button type="button" class="btn btn-danger btn-sm" data-del-s="${s.id}">Delete</button>
            </div>
          </div>`
        )
        .join("");

      sList.querySelectorAll("[data-del-s]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await CP.api(`/api/interviews/sessions/${btn.dataset.delS}`, { method: "DELETE" });
            CP.toast("Session deleted.", "success");
            await loadSessions();
          } catch (err) {
            CP.toast(err.message, "error");
          }
        });
      });
    } catch (err) {
      CP.toast(err.message, "error");
    }
  }

  genForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("gen-q-btn");
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner"></span> Generating...`;
    try {
      const res = await CP.api("/api/interviews/generate", {
        method: "POST",
        body: {
          category: catSelect.value,
          difficulty: document.getElementById("q-difficulty").value,
          topic: document.getElementById("q-topic").value.trim(),
          job_description: document.getElementById("q-jd").value.trim(),
          count: Number(document.getElementById("q-count").value),
        },
      });
      CP.toast(`${res.message} (${res.provider_name})`, "success");
      await loadQuestions();
    } catch (err) {
      CP.toast(err.message, "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Generate Questions";
    }
  });

  sessionForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await CP.api("/api/interviews/sessions", {
        method: "POST",
        body: {
          session_title: document.getElementById("session_title").value.trim(),
          category: document.getElementById("session_category").value,
          session_date: document.getElementById("session_date").value,
          score: Number(document.getElementById("session_score").value),
          duration_minutes: Number(document.getElementById("session_duration").value),
        },
      });
      CP.toast(res.message, "success");
      sessionForm.reset();
      document.getElementById("session_date").value = new Date().toISOString().slice(0, 10);
      await loadSessions();
    } catch (err) {
      CP.toast(err.message, "error");
    }
  });

  [fCat, fDiff, fSaved].forEach((el) => el.addEventListener("change", loadQuestions));
  loadQuestions();
  loadSessions();
});
