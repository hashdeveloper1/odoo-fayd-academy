from odoo import api, fields, models
from odoo.exceptions import UserError


class FaydProgress(models.Model):
    _name = "fayd.progress"
    _description = "تقدّم المحطة — Learning Progress"
    _order = "node_sequence asc, id asc"

    enrollment_id = fields.Many2one("fayd.enrollment", string="الاشتراك", required=True, ondelete="cascade")
    student_id = fields.Many2one("fayd.student", string="الطالب", required=True, ondelete="cascade")
    track_id = fields.Many2one("fayd.track", string="المسار", required=True, ondelete="cascade")
    node_id = fields.Many2one("fayd.node", string="المحطة", required=True, ondelete="cascade")
    unit_id = fields.Many2one(related="node_id.unit_id", string="الوحدة", store=True)
    node_sequence = fields.Integer(related="node_id.sequence", string="الترتيب", store=True)
    is_milestone = fields.Boolean(related="node_id.is_milestone", string="محطة مفصلية", store=True)
    state = fields.Selection(
        [("locked", "مغلق"), ("in_progress", "جاري التعلم"), ("completed", "مكتمل")],
        string="الحالة",
        default="locked",
        required=True,
    )
    score = fields.Integer(string="درجة الإتقان", default=0)
    completed_at = fields.Datetime(string="تاريخ الإتمام")
    teacher_note = fields.Text(string="ملاحظة المعلم")
    history_ids = fields.One2many("fayd.progress.history", "progress_id", string="السجل التاريخي")

    def action_complete_node(self, score=None, note=None):
        History = self.env["fayd.progress.history"].sudo()
        for rec in self:
            if rec.state == "completed":
                updates = {}
                if score is not None and score > (rec.score or 0):
                    updates["score"] = score
                if note:
                    updates["teacher_note"] = note
                if updates:
                    rec.write(updates)
                rec._unlock_next_nodes()
                continue
            if rec.state == "locked":
                # Check if prerequisites are actually completed
                prereq_ids = rec.node_id.prerequisite_ids.ids
                if prereq_ids:
                    done_prereqs = self.sudo().search_count([
                        ("enrollment_id", "=", rec.enrollment_id.id),
                        ("node_id", "in", prereq_ids),
                        ("state", "=", "completed"),
                    ])
                    if done_prereqs < len(prereq_ids):
                        raise UserError("يجب إتمام المحطة السابقة أولاً قبل فتح هذه المحطة.")
            final_score = score if score is not None else (rec.score or 90)
            if rec.node_id.completion_rule == "mastery_score" and final_score < rec.node_id.min_score:
                raise UserError(
                    f"هذه المحطة تتطلب درجة إتقان {rec.node_id.min_score} فأعلى للاجتياز (الدرجة الحالية: {final_score})."
                )
            old_state = rec.state
            rec.write({
                "state": "completed",
                "score": final_score,
                "completed_at": fields.Datetime.now(),
                "teacher_note": note or rec.teacher_note or "أحسنت! تم إتقان المحطة بنجاح.",
            })
            History.create({
                "progress_id": rec.id,
                "student_id": rec.student_id.id,
                "node_id": rec.node_id.id,
                "old_state": old_state,
                "new_state": "completed",
                "score": final_score,
                "changed_by": self.env.uid,
                "note": note or "إتمام المحطة",
            })
            rec._unlock_next_nodes()
            rec._grant_progress_awards()

    def _unlock_next_nodes(self):
        for rec in self:
            locked_sibs = self.sudo().search([
                ("enrollment_id", "=", rec.enrollment_id.id),
                ("state", "=", "locked"),
            ])
            done_node_ids = set(
                self.sudo().search([
                    ("enrollment_id", "=", rec.enrollment_id.id),
                    ("state", "=", "completed"),
                ]).mapped("node_id").ids
            )
            for cand in locked_sibs:
                prereqs = set(cand.node_id.prerequisite_ids.ids)
                if not prereqs or prereqs.issubset(done_node_ids):
                    cand.state = "in_progress"

    def _grant_progress_awards(self):
        Award = self.env["fayd.student.achievement"].sudo()
        Ach = self.env["fayd.achievement"].sudo()
        for rec in self:
            codes = ["FIRST_NODE"]
            if rec.node_id.is_milestone:
                codes.append("MILESTONE_STAR")
            if rec.score >= 95:
                codes.append("EXCELLENCE_95")
            for code in codes:
                ach = Ach.search([("code", "=", code)], limit=1)
                if ach and not Award.search_count([("student_id", "=", rec.student_id.id), ("achievement_id", "=", ach.id)]):
                    Award.create({
                        "student_id": rec.student_id.id,
                        "achievement_id": ach.id,
                        "notes": f"مكتسب بعد إتمام: {rec.node_id.name}",
                    })


class FaydProgressHistory(models.Model):
    _name = "fayd.progress.history"
    _description = "سجل تغييرات التقدّم — Progress History"
    _order = "create_date desc, id desc"

    progress_id = fields.Many2one("fayd.progress", string="التقدّم", required=True, ondelete="cascade")
    student_id = fields.Many2one("fayd.student", string="الطالب", required=True, ondelete="cascade")
    node_id = fields.Many2one("fayd.node", string="المحطة", required=True, ondelete="cascade")
    old_state = fields.Char(string="الحالة السابقة")
    new_state = fields.Char(string="الحالة الجديدة")
    score = fields.Integer(string="الدرجة")
    changed_by = fields.Many2one("res.users", string="بواسطة", default=lambda self: self.env.uid)
    note = fields.Text(string="ملاحظة")


class FaydAchievement(models.Model):
    _name = "fayd.achievement"
    _description = "وسام / إنجاز — Achievement"
    _order = "points desc, id asc"

    name = fields.Char(string="اسم الوسام (عربي)", required=True)
    name_en = fields.Char(string="Badge Name (EN)")
    code = fields.Char(string="الرمز", required=True)
    icon = fields.Char(string="الأيقونة", default="★")
    points = fields.Integer(string="النقاط", default=50)
    description = fields.Text(string="الوصف (عربي)")
    description_en = fields.Text(string="Description (EN)")
    active = fields.Boolean(default=True)


class FaydStudentAchievement(models.Model):
    _name = "fayd.student.achievement"
    _description = "إنجاز الطالب — Student Achievement"
    _order = "awarded_at desc, id desc"

    student_id = fields.Many2one("fayd.student", string="الطالب", required=True, ondelete="cascade")
    achievement_id = fields.Many2one("fayd.achievement", string="الوسام", required=True, ondelete="cascade")
    points = fields.Integer(related="achievement_id.points", string="النقاط", store=True)
    awarded_at = fields.Datetime(string="تاريخ المنح", default=fields.Datetime.now)
    notes = fields.Text(string="سبب المنح")
