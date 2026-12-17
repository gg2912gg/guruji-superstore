// Guruji Superstore - Shared PWA App Install & Service Worker Manager
(function () {
  let deferredInstallPrompt = null;

  function isStandaloneApp() {
    return (
      (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches) ||
      window.navigator.standalone === true
    );
  }

  function isIosDevice() {
    return /iphone|ipad|ipod/i.test(window.navigator.userAgent || "");
  }

  // Register root-scope service worker
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch((err) => {
        console.warn("SW registration skipped:", err);
      });
    });
  }

  // Capture browser's native install prompt as early as possible
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferredInstallPrompt = e;
    showInstallControls();
  });

  window.addEventListener("appinstalled", () => {
    deferredInstallPrompt = null;
    hideAllInstallUI();
    try {
      localStorage.setItem("gsm_app_installed", "1");
    } catch (err) {}
  });

  function showInstallControls() {
    if (isStandaloneApp()) return;
    document.querySelectorAll(".pwa-install-trigger").forEach((el) => {
      el.style.display = el.dataset.display || "inline-flex";
    });
  }

  function hideAllInstallUI() {
    document.querySelectorAll(".pwa-install-trigger").forEach((el) => {
      el.style.display = "none";
    });
    const autoModal = document.getElementById("app-install-modal");
    if (autoModal) autoModal.classList.remove("open");
  }

  async function triggerAppInstall(isAdminApp) {
    if (deferredInstallPrompt) {
      try {
        deferredInstallPrompt.prompt();
        const choice = await deferredInstallPrompt.userChoice;
        deferredInstallPrompt = null;
        if (choice && choice.outcome === "accepted") {
          hideAllInstallUI();
          return;
        }
      } catch (err) {
        console.warn("Native install prompt error:", err);
      }
    }

    // Fallback platform-specific visual install instructions
    showManualInstallInstructions(isAdminApp);
  }

  function showManualInstallInstructions(isAdminApp) {
    const appLabel = isAdminApp ? "Guruji Superstore Admin" : "Guruji Superstore";
    const guideEl = document.getElementById("pwa-manual-guide");
    const popupModal = document.getElementById("app-install-modal");

    if (guideEl && popupModal) {
      guideEl.style.display = "block";
      if (isIosDevice()) {
        guideEl.innerHTML = `
          <strong>Install ${appLabel} on iPhone / iPad:</strong><br>
          1. Tap the <strong>Share ⬆️</strong> button in Safari.<br>
          2. Scroll down & tap <strong>"Add to Home Screen" ➕</strong> → <strong>Add</strong>.
        `;
      } else {
        guideEl.innerHTML = `
          <strong>Install ${appLabel} on Android / Chrome:</strong><br>
          1. Tap the <strong>⋮ (3 dots)</strong> menu at top-right of browser.<br>
          2. Tap <strong>"Add to Home screen"</strong> or <strong>"Install app"</strong>.
        `;
      }
      popupModal.classList.add("open");
      return;
    }

    // Simple fallback alert if invoked on a page without the install modal
    if (isIosDevice()) {
      alert(`To install ${appLabel} App:\n1. Tap Share button at bottom of Safari\n2. Tap "Add to Home Screen"`);
    } else {
      alert(`To install ${appLabel} App:\n1. Tap browser menu (⋮)\n2. Tap "Install app" or "Add to Home screen"`);
    }
  }

  function dismissAutoInstallPopup() {
    const popupModal = document.getElementById("app-install-modal");
    if (popupModal) popupModal.classList.remove("open");
    try {
      sessionStorage.setItem("gsm_install_dismissed", "1");
    } catch (err) {}
  }

  function maybeShowAutoInstallPopup() {
    if (isStandaloneApp()) {
      hideAllInstallUI();
      return;
    }

    showInstallControls();

    const popupModal = document.getElementById("app-install-modal");
    if (!popupModal) return;

    let dismissed = false;
    try {
      dismissed = sessionStorage.getItem("gsm_install_dismissed") === "1";
    } catch (err) {}

    if (!dismissed) {
      setTimeout(() => {
        // Only auto-open if no other modal (cart/checkout/society) is already open
        const anyOpenModal = document.querySelector(".modal-overlay.open");
        if (!anyOpenModal && !isStandaloneApp()) {
          popupModal.classList.add("open");
        }
      }, 900);
    }
  }

  document.addEventListener("DOMContentLoaded", maybeShowAutoInstallPopup);

  window.gsmPwa = {
    isStandaloneApp,
    triggerAppInstall,
    dismissAutoInstallPopup,
    openInstallPopup: () => {
      const popupModal = document.getElementById("app-install-modal");
      const guideEl = document.getElementById("pwa-manual-guide");
      if (guideEl) guideEl.style.display = "none";
      if (popupModal) popupModal.classList.add("open");
    }
  };
})();
