from datetime import datetime, timedelta
from urllib.parse import quote

from odoo.exceptions import AccessError, UserError
from odoo.http import Controller, request, route

from .main import _pick, build_base_context


class FaydTeacherPortalController(Controller):

    def _current_teacher(self):
        return request.env["fayd.teacher"].search([("user_id", "=", request.env.uid)], limit=1)

    @route("/teacher", type="http", auth="user", methods=["GET"])
    def teacher_portal(self, student_id=None, msg=None, err=None, **kw):
        if not request.env.user.has_group("fayd_academy.group_teacher"):
            return request.redirect("/student")

        teacher = self._current_teacher()
        ctx = build_base_context("teacher")
        is_admin = request.env.user.has_group("fayd_academy.group_admin")
        edit_hours = ctx["cfg"].report_edit_hours or 24
        now = datetime.now()

        enr_domain = [("state", "=", "active")]
        if teacher and not is_admin:
            enr_domain.append(("teacher_id", "=", teacher.id))
        enrollments = request.env["fayd.enrollment"].search(enr_domain, order="id desc")
        students = enrollments.mapped("student_id")

        sess_domain = [("teacher_id", "=", teacher.id)] if (teacher and not is_admin) else []
        sessions = request.env["fayd.session"].search(sess_domain, order="scheduled_at desc", limit=40)
        reports = request.env["fayd.session.report"].search(sess_domain, order="submitted_at desc", limit=40)
        pending_sessions = sessions.filtered(lambda s: s.state in ("scheduled", "completed") and not s.has_report)

        # Build student summary rows with last session info
        student_cards = []
        for enr in enrollments:
            st = enr.student_id
            st_sessions = sessions.filtered(lambda s: s.student_id.id == st.id)
            st_reports = reports.filtered(lambda r: r.student_id.id == st.id)
            last_ses = st_sessions[:1]
            cur_prog = enr.progress_ids.filtered(lambda p: p.state == "in_progress")[:1]
            student_cards.append({
                "enrollment": enr,
                "student": st,
                "last_session": last_ses,
                "reports_count": len(st_reports),
                "current_node": cur_prog.node_id if cur_prog else False,
            })

        # Compute remaining edit hours for each report
        report_rows = []
        for r in reports:
            rem_h = 0
            if r.submitted_at and not r.is_locked:
                delta = (r.submitted_at + timedelta(hours=edit_hours)) - now
                rem_h = max(1, int(delta.total_seconds() // 3600))
            report_rows.append({
                "rec": r,
                "remaining_hours": rem_h,
                "audit_count": len(r.audit_ids),
            })

        selected_student = False
        selected_enr = False
        selected_units = []
        selected_reports = request.env["fayd.session.report"]
        if student_id and str(student_id).isdigit():
            cand = students.filtered(lambda s: s.id == int(student_id))[:1]
            if cand:
                selected_student = cand
                selected_enr = enrollments.filtered(lambda e: e.student_id.id == cand.id)[:1]
                selected_reports = reports.filtered(lambda r: r.student_id.id == cand.id)[:10]
                if selected_enr:
                    progs = selected_enr.progress_ids.sorted(
                        key=lambda p: (p.unit_id.sequence if p.unit_id else 0, p.node_sequence, p.id)
                    )
                    umap = {}
                    for pr in progs:
                        uk = pr.unit_id.id if pr.unit_id else 0
                        if uk not in umap:
                            entry = {
                                "title": _pick(pr.unit_id, "name", "name_en", ctx["is_en"], "") if pr.unit_id else "",
                                "items": [],
                            }
                            umap[uk] = entry
                            selected_units.append(entry)
                        umap[uk]["items"].append(pr)

        ctx.update({
            "teacher": teacher,
            "is_admin": is_admin,
            "enrollments": enrollments,
            "students": students,
            "student_cards": student_cards,
            "sessions": sessions,
            "pending_sessions": pending_sessions,
            "reports": reports,
            "report_rows": report_rows,
            "selected_student": selected_student,
            "selected_enr": selected_enr,
            "selected_units": selected_units,
            "selected_reports": selected_reports,
            "kpi_students": len(students),
            "kpi_upcoming": len(sessions.filtered(lambda s: s.state == "scheduled")),
            "kpi_reports": len(reports),
            "kpi_pending": len(pending_sessions),
            "flash_msg": msg or "",
            "flash_err": err or "",
            "pick": _pick,
        })
        return request.render("fayd_academy.teacher_portal_page", ctx)

    @route("/teacher/session/create", type="http", auth="user", methods=["POST"])
    def teacher_create_session(self, enrollment_id=None, scheduled_at=None, duration_minutes=40, node_id=None, meeting_url=None, **kw):
        if not request.env.user.has_group("fayd_academy.group_teacher"):
            return request.redirect("/student")
        try:
            enr = request.env["fayd.enrollment"].browse(int(enrollment_id))
            dt_str = (scheduled_at or "").replace("T", " ").strip()
            if len(dt_str) == 16:
                dt_str += ":00"
            dt_val = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S") if dt_str else datetime.now()
            resolved_node_id = int(node_id) if str(node_id or "").isdigit() else False
            if not resolved_node_id and enr:
                cur_prog = enr.progress_ids.filtered(lambda p: p.state == "in_progress")[:1]
                if cur_prog:
                    resolved_node_id = cur_prog.node_id.id
            request.env["fayd.session"].create({
                "enrollment_id": enr.id,
                "teacher_id": enr.teacher_id.id,
                "scheduled_at": dt_val,
                "duration_minutes": int(duration_minutes or 40),
                "node_id": resolved_node_id,
                "meeting_url": (meeting_url or "").strip() or False,
            })
            return request.redirect("/teacher?msg=session_created")
        except (UserError, AccessError, ValueError) as exc:
            return request.redirect(f"/teacher?err={quote(str(exc), safe='')}")

    @route("/teacher/report/submit", type="http", auth="user", methods=["POST"])
    def teacher_submit_report(self, session_id=None, node_id=None, attendance="present", rating="excellent", score=90, summary="", strengths="", homework="", teacher_notes="", mark_node_completed=None, **kw):
        if not request.env.user.has_group("fayd_academy.group_teacher"):
            return request.redirect("/student")
        try:
            sess = request.env["fayd.session"].browse(int(session_id))
            resolved_node_id = int(node_id) if str(node_id or "").isdigit() else (sess.node_id.id if sess.node_id else False)
            if not resolved_node_id and sess.enrollment_id:
                cur_prog = sess.enrollment_id.progress_ids.filtered(lambda p: p.state == "in_progress")[:1]
                if cur_prog:
                    resolved_node_id = cur_prog.node_id.id
            request.env["fayd.session.report"].create({
                "session_id": sess.id,
                "node_id": resolved_node_id,
                "attendance": attendance or "present",
                "rating": rating or "excellent",
                "score": int(score or 90),
                "summary": (summary or "").strip() or "تمت الحلقة بنجاح",
                "strengths": (strengths or "").strip() or False,
                "homework": (homework or "").strip() or False,
                "teacher_notes": (teacher_notes or "").strip() or False,
                "mark_node_completed": bool(mark_node_completed),
            })
            return request.redirect("/teacher?msg=report_saved")
        except (UserError, AccessError, ValueError) as exc:
            return request.redirect(f"/teacher?err={quote(str(exc), safe='')}")

    @route("/teacher/report/edit", type="http", auth="user", methods=["POST"])
    def teacher_edit_report(self, report_id=None, rating=None, score=None, summary="", homework="", **kw):
        if not request.env.user.has_group("fayd_academy.group_teacher"):
            return request.redirect("/student")
        try:
            rep = request.env["fayd.session.report"].browse(int(report_id))
            vals = {
                "summary": (summary or "").strip() or rep.summary,
                "homework": (homework or "").strip() or False,
            }
            if rating in ("excellent", "very_good", "good", "needs_practice"):
                vals["rating"] = rating
            if score is not None and str(score).strip() != "":
                vals["score"] = int(score)
            rep.write(vals)
            return request.redirect("/teacher?msg=report_updated")
        except (UserError, AccessError, ValueError) as exc:
            return request.redirect(f"/teacher?err={quote(str(exc), safe='')}")

    @route("/teacher/progress/complete", type="http", auth="user", methods=["POST"])
    def teacher_complete_progress(self, progress_id=None, score=90, note="", student_id=None, **kw):
        if not request.env.user.has_group("fayd_academy.group_teacher"):
            return request.redirect("/student")
        try:
            prog = request.env["fayd.progress"].browse(int(progress_id))
            prog.action_complete_node(score=int(score or 90), note=(note or "").strip() or None)
            redir = f"/teacher?student_id={student_id}&msg=node_completed" if student_id else "/teacher?msg=node_completed"
            return request.redirect(redir)
        except (UserError, AccessError, ValueError) as exc:
            err_q = quote(str(exc), safe="")
            redir = f"/teacher?student_id={student_id}&err={err_q}" if student_id else f"/teacher?err={err_q}"
            return request.redirect(redir)
