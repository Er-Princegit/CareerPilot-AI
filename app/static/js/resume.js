/**
 * CareerPilot AI — AI Resume Analyzer Controller
 */
document.addEventListener("DOMContentLoaded", () => {
  const dropzone = document.getElementById("resume-dropzone");
  const fileInput = document.getElementById("resume-file");
  const dropLabel = document.getElementById("dropzone-label");
  const form = document.getElementById("resume-form");
  const resultEl = document.getElementById("analysis-result");
  const modeBadge = document.getElementById("result-mode-badge");
  const historyEl = document.getElementById("analysis-history");

  function setFileLabel() {
    if (fileInput.files && fileInput.files[0]) {
      dropLabel.textContent = `Selected: ${fileInput.files[0].name}`;
    } else {
      dropLabel.textContent = "Click or drag & drop a PDF resume";
    }
  }

  dropzone.addEventListener("click", () => fileInput.click());
  dropzone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fileInput.click();
    }
  });
  fileInput.addEventListener("change", setFileLabel);

  ["dragover", "dragenter"].forEach((evt) =>
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.add("dragover");
    })
  );
  ["dragleave", "drop"].forEach((evt) =>
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
    })
  );
  dropzone.addEventListener("drop", (e) => {
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      fileInput.files = e.dataTransfer.files;
      setFileLabel();
    }
  });

  function renderAnalysis(a) {
    modeBadge.className = `badge ${a.analysis_mode === "ai-live" ? "badge-success" : "badge-warning"}`;
    modeBadge.textContent = a.analysis_mode === "ai-live" ? `Live AI: ${a.provider_name}` : `${a.provider_name}`;

    const matchedChips = (a.matched_skills || []).length
      ? a.matched_skills.map((s) => `<span class="skill-chip matched">${CP.esc(s)}</span>`).join("")
      : `<span class="text-xs muted">No JD match comparison yet</span>`;
    const missingChips = (a.missing_skills || []).length
      ? a.missing_skills.map((s) => `<span class="skill-chip missing">${CP.esc(s)}</span>`).join("")
      : `<span class="text-xs muted">None flagged</span>`;
    const extractedChips = (a.extracted_skills || []).length
      ? a.extracted_skills.map((s) => `<span class="skill-chip">${CP.esc(s)}</span>`).join("")
      : `<span class="text-xs muted">No taxonomy skills detected</span>`;
    const suggestions = (a.suggestions || [])
      .map((s) => `<li style="margin-bottom:0.4rem;">${CP.esc(s)}</li>`)
      .join("");

    resultEl.innerHTML = `
      <div style="display:grid;gap:1rem;">
        <div class="score-box">
          <div class="score-ring" style="--score:${a.match_score};" data-label="${a.match_score}%"></div>
          <div>
            <strong>${CP.esc(a.resume_filename)}</strong>
            <div class="text-xs muted" style="margin-bottom:0.4rem;">Target: ${CP.esc(a.target_role || "General Software / AI")}</div>
            <p class="text-sm">${CP.esc(a.score_explanation)}</p>
          </div>
        </div>
        <div>
          <h3 class="text-sm" style="margin-bottom:0.45rem;">Extracted Resume Skills (${(a.extracted_skills || []).length})</h3>
          <div class="chip-list">${extractedChips}</div>
        </div>
        <div class="grid-2" style="gap:0.8rem;">
          <div>
            <h3 class="text-sm" style="margin-bottom:0.45rem;color:var(--success);">Matched JD Skills</h3>
            <div class="chip-list">${matchedChips}</div>
          </div>
          <div>
            <h3 class="text-sm" style="margin-bottom:0.45rem;color:var(--danger);">Missing Skills</h3>
            <div class="chip-list">${missingChips}</div>
          </div>
        </div>
        <div>
          <h3 class="text-sm" style="margin-bottom:0.45rem;">Improvement Suggestions</h3>
          <ul style="padding-left:1.15rem;font-size:0.87rem;color:var(--text-secondary);">${suggestions}</ul>
        </div>
      </div>`;
  }

  async function loadHistory() {
    try {
      const data = await CP.api("/api/resume/analyses");
      const list = data.analyses || [];
      if (!list.length) {
        historyEl.innerHTML = `<div class="empty-state"><strong>No saved analyses yet</strong><p>Your past resume checks will be stored here for comparison.</p></div>`;
        return;
      }
      historyEl.innerHTML = list
        .map(
          (a) => `
          <div class="list-row">
            <div>
              <strong>${CP.esc(a.resume_filename)} — ${a.match_score}% match</strong>
              <span>${CP.esc(a.target_role || "General")} &middot; ${CP.esc(a.provider_name)} &middot; ${CP.esc(String(a.created_at).slice(0, 16))}</span>
            </div>
            <div class="row-actions">
              <button type="button" class="btn btn-secondary btn-sm" data-view-a="${a.id}">View</button>
              <button type="button" class="btn btn-danger btn-sm" data-del-a="${a.id}">Delete</button>
            </div>
          </div>`
        )
        .join("");

      historyEl.querySelectorAll("[data-view-a]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const item = list.find((x) => String(x.id) === btn.dataset.viewA);
          if (item) renderAnalysis(item);
        });
      });
      historyEl.querySelectorAll("[data-del-a]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await CP.api(`/api/resume/analyses/${btn.dataset.delA}`, { method: "DELETE" });
            CP.toast("Analysis deleted.", "success");
            await loadHistory();
          } catch (err) {
            CP.toast(err.message, "error");
          }
        });
      });
    } catch (err) {
      CP.toast(err.message, "error");
    }
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData();
    if (fileInput.files && fileInput.files[0]) {
      fd.append("resume_file", fileInput.files[0]);
    }
    fd.append("target_role", document.getElementById("target-role").value.trim());
    fd.append("job_description", document.getElementById("jd-input").value.trim());
    fd.append("resume_text", document.getElementById("resume-text").value.trim());
    fd.append("use_saved_resume", document.getElementById("use-saved-resume").checked ? "true" : "false");

    const btn = document.getElementById("analyze-btn");
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner"></span> Analyzing...`;
    try {
      const res = await CP.api("/api/resume/analyze", { method: "POST", body: fd });
      renderAnalysis(res.analysis);
      CP.toast(res.message, "success");
      await loadHistory();
    } catch (err) {
      CP.toast(err.message, "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Analyze Resume";
    }
  });

  loadHistory();
});
