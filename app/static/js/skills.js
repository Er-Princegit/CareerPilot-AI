/**
 * CareerPilot AI — Skill Development Tracker Controller
 */
document.addEventListener("DOMContentLoaded", () => {
  const skillForm = document.getElementById("skill-form");
  const studyForm = document.getElementById("study-form");
  const progRange = document.getElementById("skill_progress");
  const progVal = document.getElementById("skill_progress_val");
  const skillsList = document.getElementById("skills-list");
  const recsList = document.getElementById("recs-list");
  const logsList = document.getElementById("logs-list");
  const studySkillSel = document.getElementById("study_skill");

  document.getElementById("study_date").value = new Date().toISOString().slice(0, 10);
  progRange.addEventListener("input", () => {
    progVal.textContent = `${progRange.value}%`;
  });

  async function loadSkills() {
    try {
      const data = await CP.api("/api/skills");
      const skills = data.skills || [];
      const recs = data.recommendations || [];
      const logs = data.logs || [];

      studySkillSel.innerHTML =
        `<option value="">General</option>` +
        skills.map((s) => `<option value="${s.id}">${CP.esc(s.skill_name)}</option>`).join("");

      if (!skills.length) {
        skillsList.innerHTML = `<div class="empty-state"><strong>No skills tracked yet</strong><p>Add your core languages, frameworks, and CS subjects to monitor placement readiness.</p></div>`;
      } else {
        skillsList.innerHTML = skills
          .map(
            (s) => `
            <div class="q-card">
              <div class="q-meta">
                <div class="q-badges">
                  <strong>${CP.esc(s.skill_name)}</strong>
                  <span class="badge badge-muted">${CP.esc(s.category)}</span>
                  <span class="badge ${s.priority === "High" ? "badge-danger" : s.priority === "Low" ? "badge-muted" : "badge-warning"}">${CP.esc(s.priority)}</span>
                </div>
                <button type="button" class="btn btn-danger btn-sm" data-del-sk="${s.id}">Delete</button>
              </div>
              <div style="display:flex;align-items:center;gap:0.75rem;">
                <input type="range" min="0" max="100" value="${s.progress}" data-range-sk="${s.id}" aria-label="${CP.esc(s.skill_name)} progress" />
                <span class="mono text-xs" style="min-width:66px;text-align:right;" id="sk-lbl-${s.id}">${s.progress}% / ${s.target_level}%</span>
              </div>
            </div>`
          )
          .join("");

        skillsList.querySelectorAll("[data-range-sk]").forEach((rng) => {
          rng.addEventListener("input", () => {
            const sk = skills.find((x) => String(x.id) === rng.dataset.rangeSk);
            document.getElementById(`sk-lbl-${rng.dataset.rangeSk}`).textContent = `${rng.value}% / ${sk.target_level}%`;
          });
          rng.addEventListener("change", async () => {
            try {
              await CP.api(`/api/skills/${rng.dataset.rangeSk}`, {
                method: "PATCH",
                body: { progress: Number(rng.value) },
              });
              CP.toast("Skill progress saved.", "success");
            } catch (err) {
              CP.toast(err.message, "error");
            }
          });
        });

        skillsList.querySelectorAll("[data-del-sk]").forEach((btn) => {
          btn.addEventListener("click", async () => {
            try {
              await CP.api(`/api/skills/${btn.dataset.delSk}`, { method: "DELETE" });
              CP.toast("Skill removed.", "success");
              await loadSkills();
            } catch (err) {
              CP.toast(err.message, "error");
            }
          });
        });
      }

      if (!recs.length) {
        recsList.innerHTML = `<div class="empty-state"><strong>All tracked targets met</strong><p>Analyze a new job description or raise skill targets to uncover your next growth priority.</p></div>`;
      } else {
        recsList.innerHTML = recs
          .map(
            (r) => `
            <div class="list-row" style="align-items:flex-start;">
              <div>
                <strong>${CP.esc(r.skill)}</strong>
                <div class="text-xs muted">${CP.esc(r.reason)}</div>
                <div class="text-xs" style="margin-top:0.25rem;color:var(--text-secondary);">${CP.esc(r.action)}</div>
              </div>
              <span class="badge ${r.priority === "High" ? "badge-danger" : "badge-warning"}">${CP.esc(r.priority)}</span>
            </div>`
          )
          .join("");
      }

      if (!logs.length) {
        logsList.innerHTML = `<div class="empty-state"><strong>No study logs yet</strong><p>Log daily preparation hours to populate your Weekly Preparation chart in Analytics.</p></div>`;
      } else {
        logsList.innerHTML = logs
          .map(
            (l) => `
            <div class="list-row">
              <div>
                <strong>${CP.esc(l.topic)}</strong>
                <span>${CP.esc(l.skill_name || "General")} &middot; ${CP.esc(String(l.logged_date).slice(0, 10))}${l.resource ? " &middot; " + CP.esc(l.resource) : ""}</span>
              </div>
              <span class="badge badge-accent">${Number(l.hours_spent).toFixed(1)}h</span>
            </div>`
          )
          .join("");
      }
    } catch (err) {
      CP.toast(err.message, "error");
    }
  }

  skillForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await CP.api("/api/skills", {
        method: "POST",
        body: {
          skill_name: document.getElementById("skill_name").value.trim(),
          category: document.getElementById("skill_category").value,
          progress: Number(progRange.value),
          target_level: Number(document.getElementById("skill_target").value),
          priority: document.getElementById("skill_priority").value,
          notes: document.getElementById("skill_notes").value.trim(),
        },
      });
      CP.toast(res.message, "success");
      skillForm.reset();
      progRange.value = 50;
      progVal.textContent = "50%";
      await loadSkills();
    } catch (err) {
      CP.toast(err.message, "error");
    }
  });

  studyForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await CP.api("/api/skills/progress", {
        method: "POST",
        body: {
          topic: document.getElementById("study_topic").value.trim(),
          skill_id: studySkillSel.value || null,
          hours_spent: Number(document.getElementById("study_hours").value),
          logged_date: document.getElementById("study_date").value,
          resource: document.getElementById("study_resource").value.trim(),
        },
      });
      CP.toast(res.message, "success");
      studyForm.reset();
      document.getElementById("study_date").value = new Date().toISOString().slice(0, 10);
      await loadSkills();
    } catch (err) {
      CP.toast(err.message, "error");
    }
  });

  loadSkills();
});
