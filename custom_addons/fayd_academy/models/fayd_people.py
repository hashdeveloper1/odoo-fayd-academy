import secrets
import string

from odoo import api, fields, models
from odoo.exceptions import UserError


def _generate_student_code():
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    p1 = "".join(secrets.choice(alphabet) for _ in range(4))
    p2 = "".join(secrets.choice(alphabet) for _ in range(4))
    return f"FAYD-{p1}-{p2}"


class FaydGuardian(models.Model):
    _name = "fayd.guardian"
    _description = "ولي الأمر — Guardian"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name asc, id desc"

    name = fields.Char(string="اسم ولي الأمر", required=True, tracking=True)
    name_en = fields.Char(string="Guardian Name (EN)")
    phone = fields.Char(string="رقم الهاتف", required=True, tracking=True)
    whatsapp = fields.Char(string="واتساب")
    email = fields.Char(string="البريد الإلكتروني", tracking=True)
    user_id = fields.Many2one("res.users", string="حساب الدخول", ondelete="set null")
    temp_password = fields.Char(string="كلمة مرور مؤقتة", groups="fayd_academy.group_admin")
    student_ids = fields.One2many("fayd.student", "guardian_id", string="الأبناء")
    student_count = fields.Integer(string="عدد الأبناء", compute="_compute_student_count", store=True)
    notes = fields.Text(string="ملاحظات")
    active = fields.Boolean(default=True)

    @api.depends("student_ids")
    def _compute_student_count(self):
        for rec in self:
            rec.student_count = len(rec.student_ids)

    def action_enable_portal(self):
        portal_group = self.env.ref("base.group_portal")
        for rec in self:
            if not rec.email:
                raise UserError("يرجى إدخال البريد الإلكتروني لولي الأمر أولاً.")
            pw = rec.temp_password or f"Fayd!{secrets.token_hex(3)}"
            if rec.user_id:
                rec.user_id.sudo().write({"active": True, "password": pw, "name": rec.name})
            else:
                existing = self.env["res.users"].sudo().with_context(active_test=False).search(
                    [("login", "=", rec.email.strip().lower())], limit=1
                )
                if existing:
                    existing.write({"active": True, "password": pw, "name": rec.name})
                    rec.user_id = existing.id
                else:
                    user = self.env["res.users"].sudo().create({
                        "name": rec.name,
                        "login": rec.email.strip().lower(),
                        "password": pw,
                        "lang": "ar_001",
                        "group_ids": [(6, 0, [portal_group.id])],
                    })
                    rec.user_id = user.id
            rec.temp_password = pw


class FaydTeacher(models.Model):
    _name = "fayd.teacher"
    _description = "المعلم — Teacher"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "sequence asc, name asc"

    name = fields.Char(string="الاسم الداخلي", required=True, tracking=True)
    public_name = fields.Char(string="الاسم العام (عربي)")
    public_name_en = fields.Char(string="Public Name (EN)")
    email = fields.Char(string="البريد الإلكتروني", required=True, tracking=True)
    phone = fields.Char(string="رقم الهاتف")
    image_1920 = fields.Image(string="الصورة الشخصية", max_width=512, max_height=512)
    specialization = fields.Char(string="التخصص (عربي)")
    specialization_en = fields.Char(string="Specialization (EN)")
    public_experience = fields.Char(string="الخبرة والإجازة (عربي)")
    public_experience_en = fields.Char(string="Experience & Ijazah (EN)")
    public_bio = fields.Text(string="النبذة التعريفية (عربي)")
    public_bio_en = fields.Text(string="Public Bio (EN)")
    track_ids = fields.Many2many("fayd.track", string="المسارات المؤهل لها")
    user_id = fields.Many2one("res.users", string="حساب المعلم", ondelete="set null")
    temp_password = fields.Char(string="كلمة مرور مؤقتة", groups="fayd_academy.group_admin")
    state = fields.Selection(
        [("active", "نشط"), ("inactive", "موقوف")],
        string="الحالة",
        default="active",
        required=True,
        tracking=True,
    )
    publish_on_website = fields.Boolean(string="عرض على الموقع العام", default=True)
    sequence = fields.Integer(string="الترتيب", default=10)
    enrollment_ids = fields.One2many("fayd.enrollment", "teacher_id", string="الطلاب المسندون")
    session_ids = fields.One2many("fayd.session", "teacher_id", string="الحلقات")
    student_count = fields.Integer(string="عدد الطلاب", compute="_compute_counts")

    @api.depends("enrollment_ids.state")
    def _compute_counts(self):
        for rec in self:
            rec.student_count = len(rec.enrollment_ids.filtered(lambda e: e.state == "active"))

    def action_enable_portal(self):
        internal_group = self.env.ref("base.group_user")
        teacher_group = self.env.ref("fayd_academy.group_teacher")
        for rec in self:
            if not rec.email:
                raise UserError("يرجى إدخال البريد الإلكتروني للمعلم أولاً.")
            pw = rec.temp_password or f"Tch!{secrets.token_hex(3)}"
            login = rec.email.strip().lower()
            if rec.user_id:
                rec.user_id.sudo().write({
                    "active": True,
                    "password": pw,
                    "name": rec.public_name or rec.name,
                    "group_ids": [(6, 0, [internal_group.id, teacher_group.id])],
                })
            else:
                existing = self.env["res.users"].sudo().with_context(active_test=False).search([("login", "=", login)], limit=1)
                if existing:
                    existing.write({
                        "active": True,
                        "password": pw,
                        "name": rec.public_name or rec.name,
                        "group_ids": [(6, 0, [internal_group.id, teacher_group.id])],
                    })
                    rec.user_id = existing.id
                else:
                    user = self.env["res.users"].sudo().create({
                        "name": rec.public_name or rec.name,
                        "login": login,
                        "password": pw,
                        "lang": "ar_001",
                        "group_ids": [(6, 0, [internal_group.id, teacher_group.id])],
                    })
                    rec.user_id = user.id
            rec.temp_password = pw


class FaydStudent(models.Model):
    _name = "fayd.student"
    _description = "الطالب — Student"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"

    name = fields.Char(string="اسم الطالب", required=True, tracking=True)
    name_en = fields.Char(string="Student Name (EN)")
    student_code = fields.Char(string="رقم الطالب بالأكاديمية", copy=False, readonly=True, index=True)
    email = fields.Char(string="البريد الإلكتروني للطالب", index=True)
    age = fields.Integer(string="العمر")
    gender = fields.Selection([("male", "ذكر"), ("female", "أنثى")], string="الجنس", default="male")
    image_1920 = fields.Image(string="الصورة الرمزية", max_width=512, max_height=512)
    guardian_id = fields.Many2one("fayd.guardian", string="ولي الأمر", required=True, ondelete="restrict", tracking=True)
    user_id = fields.Many2one("res.users", string="حساب دخول الطالب", ondelete="set null")
    temp_passcode = fields.Char(string="رمز الدخول (Passcode)", default=lambda self: f"Fayd!{secrets.token_hex(2).upper()}")
    state = fields.Selection(
        [("active", "نشط"), ("paused", "موقوف مؤقتاً"), ("graduated", "متخرج")],
        string="الحالة",
        default="active",
        required=True,
        tracking=True,
    )
    enrollment_ids = fields.One2many("fayd.enrollment", "student_id", string="الاشتراكات والمسارات")
    progress_ids = fields.One2many("fayd.progress", "student_id", string="تقدّم المحطات")
    session_ids = fields.One2many("fayd.session", "student_id", string="الحلقات")
    report_ids = fields.One2many("fayd.session.report", "student_id", string="تقارير الحلقات")
    achievement_ids = fields.One2many("fayd.student.achievement", "student_id", string="الأوسمة والإنجازات")
    overall_progress = fields.Float(string="نسبة الإنجاز %", compute="_compute_overall_progress", store=True)
    completed_nodes_count = fields.Integer(string="المحطات المكتملة", compute="_compute_overall_progress", store=True)
    total_nodes_count = fields.Integer(string="إجمالي المحطات", compute="_compute_overall_progress", store=True)
    points_total = fields.Integer(string="إجمالي النقاط", compute="_compute_points_total", store=True)
    notes = fields.Text(string="ملاحظات تربوية")

    _code_unique = models.Constraint("UNIQUE(student_code)", "كود الطالب يجب أن يكون فريداً!")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("student_code"):
                code = _generate_student_code()
                while self.sudo().search_count([("student_code", "=", code)]):
                    code = _generate_student_code()
                vals["student_code"] = code
        return super().create(vals_list)

    @api.depends("progress_ids.state")
    def _compute_overall_progress(self):
        for rec in self:
            total = len(rec.progress_ids)
            done = len(rec.progress_ids.filtered(lambda p: p.state == "completed"))
            rec.total_nodes_count = total
            rec.completed_nodes_count = done
            rec.overall_progress = round((done / total) * 100.0, 1) if total else 0.0

    @api.depends("achievement_ids.points")
    def _compute_points_total(self):
        for rec in self:
            rec.points_total = sum(rec.achievement_ids.mapped("points"))

    def action_enable_portal(self):
        portal_group = self.env.ref("base.group_portal")
        settings = self.env["fayd.settings"].get_singleton()
        domain = (settings.student_login_domain or "student.fayd.academy").strip()
        for rec in self:
            if not rec.student_code:
                rec.student_code = _generate_student_code()
            login = (rec.email or "").strip().lower() or f"{rec.student_code.lower()}@{domain}"
            pw = rec.temp_passcode or f"Fayd!{secrets.token_hex(2).upper()}"
            if rec.user_id:
                rec.user_id.sudo().write({"active": True, "login": login, "password": pw, "name": rec.name})
            else:
                existing = self.env["res.users"].sudo().with_context(active_test=False).search([("login", "=", login)], limit=1)
                if existing:
                    existing.write({"active": True, "password": pw, "name": rec.name})
                    rec.user_id = existing.id
                else:
                    user = self.env["res.users"].sudo().create({
                        "name": rec.name,
                        "login": login,
                        "password": pw,
                        "lang": "ar_001",
                        "group_ids": [(6, 0, [portal_group.id])],
                    })
                    rec.user_id = user.id
            rec.temp_passcode = pw
