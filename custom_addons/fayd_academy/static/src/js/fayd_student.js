/* Fayd Academy — Student Portal JS (/student) */
(function () {
  "use strict";

  function savePref(payload) {
    if (payload.theme) document.cookie = "fayd_theme=" + payload.theme + "; path=/; max-age=31536000; SameSite=Lax";
    if (payload.lang) document.cookie = "fayd_lang=" + payload.lang + "; path=/; max-age=31536000; SameSite=Lax";
    return fetch("/api/v1/prefs", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }).catch(function () {});
  }

  document.addEventListener("DOMContentLoaded", function () {
    // 1. Theme & Language Toggles (Synced across Public + Student + Teacher)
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

    // 2. Tabs
    function openTab(key) {
      document.querySelectorAll(".fp-tab-btn").forEach(function (b) { b.classList.toggle("active", b.getAttribute("data-tab") === key); });
      document.querySelectorAll(".fp-panel").forEach(function (p) { p.classList.toggle("active", p.getAttribute("data-panel") === key); });
      var pop = document.getElementById("fpAvatarPop");
      if (pop) pop.classList.remove("open");
    }
    document.querySelectorAll("[data-tab]").forEach(function (btn) {
      btn.addEventListener("click", function () { openTab(btn.getAttribute("data-tab")); });
    });

    // 3. Avatar Popover
    var avBtn = document.getElementById("fpAvatarBtn");
    var pop = document.getElementById("fpAvatarPop");
    if (avBtn && pop) {
      avBtn.addEventListener("click", function (ev) { ev.stopPropagation(); pop.classList.toggle("open"); });
      document.addEventListener("click", function () { pop.classList.remove("open"); });
    }

    // 4. Copy Student Code
    document.querySelectorAll("[data-copy-code]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var code = btn.getAttribute("data-copy-code") || "";
        if (navigator.clipboard) navigator.clipboard.writeText(code).catch(function () {});
        var old = btn.textContent;
        btn.textContent = document.documentElement.getAttribute("lang") === "en" ? "Copied!" : "تم النسخ!";
        setTimeout(function () { btn.textContent = old; }, 1600);
      });
    });

    // 5. Winding SVG Map Node Details Modal (ST-04 — delegated for reliable SVG clicks)
    var modal = document.getElementById("fpNodeModal");
    document.addEventListener("click", function (ev) {
      var g = ev.target && ev.target.closest ? ev.target.closest(".fp-node-g") : null;
      if (!g || !modal) return;
      var en = document.documentElement.getAttribute("lang") === "en";
      var st = g.getAttribute("data-state") || "locked";
      var sc = g.getAttribute("data-score") || "0";
      var stateTxt = st === "completed" ? (en ? "Mastered" : "مكتملة") : (st === "in_progress" ? (en ? "In Progress" : "جاري التعلم") : (en ? "Locked" : "مغلقة"));
      document.getElementById("fpNmTitle").textContent = g.getAttribute("data-title") || "";
      document.getElementById("fpNmUnit").textContent = g.getAttribute("data-unit") || "";
      document.getElementById("fpNmState").textContent = stateTxt + (Number(sc) ? " · " + sc + "%" : "");
      var ruleEl = document.getElementById("fpNmRule");
      if (ruleEl) ruleEl.textContent = g.getAttribute("data-rule") || "";
      document.getElementById("fpNmDesc").textContent = g.getAttribute("data-desc") || (en ? "Structured curriculum milestone." : "محطة تعليمية ضمن الخطة المعتمدة.");
      document.getElementById("fpNmNote").textContent = g.getAttribute("data-note") || (en ? "No teacher notes recorded yet." : "لا توجد ملاحظات مسجلة من المعلم بعد.");
      modal.classList.add("open");
    });
    if (modal) {
      modal.addEventListener("click", function (ev) { if (ev.target === modal) modal.classList.remove("open"); });
      var cBtn = document.getElementById("fpNmClose");
      if (cBtn) cBtn.addEventListener("click", function () { modal.classList.remove("open"); });
    }

    // 6. Guardian "+ Add Child" Modal
    var addBtn = document.getElementById("fpOpenAddChildBtn");
    var addModal = document.getElementById("fpAddChildModal");
    var addClose = document.getElementById("fpAddChildClose");
    if (addBtn && addModal) {
      addBtn.addEventListener("click", function () { addModal.classList.add("open"); });
      if (addClose) addClose.addEventListener("click", function () { addModal.classList.remove("open"); });
      addModal.addEventListener("click", function (ev) { if (ev.target === addModal) addModal.classList.remove("open"); });
    }
  });
})();
