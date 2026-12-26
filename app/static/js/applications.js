/**
 * CareerPilot AI — Applications Tracker Controller
 */
document.addEventListener("DOMContentLoaded", () => {
  const tbody = document.getElementById("apps-tbody");
  const searchInput = document.getElementById("app-search");
  const statusFilter = document.getElementById("app-status-filter");
  const typeFilter = document.getElementById("app-type-filter");
  const modal = document.getElementById("app-modal");
  const form = document.getElementById("app-form");
  const modalTitle = document.getElementById("app-modal-title");
  let cache = [];

  function openModal(item = null) {
    form.reset();
    document.getElementById("app-id").value = item ? item.id : "";
    modalTitle.textContent = item ? "Edit Application" : "Add Application";
    document.getElementById("company_name").value = item ? item.company_name : "";
    document.getElementById("job_role").value = item ? item.job_role : "";
    document.getElementById("application_type").value = item ? item.application_type : "Internship";
    document.getElementById("location").value = item ? item.location : "Remote";
    document.getElementById("application_date").value = item
      ? String(item.application_date).slice(0, 10)
      : new Date().toISOString().slice(0, 10);
    document.getElementById("status").value = item ? item.status : "Applied";
    document.getElementById("interview_date").value =
      item && item.interview_date ? String(item.interview_date).replace(" ", "T").slice(0, 16) : "";
    document.getElementById("job_url").value = item ? item.job_url : "";
    document.getElementById("job_description").value = item ? item.job_description : "";
    document.getElementById("notes").value = item ? item.notes : "";
    modal.hidden = false;
    document.getElementById("company_name").focus();
  }

  function closeModal() {
    modal.hidden = true;
  }

  document.getElementById("add-app-btn").addEventListener("click", () => openModal(null));
  document.getElementById("app-modal-close").addEventListener("click", closeModal);
  document.getElementById("app-modal-cancel").addEventListener("click", closeModal);
  modal.addEventListener("click", (e) => {
    if (e.target === modal) closeModal();
  });

  async function loadApps() {
    const params = new URLSearchParams();
    if (searchInput.value.trim()) params.set("search", searchInput.value.trim());
    if (statusFilter.value) params.set("status", statusFilter.value);
    if (typeFilter.value) params.set("type", typeFilter.value);

    try {
      const data = await CP.api(`/api/applications?${params.toString()}`);
      cache = data.applications || [];
      if (!cache.length) {
        tbody.innerHTML = `<tr><td colspan="7"><div class="empty-state"><strong>No applications found</strong><p>Click <b>+ Add Application</b> to log your first internship or job application.</p></div></td></tr>`;
        return;
      }
      tbody.innerHTML = cache
        .map(
          (a) => `
          <tr>
            <td><strong>${CP.esc(a.company_name)}</strong><div class="text-xs muted">${CP.esc(a.location)}</div></td>
            <td>${CP.esc(a.job_role)}</td>
            <td><span class="badge badge-muted">${CP.esc(a.application_type)}</span></td>
            <td class="mono text-xs">${CP.esc(String(a.application_date).slice(0, 10))}</td>
            <td class="mono text-xs">${a.interview_date ? CP.esc(String(a.interview_date).slice(0, 16).replace("T", " ")) : "—"}</td>
            <td><span class="badge ${CP.statusBadge(a.status)}">${CP.esc(a.status)}</span></td>
            <td>
              <div class="row-actions">
                <button type="button" class="btn btn-secondary btn-sm" data-edit="${a.id}">Edit</button>
                <button type="button" class="btn btn-danger btn-sm" data-del="${a.id}">Delete</button>
              </div>
            </td>
          </tr>`
        )
        .join("");

      tbody.querySelectorAll("[data-edit]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const item = cache.find((x) => String(x.id) === btn.dataset.edit);
          if (item) openModal(item);
        });
      });
      tbody.querySelectorAll("[data-del]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          if (!window.confirm("Delete this application permanently?")) return;
          try {
            await CP.api(`/api/applications/${btn.dataset.del}`, { method: "DELETE" });
            CP.toast("Application deleted.", "success");
            await loadApps();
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
    const id = document.getElementById("app-id").value;
    const payload = {
      company_name: document.getElementById("company_name").value.trim(),
      job_role: document.getElementById("job_role").value.trim(),
      application_type: document.getElementById("application_type").value,
      location: document.getElementById("location").value.trim(),
      application_date: document.getElementById("application_date").value,
      status: document.getElementById("status").value,
      interview_date: document.getElementById("interview_date").value,
      job_url: document.getElementById("job_url").value.trim(),
      job_description: document.getElementById("job_description").value.trim(),
      notes: document.getElementById("notes").value.trim(),
    };

    const saveBtn = document.getElementById("app-save-btn");
    saveBtn.disabled = true;
    try {
      const url = id ? `/api/applications/${id}` : "/api/applications";
      const method = id ? "PUT" : "POST";
      const res = await CP.api(url, { method, body: payload });
      CP.toast(res.message, "success");
      closeModal();
      await loadApps();
    } catch (err) {
      CP.toast(err.message, "error");
    } finally {
      saveBtn.disabled = false;
    }
  });

  let debounce;
  searchInput.addEventListener("input", () => {
    clearTimeout(debounce);
    debounce = setTimeout(loadApps, 220);
  });
  statusFilter.addEventListener("change", loadApps);
  typeFilter.addEventListener("change", loadApps);

  loadApps();
});
