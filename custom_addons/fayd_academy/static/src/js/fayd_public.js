/* Fayd Academy (أكاديمية فيض) — Standalone Public Site Interactions (Cookie-Synced Dark/EN, Video, Modal, API) */
(function () {
  "use strict";

  function savePref(payload) {
    if (payload.theme) {
      document.cookie = "fayd_theme=" + payload.theme + "; path=/; max-age=31536000; SameSite=Lax";
      try { localStorage.setItem("fayd_theme", payload.theme); } catch (_e) {}
    }
    if (payload.lang) {
      document.cookie = "fayd_lang=" + payload.lang + "; path=/; max-age=31536000; SameSite=Lax";
      try { localStorage.setItem("fayd_lang", payload.lang); } catch (_e) {}
    }
    return fetch("/api/v1/prefs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).catch(function () {});
  }

  function isEn() {
    return document.documentElement.getAttribute("lang") === "en";
  }

  document.addEventListener("DOMContentLoaded", function () {
    // 1. Same-page nav guard (rock-solid: clicking active nav item never reloads!)
    document.querySelectorAll("a.fayd-nav-item, a.fayd-brand").forEach(function (link) {
      link.addEventListener("click", function (ev) {
        var href = link.getAttribute("href");
        if (href && href === window.location.pathname && !window.location.search) {
          ev.preventDefault();
          if (window.scrollY > 40) window.scrollTo({ top: 0, behavior: "smooth" });
        }
      });
    });

    // 2. Instant Theme Toggle (Zero reload, cookie-persisted across ALL routes!)
    var themeBtn = document.getElementById("faydThemeToggle");
    var sunIc = document.getElementById("faydSunIc");
    var moonIc = document.getElementById("faydMoonIc");
    function syncThemeIcons() {
      var dark = document.documentElement.classList.contains("fayd-dark");
      if (sunIc) sunIc.style.display = dark ? "block" : "none";
      if (moonIc) moonIc.style.display = dark ? "none" : "block";
    }
    syncThemeIcons();
    if (themeBtn) {
      themeBtn.addEventListener("click", function () {
        var nextDark = !document.documentElement.classList.contains("fayd-dark");
        document.documentElement.classList.toggle("fayd-dark", nextDark);
        syncThemeIcons();
        savePref({ theme: nextDark ? "dark" : "light" });
      });
    }

    // 3. Server-Side Bilingual AR / EN Toggle (Zero flash: cookie updated then clean server render)
    var langBtn = document.getElementById("faydLangToggle");
    if (langBtn) {
      langBtn.addEventListener("click", function () {
        var nextLang = isEn() ? "ar" : "en";
        savePref({ lang: nextLang }).finally(function () {
          window.location.reload();
        });
      });
    }

    // 4. Intro Video Play Button
    var playBtn = document.getElementById("faydPlayIntroBtn");
    var poster = document.getElementById("faydVideoPoster");
    var vidEl = document.getElementById("faydIntroVideo");
    if (playBtn && poster && vidEl) {
      playBtn.addEventListener("click", function () {
        poster.classList.add("hidden");
        vidEl.classList.add("playing");
        if (!vidEl.getAttribute("src")) {
          vidEl.setAttribute("src", vidEl.getAttribute("data-src") || "");
        }
        vidEl.play().catch(function () {});
      });
    }

    // 5. FAQ Accordion
    document.querySelectorAll(".fayd-faq-q").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var item = btn.closest(".fayd-faq-item");
        if (!item) return;
        var wasOpen = item.classList.contains("open");
        document.querySelectorAll(".fayd-faq-item.open").forEach(function (o) { o.classList.remove("open"); });
        if (!wasOpen) item.classList.add("open");
      });
    });

    // 6. Show/Hide Password Eye Toggle
    document.querySelectorAll("[data-toggle-pass]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var inp = btn.closest(".fayd-pass-wrap") && btn.closest(".fayd-pass-wrap").querySelector("input");
        if (!inp) return;
        inp.type = inp.type === "password" ? "text" : "password";
      });
    });

    // 7. Organized Uniform 2-Column Signup Account-Type Toggle (Guardian vs Adult 18+)
    var segBtns = document.querySelectorAll(".fayd-seg-btn[data-acct-type]");
    var acctInput = document.getElementById("faydAcctTypeInput");
    var signupShell = document.getElementById("faydSignupShell");
    var childBlock = document.getElementById("faydChildSection");
    var relGroup = document.getElementById("faydRelGroup");
    var langGroup = document.getElementById("faydLangGroup");
    var childNameInput = document.getElementById("faydChildNameInput");
    var childDobInput = document.getElementById("faydChildDobInput");
    var personTitle = document.getElementById("faydPersonSecTitle");
    var learnNum = document.getElementById("faydLearnSecNum");
    if (segBtns.length && acctInput) {
      function setAcctType(t) {
        acctInput.value = t;
        segBtns.forEach(function (b) { b.classList.toggle("active", b.getAttribute("data-acct-type") === t); });
        var isGuardian = t === "guardian";
        if (signupShell) signupShell.classList.toggle("is-adult", !isGuardian);
        if (childBlock) childBlock.style.display = isGuardian ? "block" : "none";
        if (relGroup) relGroup.style.display = isGuardian ? "block" : "none";
        if (langGroup) langGroup.style.display = isGuardian ? "none" : "block";
        if (childNameInput) childNameInput.required = isGuardian;
        if (childDobInput) childDobInput.required = isGuardian;
        if (learnNum) learnNum.textContent = isGuardian ? "03" : "02";
        if (personTitle) {
          var en = isEn();
          personTitle.textContent = isGuardian
            ? (en ? "Account & Guardian Details" : "بيانات الحساب ووليّ الأمر")
            : (en ? "Account & Student Details" : "بيانات الحساب والطالب");
        }
      }
      segBtns.forEach(function (b) {
        b.addEventListener("click", function () { setAcctType(b.getAttribute("data-acct-type")); });
      });
      setAcctType(acctInput.value || "guardian");
    }

    // 8. Native JSON API Forms (/api/v1/booking)
    function bindApiForm(formId, msgId, okAr, okEn) {
      var form = document.getElementById(formId);
      var msgBox = document.getElementById(msgId);
      if (!form) return;
      form.addEventListener("submit", function (ev) {
        ev.preventDefault();
        var btn = form.querySelector('button[type="submit"]');
        var origText = btn ? btn.textContent : "";
        var fd = new FormData(form);
        var payload = {};
        fd.forEach(function (v, k) { payload[k] = v; });
        if (btn) { btn.disabled = true; btn.textContent = "..."; }
        fetch("/api/v1/booking", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        })
          .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
          .then(function (data) {
            if (msgBox) {
              msgBox.className = "fayd-form-msg ok";
              msgBox.textContent = (isEn() ? okEn : okAr) + (data.reference ? " (" + data.reference + ")" : "");
            }
            form.reset();
          })
          .catch(function () {
            if (msgBox) {
              msgBox.className = "fayd-form-msg err";
              msgBox.textContent = isEn() ? "Please enter your name and phone number." : "يرجى إدخال الاسم ورقم الهاتف والمحاولة مجدداً.";
            }
          })
          .finally(function () {
            if (btn) { btn.disabled = false; btn.textContent = origText; }
          });
      });
    }
    bindApiForm("faydBookingForm", "faydBookingMsg", "تم استلام طلب الحجز التجريبي بنجاح! سنتواصل معكم قريباً.", "Trial booking request received! Our coordinator will contact you shortly.");
    bindApiForm("faydContactForm", "faydContactMsg", "تم استلام رسالتكم بنجاح! سيتواصل معكم فريقنا قريباً.", "Your message has been received! Our team will respond shortly.");
    bindApiForm("faydModalSignupForm", "faydModalSignupMsg", "تم تسجيل طلبكم بنجاح! سنتواصل معكم لتفعيل الحساب.", "Registration submitted! Our coordinator will activate your account shortly.");
  });
})();
