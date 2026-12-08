document.addEventListener("DOMContentLoaded", () => {
    highlightActiveSidebarLink();
    setupMobileSidebarToggle();
    setupPasswordToggle();
    setupImageUrlPreview("image_url", "image-preview-wrap", "image-preview-img");
    setupImageUrlPreview("banner_url", "banner-preview-wrap", "banner-preview-img");
    setupDemoForms();
    setupOrderFilters();
    setupMenuFilters();
    autoDismissAlerts();
});

function autoDismissAlerts() {
    const alerts = document.querySelectorAll(".django-messages .alert");
    if (alerts.length === 0) return;
    setTimeout(() => {
        alerts.forEach((el) => {
            el.style.transition = "opacity 0.4s ease";
            el.style.opacity = "0";
            setTimeout(() => el.remove(), 400);
        });
    }, 3500);
}

function showToast(message) {
    let toast = document.querySelector(".royal-toast");
    if (!toast) {
        toast = document.createElement("div");
        toast.className = "royal-toast";
        document.body.appendChild(toast);
    }
    toast.textContent = message;
    toast.classList.add("show");

    clearTimeout(toast._hideTimer);
    toast._hideTimer = setTimeout(() => {
        toast.classList.remove("show");
    }, 3000);
}

function highlightActiveSidebarLink() {
    const currentPath = window.location.pathname;
    const links = document.querySelectorAll(".sidebar a[href]");
    links.forEach((link) => {
        const href = link.getAttribute("href");
        if (href && currentPath === href) {
            link.classList.add("active-nav");
        }
    });
}

function setupMobileSidebarToggle() {
    const toggleBtn = document.getElementById("sidebar-toggle");
    const sidebar = document.querySelector(".sidebar");
    if (!toggleBtn || !sidebar) return;

    toggleBtn.addEventListener("click", () => {
        sidebar.classList.toggle("open");
    });
}

function setupPasswordToggle() {
    const toggleBtn = document.getElementById("toggle-password");
    const passwordInput = document.getElementById("password");
    if (!toggleBtn || !passwordInput) return;

    toggleBtn.addEventListener("click", () => {
        const isPassword = passwordInput.type === "password";
        passwordInput.type = isPassword ? "text" : "password";
        toggleBtn.textContent = isPassword ? "Hide" : "Show";
    });
}

function setupImageUrlPreview(inputId, wrapId, imgId) {
    const input = document.getElementById(inputId);
    const wrap = document.getElementById(wrapId);
    const img = document.getElementById(imgId);
    if (!input || !wrap || !img) return;

    const updatePreview = () => {
        const url = input.value.trim();
        if (url) {
            img.src = url;
            wrap.style.display = "block";
        } else {
            wrap.style.display = "none";
            img.removeAttribute("src");
        }
    };

    img.addEventListener("error", () => {
        wrap.style.display = "none";
    });

    input.addEventListener("input", updatePreview);
    updatePreview();
}

function setupDemoForms() {
    const demoForms = document.querySelectorAll('form[data-demo-form="true"]');
    demoForms.forEach((form) => {
        form.addEventListener("submit", (event) => {
            event.preventDefault();
            const message = form.dataset.successMessage || "Saved successfully (frontend preview).";
            showToast(message);
        });
    });
}

function setupOrderFilters() {
    const searchInput = document.querySelector(".orders-search-form input[name='q']");
    const rows = document.querySelectorAll("#orders-table-body tr[data-order-row]");
    if (!searchInput || rows.length === 0) return;

    searchInput.addEventListener("input", () => {
        const query = searchInput.value.trim().toLowerCase();
        rows.forEach((row) => {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(query) ? "" : "none";
        });
    });
}

function setupMenuFilters() {
    const searchInput = document.querySelector(".menu-filter-form input[name='q']");
    const rows = document.querySelectorAll("#menu-table-body tr[data-dish-row]");
    if (!searchInput || rows.length === 0) return;

    searchInput.addEventListener("input", () => {
        const query = searchInput.value.trim().toLowerCase();
        rows.forEach((row) => {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(query) ? "" : "none";
        });
    });
}
