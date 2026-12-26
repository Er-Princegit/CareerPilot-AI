/**
 * CareerPilot AI — Student Profile & Resume Management Controller
 */
document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("profile-form");
  const resumeForm = document.getElementById("profile-resume-form");
  const dlBtn = document.getElementById("download-resume-btn");
  const resumeName = document.getElementById("saved-resume-name");
  const chipsEl = document.getElementById("profile-skills-chips");

  async function loadProfile() {
    try {
      const data = await CP.api("/api/profile");
      const u = data.user || {};
      const p = data.profile || {};
      const skills = data.skills || [];

      document.getElementById("prof_name").value = u.full_name || "";
      document.getElementById("prof_email").value = u.email || "";
      document.getElementById("prof_college").value = p.college || "";
      document.getElementById("prof_degree").value = p.degree || "";
      document.getElementById("prof_branch").value = p.branch || "";
      document.getElementById("prof_year").value = p.graduation_year ?? "";
      document.getElementById("prof_cgpa").value = p.cgpa ?? "";
      document.getElementById("prof_roles").value = p.target_roles || "";
      document.getElementById("prof_interests").value = p.career_interests || "";
      document.getElementById("prof_bio").value = p.bio || "";
      document.getElementById("prof_github").value = p.github_url || "";
      document.getElementById("prof_linkedin").value = p.linkedin_url || "";

      if (p.resume_filename) {
        resumeName.textContent = p.resume_filename;
        dlBtn.hidden = false;
      } else {
        resumeName.textContent = "No resume uploaded yet";
        dlBtn.hidden = true;
      }

      if (!skills.length) {
        chipsEl.innerHTML = `<span class="text-sm muted">No skills added yet.</span>`;
      } else {
        chipsEl.innerHTML = skills
          .map((s) => `<span class="skill-chip">${CP.esc(s.skill_name)} &middot; ${s.progress}%</span>`)
          .join("");
      }
    } catch (err) {
      CP.toast(err.message, "error");
    }
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("save-profile-btn");
    btn.disabled = true;
    try {
      const res = await CP.api("/api/profile", {
        method: "PUT",
        body: {
          full_name: document.getElementById("prof_name").value.trim(),
          college: document.getElementById("prof_college").value.trim(),
          degree: document.getElementById("prof_degree").value.trim(),
          branch: document.getElementById("prof_branch").value.trim(),
          graduation_year: document.getElementById("prof_year").value,
          cgpa: document.getElementById("prof_cgpa").value,
          target_roles: document.getElementById("prof_roles").value.trim(),
          career_interests: document.getElementById("prof_interests").value.trim(),
          bio: document.getElementById("prof_bio").value.trim(),
          github_url: document.getElementById("prof_github").value.trim(),
          linkedin_url: document.getElementById("prof_linkedin").value.trim(),
        },
      });
      CP.toast(res.message, "success");
    } catch (err) {
      CP.toast(err.message, "error");
    } finally {
      btn.disabled = false;
    }
  });

  resumeForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const file = document.getElementById("profile-resume-file").files[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("resume_file", file);
    try {
      const res = await CP.api("/api/profile/resume", { method: "POST", body: fd });
      CP.toast(res.message, "success");
      resumeForm.reset();
      await loadProfile();
    } catch (err) {
      CP.toast(err.message, "error");
    }
  });

  loadProfile();
});
