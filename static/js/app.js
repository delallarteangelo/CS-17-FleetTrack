const menuToggle = document.getElementById("menuToggle");
const sidebar = document.getElementById("sidebar");
const sidebarOverlay = document.getElementById("sidebarOverlay");
const desktop = window.matchMedia("(min-width: 769px)");
const root = document.documentElement;
function syncMenu() {
    const expanded = desktop.matches ? !root.classList.contains("sidebar-collapsed") : sidebar.classList.contains("open");
    menuToggle.setAttribute("aria-expanded", String(expanded));
    menuToggle.title = expanded ? "Collapse navigation" : "Expand navigation";
}
function closeSidebar() {
    sidebar.classList.remove("open");
    sidebarOverlay.classList.remove("show");
    syncMenu();
}
if (menuToggle && sidebar && sidebarOverlay) {
    menuToggle.addEventListener("click", () => {
        if (desktop.matches) {
            const collapsed = root.classList.toggle("sidebar-collapsed");
            try { localStorage.setItem("fleettrack.sidebarCollapsed", collapsed ? "1" : "0"); } catch (_) {}
        } else {
            const open = sidebar.classList.toggle("open");
            sidebarOverlay.classList.toggle("show", open);
        }
        syncMenu();
    });
    sidebarOverlay.addEventListener("click", closeSidebar);
    desktop.addEventListener("change", closeSidebar);
    document.addEventListener("keydown", event => {
        if (event.key === "Escape" && !desktop.matches && sidebar.classList.contains("open")) { closeSidebar(); menuToggle.focus(); }
    });
    syncMenu();
}

/* =====================================
   VEHICLE TABLE SEARCH
===================================== */

const vehicleSearch = document.getElementById("vehicleSearch");

if (vehicleSearch) {

    vehicleSearch.addEventListener("input", function () {

        const searchValue = this.value.toLowerCase();

        const rows = document.querySelectorAll(".vehicle-row");

        let visibleCount = 0;

        rows.forEach(function (row) {

            const rowText = row.innerText.toLowerCase();

            const matches = rowText.includes(searchValue);

            row.style.display = matches ? "" : "none";

            if (matches) {
                visibleCount++;
            }

        });

        const noResults = document.getElementById("noSearchResults");

        if (noResults) {
            noResults.hidden = visibleCount !== 0;
        }

    });

}

/* FUEL LOG SEARCH */

const fuelSearch = document.getElementById("fuelSearch");

if (fuelSearch) {

    fuelSearch.addEventListener("input", function () {

        const searchValue = this.value.toLowerCase();

        const rows = document.querySelectorAll(".fuel-row");

        let visibleCount = 0;

        rows.forEach(function (row) {

            const matches = row.innerText
                .toLowerCase()
                .includes(searchValue);

            row.style.display = matches ? "" : "none";

            if (matches) visibleCount++;

        });

        const noResults = document.getElementById("fuelNoResults");

        if (noResults) {
            noResults.hidden = visibleCount !== 0;
        }

    });

}


document.addEventListener('click', function(event) {
    document.querySelectorAll('.account-menu[open]').forEach(function(menu) {
        if (!menu.contains(event.target)) menu.open = false;
    });
});
document.addEventListener('keydown', function(event) {
    if (event.key === 'Escape') document.querySelectorAll('.account-menu[open]').forEach(function(menu) {
        menu.open = false;
        menu.querySelector('summary').focus();
    });
});

/* USER MANAGEMENT ROLE FILTER */
const userRoleFilter = document.getElementById("userRoleFilter");
if (userRoleFilter && userRoleFilter.form) {
    userRoleFilter.addEventListener("change", function () {
        this.form.requestSubmit();
    });
}
