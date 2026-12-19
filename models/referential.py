from odoo import api, fields, models
from odoo.exceptions import ValidationError


class AccreditationDocumentType(models.Model):
    _name = 'accreditation.document.type'
    _description = "Type de document d'accréditation"
    _order = 'name'

    name = fields.Char(string="Document", required=True)
    code = fields.Char(string="Code", required=True)
    requires_expiry = fields.Boolean(string="Date d'expiration requise")
    active = fields.Boolean(default=True)
    description = fields.Text(string="Description")

    _code_uniq = models.Constraint(
        'unique(code)',
        "Le code du type de document doit être unique.",
    )


class AccreditationCategory(models.Model):
    _name = 'accreditation.category'
    _description = "Catégorie d'accréditation"
    _order = 'code, name'

    name = fields.Char(string="Libellé", required=True)
    code = fields.Char(string="Code", required=True)
    description = fields.Text(string="Description")
    color = fields.Char(string="Couleur", default="#1F3864")
    requires_photo = fields.Boolean(string="Photo obligatoire", default=True)
    required_document_type_ids = fields.Many2many(
        'accreditation.document.type',
        'accreditation_category_document_type_rel',
        'category_id', 'document_type_id',
        string="Documents requis",
    )
    default_zone_ids = fields.Many2many(
        'accreditation.zone',
        'accreditation_category_zone_rel',
        'category_id', 'zone_id',
        string="Zones par défaut",
    )
    access_rule_ids = fields.One2many('accreditation.access.rule', 'category_id', string="Règles d'accès")
    active = fields.Boolean(default=True)

    _code_uniq = models.Constraint(
        'unique(code)',
        "Le code de la catégorie doit être unique.",
    )


class AccreditationAccessRule(models.Model):
    _name = 'accreditation.access.rule'
    _description = "Règle d'accès catégorie × zone"
    _order = 'category_id, zone_id, valid_from'

    name = fields.Char(string="Règle", compute='_compute_name', store=True)
    category_id = fields.Many2one('accreditation.category', string="Catégorie", required=True, ondelete='cascade')
    zone_id = fields.Many2one('accreditation.zone', string="Zone", required=True, ondelete='cascade')
    event_id = fields.Many2one(
        'accreditation.event', string="Événement",
        related='zone_id.event_id', store=True, readonly=True, index=True,
    )
    valid_from = fields.Date(string="Du")
    valid_to = fields.Date(string="Au")
    access_level = fields.Selection([
        ('full', 'Accès complet'),
        ('escort', 'Accompagné'),
        ('restricted', 'Restreint'),
    ], string="Niveau d'accès", default='full', required=True)
    active = fields.Boolean(default=True)

    @api.depends('category_id.name', 'zone_id.complete_name')
    def _compute_name(self):
        for rule in self:
            category = rule.category_id.name or "Catégorie"
            zone = rule.zone_id.complete_name or rule.zone_id.name or "Zone"
            rule.name = f"{category} → {zone}"

    @api.constrains('valid_from', 'valid_to')
    def _check_dates(self):
        for rule in self:
            if rule.valid_from and rule.valid_to and rule.valid_to < rule.valid_from:
                raise ValidationError("La date de fin de la règle doit être postérieure à sa date de début.")


class AccreditationBadgeTemplate(models.Model):
    _name = 'accreditation.badge.template'
    _description = "Modèle de badge"
    _order = 'event_id, category_id, name'

    name = fields.Char(string="Nom du modèle", required=True)
    event_id = fields.Many2one('accreditation.event', string="Événement", required=True, ondelete='cascade')
    category_id = fields.Many2one('accreditation.category', string="Catégorie")
    language = fields.Selection([
        ('fr', 'Français'),
        ('en', 'English'),
        ('ar', 'العربية'),
    ], string="Langue", default='fr', required=True)
    header_text = fields.Char(string="Texte d'en-tête")
    footer_text = fields.Char(string="Texte de pied")
    logo = fields.Binary(string="Logo", attachment=True)
    background_color = fields.Char(string="Couleur de fond", default="#1F3864")
    active = fields.Boolean(default=True)


class AccreditationQuota(models.Model):
    _name = 'accreditation.quota'
    _description = "Quota d'accréditation (mock Inscription Sportive)"
    _order = 'event_id, sport, discipline'

    name = fields.Char(string="Quota", compute='_compute_name', store=True)
    event_id = fields.Many2one('accreditation.event', string="Événement", required=True, ondelete='cascade')
    sport = fields.Char(string="Sport", required=True)
    discipline = fields.Char(string="Discipline")
    competition = fields.Char(string="Compétition")
    provisional_max = fields.Integer(string="Liste provisoire max", default=0)
    final_max = fields.Integer(string="Liste finale max", default=0)
    reserve_max = fields.Integer(string="Suppléants / réserves max", default=0)
    external_id = fields.Char(string="Référence externe")
    source = fields.Char(string="Source", default="Inscription Sportive (mock)")
    active = fields.Boolean(default=True)
    sport_context_ids = fields.One2many('accreditation.sport_context', 'quota_id', string="Contextes sportifs")

    _positive_quota = models.Constraint(
        'CHECK(provisional_max >= 0 AND final_max >= 0 AND reserve_max >= 0)',
        "Les quotas ne peuvent pas être négatifs.",
    )

    @api.depends('sport', 'discipline', 'competition', 'event_id.name')
    def _compute_name(self):
        for quota in self:
            parts = [quota.sport or "Sport"]
            if quota.discipline:
                parts.append(quota.discipline)
            if quota.competition:
                parts.append(quota.competition)
            quota.name = " — ".join(parts)


class AccreditationSportContext(models.Model):
    _name = 'accreditation.sport_context'
    _description = "Cadre sportif (mock Inscription Sportive)"
    _order = 'event_id, team_name'
    _rec_name = 'name'

    name = fields.Char(string="Contexte sportif", compute='_compute_name', store=True)
    event_id = fields.Many2one('accreditation.event', string="Événement", required=True, ondelete='cascade')
    external_id = fields.Char(string="Référence Inscription Sportive")
    team_name = fields.Char(string="Équipe / délégation", required=True)
    delegation_name = fields.Char(string="Délégation")
    competition_name = fields.Char(string="Compétition")
    sport = fields.Char(string="Sport")
    discipline = fields.Char(string="Discipline")
    quota_id = fields.Many2one('accreditation.quota', string="Quota", ondelete='restrict')
    engagement_state = fields.Selection([
        ('draft', 'À engager'),
        ('validated', 'Engagement validé'),
        ('suspended', 'Suspendu'),
        ('withdrawn', 'Retiré'),
    ], string="Statut d'engagement", default='validated', required=True)
    delegation_user_ids = fields.Many2many('res.users', string="Chefs de mission / utilisateurs délégation")
    active = fields.Boolean(default=True)
    notes = fields.Text(string="Notes")

    quota_provisional_max = fields.Integer(related='quota_id.provisional_max', string="Quota provisoire", readonly=True)
    quota_final_max = fields.Integer(related='quota_id.final_max', string="Quota final", readonly=True)
    quota_reserve_max = fields.Integer(related='quota_id.reserve_max', string="Quota réserves", readonly=True)
    roster_ids = fields.One2many('accreditation.roster', 'sport_context_id', string="Rosters")

    @api.depends('team_name', 'competition_name', 'event_id.name')
    def _compute_name(self):
        for ctx in self:
            team = ctx.team_name or "Équipe"
            comp = f" — {ctx.competition_name}" if ctx.competition_name else ""
            ctx.name = f"{team}{comp}"
