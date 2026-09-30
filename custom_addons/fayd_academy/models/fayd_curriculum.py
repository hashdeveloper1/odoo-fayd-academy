from odoo import api, fields, models


class FaydTrack(models.Model):
    _name = "fayd.track"
    _description = "المسار الأكاديمي — Academic Track"
    _order = "sequence asc, id asc"

    name = fields.Char(string="اسم المسار (عربي)", required=True)
    name_en = fields.Char(string="Track Name (EN)")
    code = fields.Char(string="الرمز", required=True)
    description = fields.Text(string="الوصف (عربي)")
    description_en = fields.Text(string="Description (EN)")
    accent_color = fields.Char(string="لون مميز", default="#b68834")
    sequence = fields.Integer(string="الترتيب", default=10)
    publish_on_website = fields.Boolean(string="عرض على الموقع", default=True)
    active = fields.Boolean(string="نشط", default=True)
    level_ids = fields.One2many("fayd.level", "track_id", string="المستويات")
    total_nodes = fields.Integer(string="عدد المحطات", compute="_compute_total_nodes", store=True)

    @api.depends("level_ids.unit_ids.node_ids")
    def _compute_total_nodes(self):
        for rec in self:
            rec.total_nodes = sum(len(u.node_ids) for lvl in rec.level_ids for u in lvl.unit_ids)


class FaydLevel(models.Model):
    _name = "fayd.level"
    _description = "المستوى — Level"
    _order = "sequence asc, id asc"

    name = fields.Char(string="اسم المستوى (عربي)", required=True)
    name_en = fields.Char(string="Level Name (EN)")
    track_id = fields.Many2one("fayd.track", string="المسار", required=True, ondelete="cascade")
    sequence = fields.Integer(string="الترتيب", default=10)
    active = fields.Boolean(string="نشط", default=True)
    unit_ids = fields.One2many("fayd.unit", "level_id", string="الوحدات")


class FaydUnit(models.Model):
    _name = "fayd.unit"
    _description = "الوحدة — Unit"
    _order = "sequence asc, id asc"

    name = fields.Char(string="اسم الوحدة (عربي)", required=True)
    name_en = fields.Char(string="Unit Name (EN)")
    level_id = fields.Many2one("fayd.level", string="المستوى", required=True, ondelete="cascade")
    track_id = fields.Many2one(related="level_id.track_id", string="المسار", store=True)
    sequence = fields.Integer(string="الترتيب", default=10)
    active = fields.Boolean(string="نشط", default=True)
    node_ids = fields.One2many("fayd.node", "unit_id", string="المحطات التعليمية")


class FaydNode(models.Model):
    _name = "fayd.node"
    _description = "المحطة التعليمية — Learning Node"
    _order = "sequence asc, id asc"

    name = fields.Char(string="اسم المحطة (عربي)", required=True)
    name_en = fields.Char(string="Node Name (EN)")
    unit_id = fields.Many2one("fayd.unit", string="الوحدة", required=True, ondelete="cascade")
    level_id = fields.Many2one(related="unit_id.level_id", string="المستوى", store=True)
    track_id = fields.Many2one(related="unit_id.level_id.track_id", string="المسار", store=True)
    sequence = fields.Integer(string="الترتيب", default=10)
    description = fields.Text(string="الأهداف التعليمية (عربي)")
    description_en = fields.Text(string="Learning Goals (EN)")
    is_milestone = fields.Boolean(string="محطة مفصلية (تقييم شامل)", default=False)
    completion_rule = fields.Selection(
        [("teacher_approval", "اعتماد المعلم"), ("mastery_score", "درجة إتقان مطلوبة")],
        string="شرط الاجتياز",
        default="teacher_approval",
        required=True,
    )
    min_score = fields.Integer(string="الحد الأدنى للدرجة", default=80)
    prerequisite_ids = fields.Many2many(
        "fayd.node",
        "fayd_node_prereq_rel",
        "node_id",
        "prereq_id",
        string="المتطلبات السابقة",
    )
    active = fields.Boolean(string="نشط", default=True)


class FaydPackage(models.Model):
    _name = "fayd.package"
    _description = "الباقة — Package"
    _order = "sequence asc, price asc"

    name = fields.Char(string="اسم الباقة (عربي)", required=True)
    name_en = fields.Char(string="Package Name (EN)")
    tier = fields.Char(string="الفئة (عربي)", required=True)
    tier_en = fields.Char(string="Tier (EN)")
    weekly_sessions = fields.Integer(string="الحلقات أسبوعياً", default=2, required=True)
    session_duration = fields.Integer(string="مدة الحلقة (دقيقة)", default=40, required=True)
    price = fields.Float(string="السعر الشهري (ريال)", required=True)
    is_featured = fields.Boolean(string="الأكثر اختياراً", default=False)
    description = fields.Text(string="الوصف (عربي)")
    description_en = fields.Text(string="Description (EN)")
    sequence = fields.Integer(string="الترتيب", default=10)
    publish_on_website = fields.Boolean(string="عرض على الموقع", default=True)
    active = fields.Boolean(string="نشط", default=True)
