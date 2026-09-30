from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class FaydEnrollment(models.Model):
    _name = "fayd.enrollment"
    _description = "الاشتراك — Enrollment"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"

    name = fields.Char(string="رقم الاشتراك", readonly=True, copy=False, default="جديد")
    student_id = fields.Many2one("fayd.student", string="الطالب", required=True, ondelete="cascade", tracking=True)
    guardian_id = fields.Many2one(related="student_id.guardian_id", string="ولي الأمر", store=True)
    track_id = fields.Many2one("fayd.track", string="المسار", required=True, ondelete="restrict", tracking=True)
    teacher_id = fields.Many2one("fayd.teacher", string="المعلم", required=True, ondelete="restrict", tracking=True)
    package_id = fields.Many2one("fayd.package", string="الباقة", ondelete="set null", tracking=True)
    start_date = fields.Date(string="تاريخ البداية", default=fields.Date.context_today)
    state = fields.Selection(
        [("draft", "مسودة"), ("active", "نشط"), ("paused", "موقوف"), ("completed", "مكتمل")],
        string="الحالة",
        default="draft",
        required=True,
        tracking=True,
    )
    progress_ids = fields.One2many("fayd.progress", "enrollment_id", string="محطات التقدم")
    progress_pct = fields.Float(string="نسبة الإنجاز %", compute="_compute_progress_pct", store=True)
    notes = fields.Text(string="ملاحظات")

    @api.model_create_multi
    def create(self, vals_list):
        seq = self.env["ir.sequence"]
        for vals in vals_list:
            if not vals.get("name") or vals.get("name") == "جديد":
                vals["name"] = seq.next_by_code("fayd.enrollment") or "ENR-NEW"
        return super().create(vals_list)

    @api.depends("progress_ids.state")
    def _compute_progress_pct(self):
        for rec in self:
            total = len(rec.progress_ids)
            done = len(rec.progress_ids.filtered(lambda p: p.state == "completed"))
            rec.progress_pct = round((done / total) * 100.0, 1) if total else 0.0

    def write(self, vals):
        res = super().write(vals)
        if "teacher_id" in vals:
            Assign = self.env["fayd.teacher.assignment"].sudo()
            for rec in self:
                if rec.state == "active" and rec.teacher_id:
                    Assign.search([("enrollment_id", "=", rec.id), ("active", "=", True), ("teacher_id", "!=", rec.teacher_id.id)]).write({"active": False})
                    if not Assign.search_count([("enrollment_id", "=", rec.id), ("teacher_id", "=", rec.teacher_id.id), ("active", "=", True)]):
                        Assign.create({
                            "enrollment_id": rec.id,
                            "student_id": rec.student_id.id,
                            "teacher_id": rec.teacher_id.id,
                            "active": True,
                        })
        return res

    def action_activate(self):
        Progress = self.env["fayd.progress"].sudo()
        Assign = self.env["fayd.teacher.assignment"].sudo()
        for rec in self:
            rec.state = "active"
            if not Assign.search_count([("enrollment_id", "=", rec.id), ("teacher_id", "=", rec.teacher_id.id)]):
                Assign.create({
                    "enrollment_id": rec.id,
                    "student_id": rec.student_id.id,
                    "teacher_id": rec.teacher_id.id,
                    "active": True,
                })
            existing_nodes = set(Progress.search([("enrollment_id", "=", rec.id)]).mapped("node_id").ids)
            nodes = self.env["fayd.node"].sudo().search(
                [("track_id", "=", rec.track_id.id), ("active", "=", True)],
                order="level_id asc, unit_id asc, sequence asc, id asc",
            )
            for idx, node in enumerate(nodes):
                if node.id in existing_nodes:
                    continue
                is_unlocked = (not node.prerequisite_ids) or idx == 0
                Progress.create({
                    "enrollment_id": rec.id,
                    "student_id": rec.student_id.id,
                    "track_id": rec.track_id.id,
                    "node_id": node.id,
                    "state": "in_progress" if is_unlocked else "locked",
                })


class FaydTeacherAssignment(models.Model):
    _name = "fayd.teacher.assignment"
    _description = "إسناد معلم لطالب — Teacher Assignment"
    _order = "id desc"

    enrollment_id = fields.Many2one("fayd.enrollment", string="الاشتراك", required=True, ondelete="cascade")
    student_id = fields.Many2one("fayd.student", string="الطالب", required=True, ondelete="cascade")
    teacher_id = fields.Many2one("fayd.teacher", string="المعلم", required=True, ondelete="cascade")
    assigned_date = fields.Date(string="تاريخ الإسناد", default=fields.Date.context_today)
    active = fields.Boolean(default=True)


class FaydSession(models.Model):
    _name = "fayd.session"
    _description = "الحلقة التعليمية — Session"
    _inherit = ["mail.thread"]
    _order = "scheduled_at desc, id desc"

    name = fields.Char(string="رقم الحلقة", readonly=True, copy=False, default="جديد")
    enrollment_id = fields.Many2one("fayd.enrollment", string="الاشتراك", required=True, ondelete="cascade")
    student_id = fields.Many2one(related="enrollment_id.student_id", string="الطالب", store=True)
    teacher_id = fields.Many2one("fayd.teacher", string="المعلم", required=True, ondelete="restrict")
    track_id = fields.Many2one(related="enrollment_id.track_id", string="المسار", store=True)
    node_id = fields.Many2one("fayd.node", string="المحطة المستهدفة", ondelete="set null")
    scheduled_at = fields.Datetime(string="موعد الحلقة", required=True, default=fields.Datetime.now)
    duration_minutes = fields.Integer(string="المدة (دقيقة)", default=40)
    meeting_url = fields.Char(string="رابط الحلقة")
    state = fields.Selection(
        [("scheduled", "مجدولة"), ("completed", "مكتملة"), ("absent", "غائب"), ("cancelled", "ملغاة")],
        string="الحالة",
        default="scheduled",
        required=True,
        tracking=True,
    )
    report_ids = fields.One2many("fayd.session.report", "session_id", string="التقارير")
    has_report = fields.Boolean(string="تم كتابة التقرير", compute="_compute_has_report", store=True)

    @api.model_create_multi
    def create(self, vals_list):
        seq = self.env["ir.sequence"]
        for vals in vals_list:
            if not vals.get("name") or vals.get("name") == "جديد":
                vals["name"] = seq.next_by_code("fayd.session") or "SES-NEW"
            if vals.get("enrollment_id") and not vals.get("teacher_id"):
                enr = self.env["fayd.enrollment"].sudo().browse(vals["enrollment_id"])
                if enr.teacher_id:
                    vals["teacher_id"] = enr.teacher_id.id
        return super().create(vals_list)

    @api.depends("report_ids")
    def _compute_has_report(self):
        for rec in self:
            rec.has_report = bool(rec.report_ids)

    def action_complete(self):
        for rec in self:
            rec.state = "completed"


class FaydSessionReport(models.Model):
    _name = "fayd.session.report"
    _description = "تقرير الحلقة — Session Report"
    _inherit = ["mail.thread"]
    _order = "submitted_at desc, id desc"

    session_id = fields.Many2one("fayd.session", string="الحلقة", required=True, ondelete="cascade")
    enrollment_id = fields.Many2one(related="session_id.enrollment_id", string="الاشتراك", store=True)
    student_id = fields.Many2one(related="session_id.student_id", string="الطالب", store=True)
    teacher_id = fields.Many2one(related="session_id.teacher_id", string="المعلم", store=True)
    node_id = fields.Many2one("fayd.node", string="المحطة التي تمت دراستها")
    attendance = fields.Selection(
        [("present", "حاضر"), ("late", "متأخر"), ("absent", "غائب")],
        string="الحضور",
        default="present",
        required=True,
    )
    rating = fields.Selection(
        [("excellent", "ممتاز"), ("very_good", "جيد جداً"), ("good", "جيد"), ("needs_practice", "يحتاج مراجعة")],
        string="التقييم العام",
        default="excellent",
        required=True,
    )
    score = fields.Integer(string="الدرجة (من 100)", default=90)
    summary = fields.Text(string="ما تم إنجازه في الحلقة", required=True)
    strengths = fields.Text(string="نقاط التميز")
    homework = fields.Text(string="الواجب المطلوب للحلقة القادمة")
    teacher_notes = fields.Text(string="ملاحظات لولي الأمر")
    mark_node_completed = fields.Boolean(string="اعتماد إتمام المحطة", default=False)
    submitted_at = fields.Datetime(string="وقت التسليم", default=fields.Datetime.now, readonly=True)
    is_locked = fields.Boolean(string="مغلق (بعد 24 ساعة)", compute="_compute_is_locked")
    audit_ids = fields.One2many("fayd.report.audit", "report_id", string="سجل التعديلات")

    def _compute_is_locked(self):
        hours = self.env["fayd.settings"].get_singleton().report_edit_hours or 24
        now = fields.Datetime.now()
        for rec in self:
            if not rec.submitted_at:
                rec.is_locked = False
            else:
                rec.is_locked = now > (rec.submitted_at + timedelta(hours=hours))

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        Audit = self.env["fayd.report.audit"].sudo()
        for rec in records:
            if rec.session_id and rec.session_id.state == "scheduled":
                rec.session_id.sudo().state = "absent" if rec.attendance == "absent" else "completed"
            Audit.create({
                "report_id": rec.id,
                "user_id": self.env.uid,
                "action_type": "create",
                "details": f"تسليم تقرير جديد · التقييم: {rec.rating} · الدرجة: {rec.score}",
            })
            if rec.mark_node_completed and rec.node_id:
                rec.action_apply_progress()
            rec._check_first_session_award()
        return records

    def write(self, vals):
        is_admin = self.env.su or self.env.user.has_group("fayd_academy.group_admin")
        hours = self.env["fayd.settings"].get_singleton().report_edit_hours or 24
        now = fields.Datetime.now()
        for rec in self:
            if not is_admin and rec.submitted_at and now > (rec.submitted_at + timedelta(hours=hours)):
                raise AccessError("لا يمكن تعديل التقرير بعد مرور 24 ساعة من تسليمه — تواصل مع الإدارة.")
        res = super().write(vals)
        Audit = self.env["fayd.report.audit"].sudo()
        for rec in self:
            Audit.create({
                "report_id": rec.id,
                "user_id": self.env.uid,
                "action_type": "update",
                "details": f"تحديث التقرير · الحقول: {', '.join(sorted(vals.keys()))}",
            })
            if vals.get("mark_node_completed") and rec.node_id:
                rec.action_apply_progress()
        return res

    def action_apply_progress(self):
        Progress = self.env["fayd.progress"].sudo()
        for rec in self:
            if not rec.node_id or not rec.enrollment_id:
                continue
            prog = Progress.search(
                [("enrollment_id", "=", rec.enrollment_id.id), ("node_id", "=", rec.node_id.id)],
                limit=1,
            )
            if not prog:
                continue
            prog.action_complete_node(score=rec.score, note=rec.summary or "اعتماد عبر تقرير الحلقة")

    def _check_first_session_award(self):
        Award = self.env["fayd.student.achievement"].sudo()
        ach = self.env["fayd.achievement"].sudo().search([("code", "=", "FIRST_SESSION")], limit=1)
        if not ach:
            return
        for rec in self:
            if rec.attendance != "absent" and not Award.search_count(
                [("student_id", "=", rec.student_id.id), ("achievement_id", "=", ach.id)]
            ):
                Award.create({
                    "student_id": rec.student_id.id,
                    "achievement_id": ach.id,
                    "notes": "أول حلقة مكتملة بنجاح!",
                })


class FaydReportAudit(models.Model):
    _name = "fayd.report.audit"
    _description = "سجل تدقيق التقارير — Report Audit Log"
    _order = "create_date desc, id desc"

    report_id = fields.Many2one("fayd.session.report", string="التقرير", required=True, ondelete="cascade")
    user_id = fields.Many2one("res.users", string="المستخدم", required=True, default=lambda self: self.env.uid)
    action_type = fields.Selection([("create", "إنشاء"), ("update", "تعديل")], string="العملية", required=True)
    details = fields.Text(string="التفاصيل")
