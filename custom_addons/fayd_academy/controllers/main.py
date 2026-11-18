import json
import re

from odoo import exceptions
from odoo.http import Controller, request, route
from odoo.http.session import authenticate, logout

STUDENT_CODE_RE = re.compile(r"^FAYD-[A-Z0-9]{4}-[A-Z0-9]{4}$", re.IGNORECASE)


def get_fayd_prefs():
    """Read server-side cookies so every HTTP response renders the exact theme & lang with ZERO flash."""
    cookies = request.httprequest.cookies
    lang = cookies.get("fayd_lang") or "ar"
    if lang not in ("ar", "en"):
        lang = "ar"
    theme = cookies.get("fayd_theme") or "light"
    if theme not in ("light", "dark"):
        theme = "light"
    return lang, theme


def build_base_context(active_page="home"):
    lang, theme = get_fayd_prefs()
    is_en = lang == "en"
    cfg = request.env["fayd.settings"].get_singleton()
    user = request.env.user
    is_public = user._is_public()
    is_admin = (not is_public) and user.has_group("fayd_academy.group_admin")
    is_teacher = (not is_public) and (not is_admin) and user.has_group("fayd_academy.group_teacher")
    if is_admin:
        portal_url = "/odoo"
        portal_label = "Dashboard" if is_en else "لوحة الإدارة"
    elif is_teacher:
        portal_url = "/teacher"
        portal_label = "Teacher Portal" if is_en else "بوابة المعلم"
    else:
        portal_url = "/student"
        portal_label = "Student Portal" if is_en else "بوابة الطالب"

    return {
        "cfg": cfg,
        "fayd_lang": lang,
        "is_en": is_en,
        "dir_attr": "ltr" if is_en else "rtl",
        "theme": theme,
        "is_dark": theme == "dark",
        "active_page": active_page,
        "site_name": (cfg.name_en if is_en and cfg.name_en else cfg.name) or ("Fayd Academy" if is_en else "أكاديمية فيض"),
        "wa_num": cfg.whatsapp or "201141010334",
        "phone_num": cfg.phone or "+201141010334",
        "intro_video_url": cfg.intro_video_url or "https://www.khairukum.net/shared/media/khairukum-intro.mp4",
        "is_logged_in": not is_public,
        "user_name": user.name or "",
        "user_initial": (user.name or "F")[:1],
        "portal_url": portal_url,
        "portal_label": portal_label,
        "csrf_token": request.csrf_token(),
    }


def _pick(rec, field_ar, field_en, is_en, fallback=""):
    if is_en:
        val = getattr(rec, field_en, None)
        if val:
            return val
    return getattr(rec, field_ar, None) or fallback


class FaydPublicController(Controller):

    def _public_tracks(self):
        return request.env["fayd.track"].sudo().search(
            [("publish_on_website", "=", True), ("active", "=", True)],
            order="sequence asc, id asc",
        )

    def _public_teachers(self):
        return request.env["fayd.teacher"].sudo().search(
            [("publish_on_website", "=", True), ("state", "=", "active")],
            order="sequence asc, id asc",
        )

    def _public_packages(self):
        return request.env["fayd.package"].sudo().search(
            [("publish_on_website", "=", True), ("active", "=", True)],
            order="sequence asc, price asc",
        )

    def _group_package_tiers(self, packages, is_en):
        tiers = []
        seen = {}
        for pkg in packages:
            key = pkg.tier or pkg.name
            if key not in seen:
                entry = {
                    "tier_label": (pkg.tier_en if is_en and pkg.tier_en else pkg.tier) or key,
                    "is_featured": False,
                    "items": [],
                }
                seen[key] = entry
                tiers.append(entry)
            if pkg.is_featured:
                seen[key]["is_featured"] = True
            seen[key]["items"].append(pkg)
        return tiers

    def _role_home_url(self, user):
        if user.has_group("fayd_academy.group_admin"):
            return "/odoo"
        if user.has_group("fayd_academy.group_teacher"):
            return "/teacher"
        return "/student"

    @route("/", type="http", auth="public", methods=["GET"], sitemap=True)
    def page_home(self, **kw):
        ctx = build_base_context("home")
        ctx["tracks"] = self._public_tracks()[:3]
        ctx["pick"] = _pick
        return request.render("fayd_academy.page_home", ctx)

    @route("/tracks", type="http", auth="public", methods=["GET"], sitemap=True)
    def page_tracks(self, **kw):
        ctx = build_base_context("tracks")
        ctx["tracks"] = self._public_tracks()
        ctx["pick"] = _pick
        return request.render("fayd_academy.page_tracks", ctx)

    @route("/teachers", type="http", auth="public", methods=["GET"], sitemap=True)
    def page_teachers(self, **kw):
        ctx = build_base_context("teachers")
        ctx["teachers"] = self._public_teachers()
        ctx["pick"] = _pick
        return request.render("fayd_academy.page_teachers", ctx)

    @route("/packages", type="http", auth="public", methods=["GET"], sitemap=True)
    def page_packages(self, **kw):
        ctx = build_base_context("packages")
        pkgs = self._public_packages()
        ctx["tiers"] = self._group_package_tiers(pkgs, ctx["is_en"])
        ctx["pick"] = _pick
        return request.render("fayd_academy.page_packages", ctx)

    @route("/booking", type="http", auth="public", methods=["GET"], sitemap=True)
    def page_booking(self, track=None, pkg=None, teacher=None, **kw):
        ctx = build_base_context("booking")
        ctx["tracks"] = self._public_tracks()
        ctx["packages"] = self._public_packages()
        ctx["teachers"] = self._public_teachers()
        ctx["sel_track"] = int(track) if str(track or "").isdigit() else 0
        ctx["sel_pkg"] = int(pkg) if str(pkg or "").isdigit() else 0
        ctx["sel_teacher"] = int(teacher) if str(teacher or "").isdigit() else 0
        ctx["pick"] = _pick
        return request.render("fayd_academy.page_booking", ctx)

    @route("/contact", type="http", auth="public", methods=["GET"], sitemap=True)
    def page_contact(self, **kw):
        ctx = build_base_context("contact")
        ctx["pick"] = _pick
        return request.render("fayd_academy.page_contact", ctx)

    @route("/web/login", type="http", auth="public", methods=["GET", "POST"])
    def override_odoo_web_login(self, redirect=None, **kw):
        """Redirect ALL Odoo default /web/login hits straight to Fayd Academy's clean /login page."""
        if request.httprequest.method == "POST":
            return self.page_login(redirect=redirect, **kw)
        if redirect and redirect.startswith("/") and not redirect.startswith("//"):
            from urllib.parse import quote
            return request.redirect(f"/login?redirect={quote(redirect)}")
        return request.redirect("/login")

    @route(["/my", "/my/home"], type="http", auth="user", methods=["GET"])
    def override_odoo_my_portal(self, **kw):
        """Redirect Odoo's default /my straight to our dedicated white-label portal."""
        return request.redirect(self._role_home_url(request.env.user))

    @route(["/login", "/staff-login"], type="http", auth="public", methods=["GET", "POST"])
    def page_login(self, login=None, password=None, redirect=None, **kw):
        ctx = build_base_context("login")
        ctx["error"] = ""
        ctx["login_val"] = login or ""
        ctx["redirect_val"] = redirect or ""

        if request.httprequest.method == "GET" and not request.env.user._is_public():
            return request.redirect(self._role_home_url(request.env.user))

        if request.httprequest.method == "POST":
            raw_login = (login or "").strip()
            raw_pass = password or ""
            cfg = ctx["cfg"]
            domain = (cfg.student_login_domain or "student.fayd.academy").strip()
            actual_login = raw_login
            if raw_login and "@" not in raw_login and STUDENT_CODE_RE.match(raw_login):
                # Support both email-based student accounts and legacy FAYD-XXXX-XXXX codes transparently
                stu = request.env["fayd.student"].sudo().search([("student_code", "=ilike", raw_login)], limit=1)
                if stu and stu.user_id:
                    actual_login = stu.user_id.login
                else:
                    actual_login = f"{raw_login.lower()}@{domain}"
            try:
                auth_info = authenticate(
                    request.session,
                    request.env,
                    {"login": actual_login, "password": raw_pass, "type": "password"},
                )
                uid = auth_info["uid"]
                user = request.env["res.users"].sudo().browse(uid)
                target = redirect if (redirect and redirect.startswith("/") and not redirect.startswith("//")) else self._role_home_url(user)
                return request.redirect(target)
            except exceptions.AccessDenied:
                ctx["error"] = (
                    "Invalid email or password. Please check your credentials and try again."
                    if ctx["is_en"]
                    else "البريد الإلكتروني أو كلمة المرور غير صحيحة. يرجى التأكد والمحاولة مجدداً."
                )

        return request.render("fayd_academy.page_login", ctx)

    @route("/signup", type="http", auth="public", methods=["GET", "POST"])
    def page_signup(self, **kw):
        ctx = build_base_context("signup")
        ctx["tracks"] = self._public_tracks()
        ctx["pick"] = _pick
        ctx["error"] = ""
        ctx["form"] = kw

        if request.httprequest.method == "GET" and not request.env.user._is_public():
            return request.redirect(self._role_home_url(request.env.user))

        if request.httprequest.method == "POST":
            from datetime import date
            is_en = ctx["is_en"]
            account_type = (kw.get("account_type") or "guardian").strip()
            email = (kw.get("email") or "").strip().lower()
            dial = (kw.get("country_code") or "+20").strip()
            if not dial.startswith("+"):
                dial = "+" + dial
            phone_raw = (kw.get("phone") or "").strip().lstrip("0")
            phone = f"{dial}{phone_raw}" if phone_raw and not phone_raw.startswith("+") else phone_raw
            password = kw.get("password") or ""
            full_name = (kw.get("full_name") or "").strip()
            g_gender = "female" if kw.get("g_gender") == "female" else "male"
            g_dob = (kw.get("g_dob") or "").strip()
            country_tz = (kw.get("country_tz") or "").strip()
            relation = (kw.get("g_rel") or "أب").strip()
            child_name = (kw.get("child_name") or "").strip()
            c_gender = "female" if kw.get("c_gender") == "female" else "male"
            c_dob = (kw.get("c_dob") or "").strip()
            teacher_pref = (kw.get("teacher_pref") or "any").strip()
            track_id = int(kw.get("track_id")) if str(kw.get("track_id") or "").isdigit() else False
            ui_lang = kw.get("ui_lang") if kw.get("ui_lang") in ("ar", "en") else ctx["fayd_lang"]
            notes = (kw.get("notes") or "").strip()
            goals = request.httprequest.form.getlist("goals") if hasattr(request.httprequest, "form") else []
            level = (kw.get("current_level") or "").strip()

            def _age_from_dob(dob_str, default_age):
                try:
                    d = date.fromisoformat(dob_str)
                    today = date.today()
                    return max(3, min(90, today.year - d.year - ((today.month, today.day) < (d.month, d.day))))
                except Exception:
                    return default_age

            stu_age = _age_from_dob(g_dob, 22) if account_type == "adult" else _age_from_dob(c_dob, 8)
            stu_gender = g_gender if account_type == "adult" else c_gender

            if not email or "@" not in email or not full_name or not phone_raw:
                ctx["error"] = "Please fill in all required fields (*)." if is_en else "يرجى تعبئة جميع الحقول المطلوبة (*)."
                return request.render("fayd_academy.page_signup", ctx)
            if len(password) < 8:
                ctx["error"] = "Password must be at least 8 characters." if is_en else "يجب أن تكون كلمة المرور ٨ أحرف على الأقل."
                return request.render("fayd_academy.page_signup", ctx)
            if account_type == "guardian" and not child_name:
                ctx["error"] = "Please enter your first child's full name." if is_en else "يرجى إدخال الاسم الكامل للطفل الأول."
                return request.render("fayd_academy.page_signup", ctx)

            existing = request.env["res.users"].sudo().with_context(active_test=False).search([("login", "=", email)], limit=1)
            if existing:
                ctx["error"] = "This email is already registered. Please sign in instead." if is_en else "هذا البريد الإلكتروني مسجّل بالفعل. يمكنك تسجيل الدخول مباشرة."
                return request.render("fayd_academy.page_signup", ctx)

            portal_group = request.env.ref("base.group_portal")
            user = request.env["res.users"].sudo().create({
                "name": full_name,
                "login": email,
                "password": password,
                "lang": "ar_001",
                "group_ids": [(6, 0, [portal_group.id])],
            })

            meta_summary = (
                f"نوع الحساب: {'طالب (18+)' if account_type == 'adult' else 'ولي أمر (' + relation + ')'} · "
                f"الدولة/المنطقة: {country_tz or '-'} · المستوى: {level or '-'} · "
                f"تفضيل المعلم: {teacher_pref} · الأهداف: {', '.join(goals) or '-'}"
            )
            guardian = request.env["fayd.guardian"].sudo().create({
                "name": full_name,
                "phone": phone,
                "whatsapp": phone.replace("+", ""),
                "email": email,
                "user_id": user.id,
                "notes": meta_summary,
            })

            stu_name = full_name if account_type == "adult" else child_name
            student = request.env["fayd.student"].sudo().create({
                "name": stu_name,
                "age": stu_age,
                "gender": stu_gender,
                "guardian_id": guardian.id,
                "user_id": user.id if account_type == "adult" else False,
                "email": email if account_type == "adult" else False,
                "notes": f"{meta_summary}\n{notes}".strip(),
            })

            request.env["fayd.booking"].sudo().create({
                "request_type": "trial_booking",
                "guardian_name": full_name,
                "phone": phone,
                "email": email,
                "child_name": stu_name,
                "child_age": stu_age,
                "track_id": track_id or False,
                "notes": f"[تسجيل حساب جديد] {meta_summary} · {notes}",
            })

            if track_id:
                Teacher = request.env["fayd.teacher"].sudo()
                tch = Teacher.search([("state", "=", "active"), ("track_ids", "in", [track_id])], order="sequence asc, id asc", limit=1) or Teacher.search([("state", "=", "active")], order="sequence asc, id asc", limit=1)
                if tch:
                    enr = request.env["fayd.enrollment"].sudo().create({
                        "student_id": student.id,
                        "track_id": track_id,
                        "teacher_id": tch.id,
                    })
                    enr.action_activate()

            authenticate(request.session, request.env, {"login": email, "password": password, "type": "password"})
            resp = request.redirect("/student")
            resp.set_cookie("fayd_lang", ui_lang, max_age=31536000, path="/", samesite="Lax")
            return resp

        return request.render("fayd_academy.page_signup", ctx)

    @route("/logout", type="http", auth="public", methods=["GET", "POST"])
    def page_logout(self, **kw):
        logout(request.session, keep_db=True)
        return request.redirect("/")

    @route("/api/v1/prefs", type="http", auth="public", methods=["POST"], csrf=False)
    def api_prefs(self, **kw):
        try:
            data = json.loads(request.httprequest.data.decode("utf-8") or "{}")
        except Exception:
            data = kw or {}
        resp = request.make_json_response({"ok": True})
        if data.get("lang") in ("ar", "en"):
            resp.set_cookie("fayd_lang", data["lang"], max_age=31536000, path="/", samesite="Lax")
        if data.get("theme") in ("light", "dark"):
            resp.set_cookie("fayd_theme", data["theme"], max_age=31536000, path="/", samesite="Lax")
        return resp

    @route("/api/v1/booking", type="http", auth="public", methods=["POST"], csrf=False)
    def api_booking(self, **kw):
        try:
            payload = json.loads(request.httprequest.data.decode("utf-8") or "{}")
        except Exception:
            payload = dict(kw)

        if str(payload.get("website_hp") or "").strip():
            return request.make_json_response({"ok": True, "reference": "OK"})

        gname = str(payload.get("guardian_name") or "").strip()
        phone = str(payload.get("phone") or "").strip()
        if not gname or not phone:
            return request.make_json_response({"ok": False, "error": "missing_required"}, status=400)

        def _int_or_false(val):
            try:
                iv = int(val)
                return iv if iv > 0 else False
            except Exception:
                return False

        vals = {
            "request_type": "contact_inquiry" if payload.get("request_type") == "contact_inquiry" else "trial_booking",
            "guardian_name": gname,
            "phone": phone,
            "email": str(payload.get("email") or "").strip() or False,
            "child_name": str(payload.get("child_name") or "").strip() or False,
            "child_age": _int_or_false(payload.get("child_age")) or 0,
            "track_id": _int_or_false(payload.get("track_id")),
            "package_id": _int_or_false(payload.get("package_id")),
            "teacher_id": _int_or_false(payload.get("teacher_id")),
            "preferred_days": str(payload.get("preferred_days") or "").strip() or False,
            "notes": str(payload.get("notes") or "").strip() or False,
        }
        rec = request.env["fayd.booking"].sudo().create(vals)
        return request.make_json_response({"ok": True, "reference": rec.name})
