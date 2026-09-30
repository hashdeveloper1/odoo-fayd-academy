from odoo import api, fields, models
from odoo.exceptions import UserError


class FaydBooking(models.Model):
    _name = "fayd.booking"
    _description = "طلب حجز تجريبي / تواصل — Booking Request"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc, id desc"

    name = fields.Char(string="رقم الطلب", readonly=True, copy=False, default="جديد")
    request_type = fields.Selection(
        [("trial_booking", "حجز حلقة تجريبية"), ("contact_inquiry", "استفسار عام")],
        string="نوع الطلب",
        default="trial_booking",
        required=True,
        tracking=True,
    )
    guardian_name = fields.Char(string="اسم ولي الأمر", required=True, tracking=True)
    phone = fields.Char(string="الهاتف / واتساب", required=True, tracking=True)
    email = fields.Char(string="البريد الإلكتروني")
    child_name = fields.Char(string="اسم الطفل")
    child_age = fields.Integer(string="عمر الطفل")
    track_id = fields.Many2one("fayd.track", string="المسار المطلوب", ondelete="set null")
    package_id = fields.Many2one("fayd.package", string="الباقة المفضلة", ondelete="set null")
    teacher_id = fields.Many2one("fayd.teacher", string="المعلم المفضل", ondelete="set null")
    preferred_days = fields.Char(string="الأيام والأوقات المفضلة")
    notes = fields.Text(string="ملاحظات / الرسالة")
    state = fields.Selection(
        [("new", "جديد"), ("contacted", "تم التواصل"), ("scheduled", "تم تحديد الموعد"), ("enrolled", "تم التسجيل"), ("closed", "مغلق")],
        string="الحالة",
        default="new",
        required=True,
        tracking=True,
    )
    student_id = fields.Many2one("fayd.student", string="الطالب المحوّل", readonly=True, ondelete="set null")

    @api.model_create_multi
    def create(self, vals_list):
        seq = self.env["ir.sequence"]
        for vals in vals_list:
            if not vals.get("name") or vals.get("name") == "جديد":
                vals["name"] = seq.next_by_code("fayd.booking") or "BK-NEW"
        return super().create(vals_list)

    def action_mark_contacted(self):
        self.write({"state": "contacted"})

    def action_mark_scheduled(self):
        self.write({"state": "scheduled"})

    def action_close(self):
        self.write({"state": "closed"})

    def action_convert_to_student(self):
        self.ensure_one()
        if self.student_id:
            return {
                "type": "ir.actions.act_window",
                "res_model": "fayd.student",
                "res_id": self.student_id.id,
                "views": [[False, "form"]],
            }
        Guardian = self.env["fayd.guardian"].sudo()
        guardian = False
        if self.email:
            guardian = Guardian.search([("email", "=", self.email)], limit=1)
        if not guardian and self.phone:
            guardian = Guardian.search([("phone", "=", self.phone)], limit=1)
        if not guardian:
            guardian = Guardian.create({
                "name": self.guardian_name,
                "phone": self.phone,
                "whatsapp": (self.phone or "").replace("+", "").replace(" ", ""),
                "email": self.email or False,
                "notes": f"تم الإنشاء من طلب الحجز {self.name}",
            })
        student = self.env["fayd.student"].sudo().create({
            "name": self.child_name or self.guardian_name,
            "age": self.child_age or 8,
            "guardian_id": guardian.id,
        })
        track = self.track_id or self.env["fayd.track"].sudo().search([("active", "=", True)], limit=1)
        Teacher = self.env["fayd.teacher"].sudo()
        teacher = self.teacher_id or (
            Teacher.search([("state", "=", "active"), ("track_ids", "in", [track.id])], order="sequence asc, id asc", limit=1)
            if track else False
        ) or Teacher.search([("state", "=", "active")], order="sequence asc, id asc", limit=1)
        if track and teacher:
            enr = self.env["fayd.enrollment"].sudo().create({
                "student_id": student.id,
                "track_id": track.id,
                "teacher_id": teacher.id,
                "package_id": self.package_id.id if self.package_id else False,
            })
            enr.action_activate()
        self.write({"state": "enrolled", "student_id": student.id})
        return {
            "type": "ir.actions.act_window",
            "name": "ملف الطالب الجديد",
            "res_model": "fayd.student",
            "res_id": student.id,
            "views": [[False, "form"]],
        }
