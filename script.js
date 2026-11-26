document.addEventListener("DOMContentLoaded", () => {
  const root = document.documentElement;
  const themeBtn = document.getElementById("theme-toggle");

  // Theme initialization
  try {
    const savedTheme = localStorage.getItem("kairenz_theme");
    if (savedTheme === "light" || savedTheme === "dark") {
      root.setAttribute("data-theme", savedTheme);
    }
  } catch (_) {}

  function updateThemeIcon() {
    if (!themeBtn) return;
    const isDark = root.getAttribute("data-theme") !== "light";
    themeBtn.innerHTML = isDark
      ? '<i class="fa-solid fa-moon"></i>'
      : '<i class="fa-solid fa-sun"></i>';
  }

  updateThemeIcon();

  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const next = root.getAttribute("data-theme") === "light" ? "dark" : "light";
      root.setAttribute("data-theme", next);
      try {
        localStorage.setItem("kairenz_theme", next);
      } catch (_) {}
      updateThemeIcon();
    });
  }

  // Mobile Menu
  const menuBtn = document.getElementById("menu-toggle");
  const navMenu = document.getElementById("nav-menu");

  if (menuBtn && navMenu) {
    menuBtn.addEventListener("click", () => {
      const isOpen = navMenu.classList.toggle("open");
      menuBtn.setAttribute("aria-expanded", String(isOpen));
      menuBtn.innerHTML = isOpen
        ? '<i class="fa-solid fa-xmark"></i>'
        : '<i class="fa-solid fa-bars"></i>';
    });

    document.querySelectorAll(".nav-link").forEach((link) => {
      link.addEventListener("click", () => {
        navMenu.classList.remove("open");
        menuBtn.setAttribute("aria-expanded", "false");
        menuBtn.innerHTML = '<i class="fa-solid fa-bars"></i>';
      });
    });
  }

  // Scroll Reveal
  const revealObserver = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("visible");
          revealObserver.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.12 }
  );

  document.querySelectorAll(".reveal").forEach((el) => revealObserver.observe(el));

  // Active Navigation Link & Back to Top
  const sections = document.querySelectorAll("main section[id]");
  const navLinks = document.querySelectorAll(".nav-link");
  const backTop = document.getElementById("back-to-top");

  function onScroll() {
    if (backTop) {
      backTop.classList.toggle("show", window.scrollY > 400);
    }
    let current = "home";
    sections.forEach((section) => {
      if (window.scrollY >= section.offsetTop - 130) {
        current = section.id;
      }
    });
    navLinks.forEach((link) => {
      link.classList.toggle("active", link.getAttribute("href") === `#${current}`);
    });
  }

  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  if (backTop) {
    backTop.addEventListener("click", () => {
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }

  // Image fallback handler
  document.querySelectorAll(".img-box img").forEach((img) => {
    img.addEventListener("error", () => img.classList.add("missing"));
  });

  // Footer Year
  const yearEl = document.getElementById("year");
  if (yearEl) {
    yearEl.textContent = String(new Date().getFullYear());
  }

  // Visitor Email Gate
  const visitorGate = document.getElementById("visitor-gate");
  const siteContent = document.getElementById("site-content");
  const visitorEmailForm = document.getElementById("visitor-email-form");
  const visitorEmailInput = document.getElementById("visitor-email");
  const visitorConsent = document.getElementById("visitor-consent");
  const visitorGateMessage = document.getElementById("visitor-gate-message");
  const visitorGateSubmit = document.getElementById("visitor-gate-submit");

  function unlockPortfolio() {
    if (visitorGate) {
      visitorGate.hidden = true;
      visitorGate.setAttribute("aria-hidden", "true");
    }
    if (siteContent) {
      siteContent.hidden = false;
    }
  }

  // Check if visitor already unlocked in this browser session
  try {
    if (sessionStorage.getItem("kairenz_visitor_unlocked") === "true") {
      unlockPortfolio();
    }
  } catch (_) {}

  // Also unlock automatically if redirected with ?developer-login=required
  const params = new URLSearchParams(window.location.search);
  if (params.get("developer-login") === "required") {
    unlockPortfolio();
  }

  if (visitorEmailForm) {
    visitorEmailForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      visitorGateMessage.textContent = "";
      visitorGateMessage.classList.remove("success");

      const email = visitorEmailInput.value.trim();

      if (!email || !visitorEmailInput.checkValidity()) {
        visitorGateMessage.textContent = "Please enter a valid email address.";
        visitorEmailInput.focus();
        return;
      }

      if (!visitorConsent.checked) {
        visitorGateMessage.textContent = "Please check the consent box to continue.";
        return;
      }

      visitorGateSubmit.disabled = true;
      visitorGateSubmit.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> <span>Verifying...</span>';

      try {
        const response = await fetch("/api/visitor-access", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "same-origin",
          body: JSON.stringify({ email, consent: true }),
        });

        const result = await response.json().catch(() => ({}));

        if (!response.ok || result.success !== true) {
          throw new Error(result.message || "Could not record your visit. Please try again.");
        }

        visitorGateMessage.textContent = "Access granted! Opening portfolio...";
        visitorGateMessage.classList.add("success");

        try {
          sessionStorage.setItem("kairenz_visitor_unlocked", "true");
        } catch (_) {}

        setTimeout(unlockPortfolio, 350);
      } catch (error) {
        visitorGateMessage.textContent =
          error.message === "Failed to fetch"
            ? "Network error: Unable to reach the server."
            : error.message;
      } finally {
        visitorGateSubmit.disabled = false;
        visitorGateSubmit.innerHTML = '<span>Unlock Portfolio</span> <i class="fa-solid fa-arrow-right"></i>';
      }
    });
  }

  // Developer Login Modal
  const loginModal = document.getElementById("developer-login-modal");
  const loginOpenBtn = document.getElementById("developer-login-open");
  const loginCloseBtn = document.getElementById("developer-login-close");
  const loginForm = document.getElementById("developer-login-form");
  const loginMessage = document.getElementById("developer-login-message");
  const loginSubmit = document.getElementById("developer-login-submit");

  function openDeveloperLogin() {
    if (!loginModal) return;
    loginModal.classList.add("open");
    loginModal.setAttribute("aria-hidden", "false");
    const userField = document.getElementById("developer-username");
    if (userField) userField.focus();
  }

  function closeDeveloperLogin() {
    if (!loginModal) return;
    loginModal.classList.remove("open");
    loginModal.setAttribute("aria-hidden", "true");
  }

  if (params.get("developer-login") === "required") {
    openDeveloperLogin();
  }

  if (loginOpenBtn) loginOpenBtn.addEventListener("click", openDeveloperLogin);
  if (loginCloseBtn) loginCloseBtn.addEventListener("click", closeDeveloperLogin);

  if (loginModal) {
    loginModal.addEventListener("click", (event) => {
      if (event.target === loginModal) closeDeveloperLogin();
    });
  }

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && loginModal && loginModal.classList.contains("open")) {
      closeDeveloperLogin();
    }
  });

  if (loginForm) {
    loginForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      loginMessage.textContent = "";
      loginMessage.classList.remove("success");

      const username = document.getElementById("developer-username").value.trim();
      const password = document.getElementById("developer-password").value;

      if (!username || !password) {
        loginMessage.textContent = "Please enter both username and password.";
        return;
      }

      loginSubmit.disabled = true;
      loginSubmit.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> <span>Authenticating...</span>';

      try {
        const response = await fetch("/api/login", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "same-origin",
          body: JSON.stringify({ username, password }),
        });

        const result = await response.json().catch(() => ({}));

        if (!response.ok || result.success !== true) {
          throw new Error(result.message || "Invalid credentials.");
        }

        loginMessage.textContent = "Authenticated! Redirecting to dashboard...";
        loginMessage.classList.add("success");
        loginForm.reset();
        window.location.href = result.redirect || "/admin";
      } catch (error) {
        loginMessage.textContent =
          error.message === "Failed to fetch"
            ? "Cannot connect to backend API."
            : error.message;
      } finally {
        loginSubmit.disabled = false;
        loginSubmit.innerHTML = '<i class="fa-solid fa-right-to-bracket"></i> <span>Sign In to Dashboard</span>';
      }
    });
  }
});
