// ---------- Theme (dark mode) ----------
(function () {
  const saved = localStorage.getItem("sv-theme") || "light";
  document.documentElement.setAttribute("data-theme", saved);
})();

function toggleTheme() {
  const el = document.documentElement;
  const next = el.getAttribute("data-theme") === "dark" ? "light" : "dark";
  el.setAttribute("data-theme", next);
  localStorage.setItem("sv-theme", next);
  const icon = document.getElementById("themeIcon");
  if (icon) icon.className = next === "dark" ? "bi bi-sun" : "bi bi-moon";
}

// ---------- Sidebar ----------
function toggleSidebar() {
  if (window.innerWidth < 992) {
    document.body.classList.toggle("sidebar-open");
  } else {
    document.body.classList.toggle("sidebar-collapsed");
    localStorage.setItem("sv-sidebar", document.body.classList.contains("sidebar-collapsed") ? "collapsed" : "open");
  }
}

document.addEventListener("DOMContentLoaded", function () {
  if (localStorage.getItem("sv-sidebar") === "collapsed" && window.innerWidth >= 992) {
    document.body.classList.add("sidebar-collapsed");
  }
  const icon = document.getElementById("themeIcon");
  if (icon && document.documentElement.getAttribute("data-theme") === "dark") icon.className = "bi bi-sun";

  document.querySelectorAll(".sidebar-backdrop").forEach(b =>
    b.addEventListener("click", () => document.body.classList.remove("sidebar-open")));

  initTables();
});

// ---------- Table enhancements: search, sort, pagination ----------
function initTables() {
  document.querySelectorAll("table[data-enhance]").forEach(table => {
    const pageSize = parseInt(table.dataset.pageSize || "10", 10);
    const rows = Array.from(table.tBodies[0]?.rows || []);
    let filtered = rows, page = 0, sortCol = -1, sortAsc = true;

    const wrap = table.closest(".card") || table.parentElement;
    const searchInput = wrap.querySelector("[data-table-search]");
    const pagEl = wrap.querySelector("[data-table-pagination]");
    const infoEl = wrap.querySelector("[data-table-info]");

    function render() {
      rows.forEach(r => (r.style.display = "none"));
      const start = page * pageSize;
      filtered.slice(start, start + pageSize).forEach(r => (r.style.display = ""));
      if (infoEl) infoEl.textContent = filtered.length
        ? `Showing ${start + 1}–${Math.min(start + pageSize, filtered.length)} of ${filtered.length}`
        : "No records";
      if (pagEl) {
        const pages = Math.max(1, Math.ceil(filtered.length / pageSize));
        let html = "";
        for (let i = 0; i < pages && pages > 1; i++) {
          html += `<li class="page-item ${i === page ? "active" : ""}"><a class="page-link" href="#" data-page="${i}">${i + 1}</a></li>`;
        }
        pagEl.innerHTML = html;
        pagEl.querySelectorAll("a").forEach(a =>
          a.addEventListener("click", e => { e.preventDefault(); page = +a.dataset.page; render(); }));
      }
    }

    if (searchInput) searchInput.addEventListener("input", () => {
      const q = searchInput.value.toLowerCase();
      filtered = rows.filter(r => r.textContent.toLowerCase().includes(q));
      page = 0; render();
    });

    Array.from(table.tHead?.rows[0]?.cells || []).forEach((th, idx) => {
      if (th.dataset.nosort !== undefined) return;
      th.addEventListener("click", () => {
        sortAsc = sortCol === idx ? !sortAsc : true; sortCol = idx;
        filtered.sort((a, b) => {
          const av = a.cells[idx]?.textContent.trim() || "", bv = b.cells[idx]?.textContent.trim() || "";
          const an = parseFloat(av.replace(/[₹,%\s]/g, "")), bn = parseFloat(bv.replace(/[₹,%\s]/g, ""));
          const cmp = !isNaN(an) && !isNaN(bn) ? an - bn : av.localeCompare(bv);
          return sortAsc ? cmp : -cmp;
        });
        filtered.forEach(r => table.tBodies[0].appendChild(r));
        page = 0; render();
      });
    });

    render();
  });
}

// ---------- Export table to CSV ----------
function exportTableCSV(tableId, filename) {
  const table = document.getElementById(tableId);
  if (!table) return;
  const rows = Array.from(table.querySelectorAll("tr")).map(tr =>
    Array.from(tr.querySelectorAll("th,td")).slice(0, -0 || undefined)
      .map(td => '"' + td.textContent.trim().replace(/"/g, '""') + '"').join(","));
  const blob = new Blob([rows.join("\n")], { type: "text/csv" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename || "export.csv";
  a.click();
}

// ---------- Chart.js defaults ----------
if (window.Chart) {
  Chart.defaults.font.family = "'Poppins', sans-serif";
  Chart.defaults.color = getComputedStyle(document.documentElement).getPropertyValue("--sv-text-muted") || "#6B7280";
  Chart.defaults.plugins.legend.labels.boxWidth = 12;
}
const SV_COLORS = ["#F97316", "#22C55E", "#3B82F6", "#F59E0B", "#8B5CF6", "#EF4444", "#14B8A6", "#EC4899"];
