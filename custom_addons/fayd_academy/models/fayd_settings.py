from odoo import api, fields, models


class FaydSettings(models.Model):
    _name = "fayd.settings"
    _description = "إعدادات أكاديمية فيض — Fayd Academy Settings"

    name = fields.Char(string="اسم الأكاديمية (عربي)", required=True, default="أكاديمية فيض")
    name_en = fields.Char(string="Academy Name (EN)", default="Fayd Academy")
    hero_title = fields.Char(string="عنوان البطل — الجزء الأول", default="نغرس الإيمان")
    hero_title_en = fields.Char(string="Hero Title Part 1 (EN)", default="Planting Faith,")
    hero_title_span = fields.Char(string="عنوان البطل — الجزء الذهبي", default="ونُنمّي المعرفة")
    hero_title_span_en = fields.Char(string="Hero Title Part 2 (EN)", default="Nurturing Knowledge")
    hero_lead = fields.Text(
        string="النص التعريفي (عربي)",
        default="حلقات فردية هادئة ومتخصصة للأطفال في القرآن الكريم واللغة العربية والعلوم الشرعية من بيتكم، مع خريطة تعلّم تفاعلية وتقرير موثّق لولي الأمر بعد كل حلقة.",
    )
    hero_lead_en = fields.Text(
        string="Hero Lead (EN)",
        default="Calm 1-on-1 online lessons for children in Quran memorization, Arabic foundation, and Islamic values—paired with an interactive learning map and verified reports after every session.",
    )
    cta_title = fields.Char(string="عنوان الحجز (عربي)", default="احجزوا حلقة تجريبية مجانية")
    cta_title_en = fields.Char(string="Booking Title (EN)", default="Book Your Free Trial Session")
    cta_text = fields.Text(
        string="وصف الحجز (عربي)",
        default="بالعلم نرتقي، وبالقرآن نحيا — سجّلوا بياناتكم وسنتواصل معكم مباشرة.",
    )
    cta_text_en = fields.Text(
        string="Booking Description (EN)",
        default="With knowledge we rise, and by the Quran we thrive — register your details and our coordinator will contact you directly.",
    )
    intro_video_url = fields.Char(
        string="رابط الفيديو التعريفي",
        default="https://www.khairukum.net/shared/media/khairukum-intro.mp4",
    )
    whatsapp = fields.Char(string="رقم واتساب (دولي بدون +)", default="201141010334")
    phone = fields.Char(string="رقم الهاتف", default="+201141010334")
    email = fields.Char(string="البريد الرسمي", default="info@fayd.academy")
    student_login_domain = fields.Char(string="نطاق دخول الطلاب", default="student.fayd.academy")
    report_edit_hours = fields.Integer(string="مهلة تعديل التقرير (بالساعات)", default=24)

    @api.model
    def get_singleton(self):
        rec = self.sudo().search([], limit=1)
        if not rec:
            rec = self.sudo().create({})
        return rec


class IrModuleModuleSafeApps(models.Model):
    _inherit = "ir.module.module"

    @api.model
    def _get_modules_from_apps(self, fields, module_type, module_name, domain=None, limit=None, offset=None):
        """Gracefully handle slow/unreachable apps.odoo.com so opening the Apps menu never throws RPC_ERROR."""
        try:
            return super()._get_modules_from_apps(fields, module_type, module_name, domain=domain, limit=limit, offset=offset)
        except Exception:
            return []

