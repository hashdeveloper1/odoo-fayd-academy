import textwrap

from odoo.http import Controller, request, route

from .main import _pick, build_base_context


def _build_unit_grouped_maps(progress_records, is_en):
    """Group learning nodes cleanly by Track -> Unit with spacious, zero-overflow winding SVG paths."""
    units_order = []
    units_map = {}

    for prog in progress_records:
        unit = prog.unit_id
        u_key = unit.id if unit else 0
        if u_key not in units_map:
            u_title = _pick(unit, "name", "name_en", is_en, "") if unit else ("General Path" if is_en else "المسار العام")
            lvl_title = _pick(unit.level_id, "name", "name_en", is_en, "") if (unit and unit.level_id) else ""
            trk_title = _pick(prog.track_id, "name", "name_en", is_en, "") if prog.track_id else ""
            entry = {
                "unit_id": u_key,
                "unit_title": u_title,
                "level_title": lvl_title,
                "track_title": trk_title,
                "items": [],
            }
            units_map[u_key] = entry
            units_order.append(entry)
        units_map[u_key]["items"].append(prog)

    # Spacious horizontal layout: viewBox 0 0 680 H — side-placed wide pill cards (NEVER cramped 3-line overflow!)
    xs = [340, 220, 340, 460]
    y_start = 60
    y_step = 112

    result = []
    for u_idx, u_data in enumerate(units_order, start=1):
        items = u_data["items"]
        done_cnt = sum(1 for p in items if p.state == "completed")
        total_cnt = len(items)
        pct = round((done_cnt / total_cnt) * 100) if total_cnt else 0

        nodes = []
        for idx, prog in enumerate(items):
            cx = xs[idx % len(xs)]
            cy = y_start + idx * y_step
            title = _pick(prog.node_id, "name", "name_en", is_en, "")
            desc = _pick(prog.node_id, "description", "description_en", is_en, "")
            lines = textwrap.wrap(title, width=28)[:2] or [title]
            # Place wide card cleanly to the right or left of node without clipping!
            if cx <= 340:
                card_x = cx + 44
                text_x = card_x + 120
            else:
                card_x = cx - 284
                text_x = card_x + 120

            nodes.append({
                "id": prog.id,
                "index_num": idx + 1,
                "cx": cx,
                "cy": cy,
                "card_x": card_x,
                "card_y": cy - 28,
                "text_x": text_x,
                "state": prog.state,
                "is_milestone": prog.is_milestone,
                "score": prog.score,
                "title": title,
                "lines": lines,
                "unit": u_data["unit_title"],
                "desc": desc,
                "note": prog.teacher_note or "",
                "rule_text": (
                    f"{prog.node_id.min_score}%+ Mastery Required" if is_en else f"يتطلب درجة إتقان {prog.node_id.min_score}% فأعلى"
                ) if prog.node_id.completion_rule == "mastery_score" else (
                    "Teacher Approval" if is_en else "اعتماد المعلم"
                ),
            })

        path_d = ""
        if len(nodes) > 1:
            parts = [f"M {nodes[0]['cx']} {nodes[0]['cy']}"]
            for i in range(1, len(nodes)):
                x0, y0 = nodes[i - 1]["cx"], nodes[i - 1]["cy"]
                x1, y1 = nodes[i]["cx"], nodes[i]["cy"]
                ym = (y0 + y1) // 2
                parts.append(f"C {x0} {ym}, {x1} {ym}, {x1} {y1}")
            path_d = " ".join(parts)

        svg_height = max(140, y_start + (len(nodes) - 1) * y_step + 68) if nodes else 120
        u_data.update({
            "unit_num": u_idx,
            "done_count": done_cnt,
            "total_count": total_cnt,
            "pct": pct,
            "nodes": nodes,
            "path_d": path_d,
            "svg_height": svg_height,
        })
        result.append(u_data)
    return result


class FaydStudentPortalController(Controller):

    @route("/student", type="http", auth="user", methods=["GET"])
    def student_portal(self, child=None, msg=None, **kw):
        user = request.env.user
        students = request.env["fayd.student"].search([], order="id asc")
        if not students and user.has_group("fayd_academy.group_teacher"):
            return request.redirect("/teacher")
        if not students and user.has_group("fayd_academy.group_admin"):
            return request.redirect("/odoo")

        ctx = build_base_context("student")
        is_en = ctx["is_en"]
        active_student = students[:1]
        if child and str(child).isdigit():
            cand = students.filtered(lambda s: s.id == int(child))
            if cand:
                active_student = cand[:1]

        guardian = request.env["fayd.guardian"].search([("user_id", "=", user.id)], limit=1)
        direct_student = request.env["fayd.student"].search([("user_id", "=", user.id)], limit=1)
        is_guardian = bool(guardian) and not bool(direct_student)
        tracks = request.env["fayd.track"].sudo().search([("active", "=", True)], order="sequence asc")

        enrollments = active_student.enrollment_ids if active_student else request.env["fayd.enrollment"]
        progress = active_student.progress_ids.sorted(
            key=lambda p: (p.track_id.id, p.unit_id.sequence if p.unit_id else 0, p.node_sequence, p.id)
        ) if active_student else request.env["fayd.progress"]
        sessions = active_student.session_ids.sorted(key=lambda s: s.scheduled_at or "", reverse=True) if active_student else request.env["fayd.session"]
        reports = active_student.report_ids.sorted(key=lambda r: r.submitted_at or "", reverse=True) if active_student else request.env["fayd.session.report"]
        awards = active_student.achievement_ids if active_student else request.env["fayd.student.achievement"]
        all_badges = request.env["fayd.achievement"].search([("active", "=", True)], order="points asc")
        earned_badge_ids = set(awards.mapped("achievement_id").ids)

        upcoming = sessions.filtered(lambda s: s.state == "scheduled").sorted(key=lambda s: s.scheduled_at or "")[:1]
        latest_report = reports[:1]
        current_node = progress.filtered(lambda p: p.state == "in_progress")[:1]
        unit_maps = _build_unit_grouped_maps(progress, is_en)

        # SVG circular progress ring dashoffset (circumference = 2 * pi * 42 = 263.9)
        pct_val = active_student.overall_progress if active_student else 0.0
        ring_offset = round(263.9 - (263.9 * min(100.0, max(0.0, pct_val)) / 100.0), 1)

        ctx.update({
            "students": students,
            "student": active_student,
            "is_guardian": is_guardian,
            "tracks": tracks,
            "enrollments": enrollments,
            "progress_list": progress,
            "sessions": sessions,
            "upcoming_session": upcoming,
            "reports": reports,
            "latest_report": latest_report,
            "current_node": current_node,
            "awards": awards,
            "all_badges": all_badges,
            "earned_badge_ids": earned_badge_ids,
            "unit_maps": unit_maps,
            "ring_offset": ring_offset,
            "flash_msg": msg or "",
            "pick": _pick,
        })
        return request.render("fayd_academy.student_portal_page", ctx)

    @route("/student/add-child", type="http", auth="user", methods=["POST"])
    def guardian_add_child(self, child_name="", child_age=8, gender="male", track_id=None, **kw):
        guardian = request.env["fayd.guardian"].search([("user_id", "=", request.env.uid)], limit=1)
        if not guardian or not (child_name or "").strip():
            return request.redirect("/student")
        stu = request.env["fayd.student"].sudo().create({
            "name": child_name.strip(),
            "age": int(child_age) if str(child_age).isdigit() else 8,
            "gender": "female" if gender == "female" else "male",
            "guardian_id": guardian.id,
        })
        if str(track_id or "").isdigit():
            tid = int(track_id)
            Teacher = request.env["fayd.teacher"].sudo()
            tch = Teacher.search([("state", "=", "active"), ("track_ids", "in", [tid])], order="sequence asc, id asc", limit=1) or Teacher.search([("state", "=", "active")], order="sequence asc, id asc", limit=1)
            if tch:
                enr = request.env["fayd.enrollment"].sudo().create({
                    "student_id": stu.id,
                    "track_id": tid,
                    "teacher_id": tch.id,
                })
                enr.action_activate()
        return request.redirect(f"/student?child={stu.id}&msg=child_added")

    @route("/student/certificate/<int:student_id>", type="http", auth="user", methods=["GET"])
    def student_certificate_pdf(self, student_id, **kw):
        student = request.env["fayd.student"].search([("id", "=", student_id)], limit=1)
        if not student:
            return request.redirect("/student")
        pdf_bytes, _ = request.env["ir.actions.report"].sudo()._render_qweb_pdf(
            "fayd_academy.action_report_student_certificate", [student.id]
        )
        return request.make_response(
            pdf_bytes,
            headers=[
                ("Content-Type", "application/pdf"),
                ("Content-Disposition", f'inline; filename="Fayd_Certificate_{student.student_code}.pdf"'),
            ],
        )
