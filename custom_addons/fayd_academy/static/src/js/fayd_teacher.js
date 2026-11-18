/* Fayd Academy — Teacher Portal JS (/teacher) */
(function () {
  "use strict";

  function savePref(payload) {
    if (payload.theme) document.cookie = "fayd_theme=" + payload.theme + "; path=/; max-age=31536000; SameSite=Lax";
    if (payload.lang) document.cookie = "fayd_lang=" + payload.lang + "; path=/; max-age=31536000; SameSite=Lax";
    return fetch("/api/v1/prefs", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }).catch(function () {});
  }

  document.addEventListener("DOMContentLoaded", function () {
    var themeBtn = document.getElementById("fpThemeToggle");
    if (themeBtn) {
      themeBtn.addEventListener("click", function () {
        var dark = !document.documentElement.classList.contains("fayd-dark");
        document.documentElement.classList.toggle("fayd-dark", dark);
        savePref({ theme: dark ? "dark" : "light" });
      });
    }
    var langBtn = document.getElementById("fpLangToggle");
    if (langBtn) {
      langBtn.addEventListener("click", function () {
        var nextLang = document.documentElement.getAttribute("lang") === "en" ? "ar" : "en";
        savePref({ lang: nextLang }).finally(function () { window.location.reload(); });
      });
    }

    function openTab(key) {
      document.querySelectorAll(".fp-tab-btn").forEach(function (b) { b.classList.toggle("active", b.getAttribute("data-tab") === key); });
      document.querySelectorAll(".fp-panel").forEach(function (p) { p.classList.toggle("active", p.getAttribute("data-panel") === key); });
    }
    document.querySelectorAll("[data-tab]").forEach(function (btn) {
      btn.addEventListener("click", function () { openTab(btn.getAttribute("data-tab")); });
    });

    // Modals (Add Session, Write Report, Edit Report)
    document.querySelectorAll("[data-open-modal]").forEach(function (tr) {
      tr.addEventListener("click", function () {
        var m = document.getElementById(tr.getAttribute("data-open-modal"));
        if (!m) return;
        if (tr.dataset.sessionId) {
          var sIn = m.querySelector('input[name="session_id"]');
          if (sIn) sIn.value = tr.dataset.sessionId;
          var sLbl = m.querySelector("[data-session-label]");
          if (sLbl) sLbl.textContent = tr.dataset.sessionLabel || "";
        }
        if (tr.dataset.reportId) {
          var rIn = m.querySelector('input[name="report_id"]');
          if (rIn) rIn.value = tr.dataset.reportId;
          var rRat = m.querySelector('select[name="rating"]');
          if (rRat && tr.dataset.reportRating) rRat.value = tr.dataset.reportRating;
          var rSum = m.querySelector('textarea[name="summary"]');
          if (rSum) rSum.value = tr.dataset.reportSummary || "";
          var rHw = m.querySelector('textarea[name="homework"]');
          if (rHw) rHw.value = tr.dataset.reportHomework || "";
          var rSc = m.querySelector('input[name="score"]');
          if (rSc) rSc.value = tr.dataset.reportScore || "90";
        }
        m.classList.add("open");
      });
    });
    document.querySelectorAll(".fp-modal-bg").forEach(function (m) {
      m.addEventListener("click", function (ev) { if (ev.target === m) m.classList.remove("open"); });
      m.querySelectorAll("[data-close-modal]").forEach(function (c) {
        c.addEventListener("click", function () { m.classList.remove("open"); });
      });
    });
  });
})();
