"""Jeu de démonstration complet pour le module Système d'Accréditation.

Ce module n'est appelé que par le post_init_hook lorsque les données de
démonstration sont activées. Il exécute le flux métier réel (rosters, dossiers,
badges, contrôles d'accès, remplacement, prestataires) afin de disposer d'une
base de démonstration cohérente et testable.
"""

import base64
import io
from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError


DEMO_PASSWORD = "Accreditation2026!"


def _avatar(name, color):
    """Génère une photo/avatar de démonstration aux couleurs de la catégorie."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:  # pragma: no cover - Pillow est une dépendance d'Odoo
        return "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Wl2nC8AAAAASUVORK5CYII="

    color = (color or "#1F3864").lstrip("#")
    if len(color) != 6:
        color = "1F3864"
    rgb = tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))
    light = tuple(min(255, c + 42) for c in rgb)
    dark = tuple(max(0, c - 35) for c in rgb)

    img = Image.new("RGB", (256, 256), rgb)
    draw = ImageDraw.Draw(img)
    draw.polygon([(0, 168), (256, 214), (256, 256), (0, 256)], fill=dark)
    draw.polygon([(184, 0), (256, 0), (256, 256), (110, 256)], fill=light)
    draw.polygon([(0, 0), (256, 0), (256, 62), (0, 26)], fill=dark)

    initials = "".join(part[0] for part in (name or "?").split()[:2]).upper() or "?"
    font = None
    for font_name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(font_name, 96)
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), initials, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (256 - tw) / 2 - bbox[0]
    ty = (256 - th) / 2 - bbox[1] - 6
    draw.text((tx + 3, ty + 4), initials, font=font, fill=(8, 18, 45))
    draw.text((tx, ty), initials, font=font, fill=(255, 255, 255))

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


def _make_partner(env, name, color, email=None):
    vals = {
        "name": name,
        "is_company": False,
        "image_1920": _avatar(name, color),
    }
    if email:
        vals["email"] = email
    return env["res.partner"].create(vals)


def _create_user(env, login, name, group_xmlid):
    user = env["res.users"].search([("login", "=", login)], limit=1)
    if user:
        return user
    group = env.ref(group_xmlid)
    base_user = env.ref("base.group_user")
    return env["res.users"].with_context(no_reset_password=True).create({
        "name": name,
        "login": login,
        "password": DEMO_PASSWORD,
        "group_ids": [(6, 0, [base_user.id, group.id])],
    })


def _create_roster(env, event, context, list_type, note, lines, version=1):
    roster = env["accreditation.roster"].create({
        "event_id": event.id,
        "sport_context_id": context.id,
        "list_type": list_type,
        "version": version,
        "note": note,
    })
    for partner, category, role, state in lines:
        env["accreditation.roster.line"].create({
            "roster_id": roster.id,
            "partner_id": partner.id,
            "category_id": category.id,
            "role": role,
            "state": state,
            "notes": "Donnée de démonstration",
        })
    return roster


def _validate_required_documents(env, dossier, today):
    for doc_type in dossier.category_id.required_document_type_ids:
        doc = env["accreditation.document"].create({
            "dossier_id": dossier.id,
            "document_type_id": doc_type.id,
            "name": doc_type.name,
            "expiry_date": today + timedelta(days=365) if doc_type.requires_expiry else False,
            "notes": "Document de démonstration — validé automatiquement",
        })
        doc.action_validate()


def _prepare_dossier(env, dossier, today, approve=False):
    if dossier.state in ("cancelled", "refused"):
        return dossier
    _validate_required_documents(env, dossier, today)
    vals = {
        "photo_verified": True,
        "identity_verified": True,
        "eligibility_ok": True,
    }
    if not dossier.photo:
        vals["photo"] = dossier.partner_id.image_1920
    dossier.write(vals)
    if dossier.state in ("draft", "pre_registered"):
        dossier.action_mark_ready()
    if approve and dossier.state != "approved":
        dossier.action_approve()
    return dossier


def _assert(condition, message):
    if not condition:
        raise UserError("Démo Accréditation : " + message)


def seed_demo_data(env):
    """Crée un événement complet avec équipes, dossiers, badges et scans."""
    if env["accreditation.event"].search_count([("code", "like", "DEMO-CNS%")]):
        return

    today = fields.Date.today()
    year = today.year

    # ------------------------------------------------------------------
    # Utilisateurs de démonstration (un par rôle métier)
    # ------------------------------------------------------------------
    user_manager = _create_user(env, "acc.demo.manager", "Camille Responsable (démo)", "sport_accreditation.group_accreditation_manager")
    user_agent = _create_user(env, "acc.demo.agent", "Alex Agent d'accréditation (démo)", "sport_accreditation.group_accreditation_agent")
    user_controller = _create_user(env, "acc.demo.controle", "Sacha Contrôleur d'accès (démo)", "sport_accreditation.group_accreditation_controller")
    user_delegation = _create_user(env, "acc.demo.delegation", "Dounia Chef de mission (démo)", "sport_accreditation.group_accreditation_delegation")
    user_provider = _create_user(env, "acc.demo.prestataire", "Pierre Prestataire (démo)", "sport_accreditation.group_accreditation_provider")
    user_auditor = _create_user(env, "acc.demo.auditeur", "Anne Auditrice (démo)", "sport_accreditation.group_accreditation_auditor")

    # ------------------------------------------------------------------
    # Événement, site, zones
    # ------------------------------------------------------------------
    event = env["accreditation.event"].create({
        "name": f"Championnats Nationaux d'Été {year}",
        "code": f"DEMO-CNS{year}",
        "date_start": today - timedelta(days=2),
        "date_end": today + timedelta(days=7),
        "badge_valid_from": today - timedelta(days=1),
        "badge_valid_to": today + timedelta(days=7),
        "location": "Complexe Sportif National — Ville Démo",
        "default_language": "fr",
        "notes": "Événement de démonstration du système d'accréditation (données mock autonomes).",
    })
    site = env["accreditation.site"].create({
        "name": "Complexe Sportif National",
        "code": "SITE-CSN",
        "event_id": event.id,
        "address": "Avenue des Sports, Ville Démo",
    })
    Zone = env["accreditation.zone"]
    zone_site = Zone.create({
        "name": "Site principal", "code": "ZONE-SITE", "site_id": site.id,
        "level": "site", "notes": "Ensemble du site de l'événement.",
    })
    zone_field = Zone.create({
        "name": "Terrain principal", "code": "ZONE-FIELD", "site_id": site.id,
        "parent_id": zone_site.id, "level": "field",
    })
    zone_warm = Zone.create({
        "name": "Zone d'échauffement", "code": "ZONE-WARM", "site_id": site.id,
        "parent_id": zone_site.id, "level": "area",
    })
    zone_vip = Zone.create({
        "name": "Espace VIP / protocole", "code": "ZONE-VIP", "site_id": site.id,
        "parent_id": zone_site.id, "level": "vip",
    })
    zone_back = Zone.create({
        "name": "Zone backstage / technique", "code": "ZONE-BACK", "site_id": site.id,
        "parent_id": zone_site.id, "level": "backstage",
    })
    zone_press = Zone.create({
        "name": "Salle de presse", "code": "ZONE-PRESS", "site_id": site.id,
        "parent_id": zone_site.id, "level": "area",
    })

    env["accreditation.terminal"].create([
        {"name": "Portique Terrain principal", "code": "TERM-FIELD", "site_id": site.id, "default_zone_id": zone_field.id},
        {"name": "Portique Espace VIP", "code": "TERM-VIP", "site_id": site.id, "default_zone_id": zone_vip.id},
        {"name": "Portique Backstage", "code": "TERM-BACK", "site_id": site.id, "default_zone_id": zone_back.id},
        {"name": "Accueil Salle de presse", "code": "TERM-PRESS", "site_id": site.id, "default_zone_id": zone_press.id},
    ])
    term_field = env["accreditation.terminal"].search([("code", "=", "TERM-FIELD")], limit=1)
    term_vip = env["accreditation.terminal"].search([("code", "=", "TERM-VIP")], limit=1)
    term_back = env["accreditation.terminal"].search([("code", "=", "TERM-BACK")], limit=1)
    term_press = env["accreditation.terminal"].search([("code", "=", "TERM-PRESS")], limit=1)

    # ------------------------------------------------------------------
    # Référentiels : types de documents, catégories, règles, modèles, quotas
    # ------------------------------------------------------------------
    DocType = env["accreditation.document.type"]
    doc_id = DocType.create({"name": "Pièce d'identité", "code": "ID", "requires_expiry": True, "description": "Passeport, carte d'identité ou titre de séjour."})
    doc_med = DocType.create({"name": "Certificat médical", "code": "MED", "requires_expiry": True, "description": "Certificat d'aptitude sportive."})
    doc_press = DocType.create({"name": "Carte de presse", "code": "PRESS", "requires_expiry": True, "description": "Carte professionnelle de presse."})
    doc_ins = DocType.create({"name": "Attestation d'assurance", "code": "ASSUR", "requires_expiry": True, "description": "Attestation de responsabilité civile."})

    Category = env["accreditation.category"]
    cat_ath = Category.create({
        "name": "Athlète", "code": "ATH", "color": "#2563EB",
        "description": "Sportifs engagés dans une compétition.",
        "requires_photo": True,
        "required_document_type_ids": [(6, 0, [doc_id.id, doc_med.id])],
        "default_zone_ids": [(6, 0, [zone_field.id, zone_warm.id])],
    })
    cat_staff = Category.create({
        "name": "Encadrant / staff", "code": "STAFF", "color": "#1F3864",
        "description": "Entraîneurs, dirigeants et personnel d'équipe.",
        "requires_photo": True,
        "required_document_type_ids": [(6, 0, [doc_id.id, doc_ins.id])],
        "default_zone_ids": [(6, 0, [zone_field.id, zone_warm.id, zone_back.id])],
    })
    cat_vip = Category.create({
        "name": "VIP / protocole", "code": "VIP", "color": "#7C3AED",
        "description": "Invités officiels et protocole.",
        "requires_photo": True,
        "required_document_type_ids": [(6, 0, [doc_id.id])],
        "default_zone_ids": [(6, 0, [zone_field.id, zone_vip.id, zone_press.id])],
    })
    cat_press = Category.create({
        "name": "Presse / média", "code": "PRESS", "color": "#E63946",
        "description": "Journalistes et équipes médias accréditées.",
        "requires_photo": True,
        "required_document_type_ids": [(6, 0, [doc_id.id, doc_press.id])],
        "default_zone_ids": [(6, 0, [zone_field.id, zone_press.id, zone_warm.id])],
    })
    cat_provider = Category.create({
        "name": "Prestataire", "code": "PROV", "color": "#64748B",
        "description": "Personnel des sociétés prestataires.",
        "requires_photo": True,
        "required_document_type_ids": [(6, 0, [doc_id.id])],
        "default_zone_ids": [(6, 0, [zone_back.id, zone_field.id])],
    })

    AccessRule = env["accreditation.access.rule"]
    for category, zones in [
        (cat_ath, [(zone_field, "full"), (zone_warm, "full")]),
        (cat_staff, [(zone_field, "full"), (zone_warm, "full"), (zone_back, "escort")]),
        (cat_vip, [(zone_field, "full"), (zone_vip, "full"), (zone_press, "full")]),
        (cat_press, [(zone_field, "restricted"), (zone_press, "full"), (zone_warm, "restricted")]),
        (cat_provider, [(zone_back, "full"), (zone_field, "escort")]),
    ]:
        for zone, level in zones:
            AccessRule.create({
                "category_id": category.id,
                "zone_id": zone.id,
                "access_level": level,
                "active": True,
            })

    BadgeTemplate = env["accreditation.badge.template"]
    BadgeTemplate.create({
        "name": "Modèle standard — Accréditation",
        "event_id": event.id,
        "language": "fr",
        "header_text": "ACCÈS ÉVÉNEMENT",
        "footer_text": "Système d'Accréditation — Badge nominatif",
        "background_color": "#1F3864",
    })
    for category, header, footer, color in [
        (cat_ath, "ACCÈS SPORTIF", "Système d'Accréditation — Contrôle par QR", "#2563EB"),
        (cat_staff, "ACCÈS ENCADRANT", "Accompagnement des délégations", "#1F3864"),
        (cat_vip, "ACCÈS VIP & PROTOCOLE", "Espace VIP — badge nominatif", "#7C3AED"),
        (cat_press, "ACCÈS PRESSE", "Salle de presse & zones médias", "#E63946"),
        (cat_provider, "ACCÈS PRESTATAIRE", "Zone technique — badge nominatif", "#64748B"),
    ]:
        BadgeTemplate.create({
            "name": f"Modèle {category.name}",
            "event_id": event.id,
            "category_id": category.id,
            "language": "fr",
            "header_text": header,
            "footer_text": footer,
            "background_color": color,
        })

    Quota = env["accreditation.quota"]
    quota_foot = Quota.create({
        "event_id": event.id, "sport": "Football", "discipline": "Masculin",
        "competition": "Tournoi national", "provisional_max": 6, "final_max": 4,
        "reserve_max": 1, "external_id": "INS-DEMO-FOOT-M",
        "source": "Inscription Sportive (mock)",
    })
    quota_staff = Quota.create({
        "event_id": event.id, "sport": "Délégation officielle", "discipline": "Mixte",
        "competition": "Protocole & organisation", "provisional_max": 5, "final_max": 3,
        "reserve_max": 1, "external_id": "INS-DEMO-STAFF",
        "source": "Inscription Sportive (mock)",
    })
    quota_hand = Quota.create({
        "event_id": event.id, "sport": "Handball", "discipline": "Féminin",
        "competition": "Tournoi national", "provisional_max": 5, "final_max": 4,
        "reserve_max": 1, "external_id": "INS-DEMO-HAND-F",
        "source": "Inscription Sportive (mock)",
    })

    Context = env["accreditation.sport_context"]
    ctx_foot = Context.create({
        "event_id": event.id, "external_id": "INS-DEMO-CTX-FOOT-A",
        "team_name": "Équipe Nationale A — Football", "delegation_name": "Délégation Football",
        "competition_name": "Tournoi national de football masculin",
        "sport": "Football", "discipline": "Masculin", "quota_id": quota_foot.id,
        "delegation_user_ids": [(6, 0, [user_delegation.id])],
        "notes": "Cadre sportif simulé — Inscription Sportive (mock).",
    })
    ctx_staff = Context.create({
        "event_id": event.id, "external_id": "INS-DEMO-CTX-STAFF",
        "team_name": "Délégation officielle", "delegation_name": "Direction de l'événement",
        "competition_name": "Protocole & organisation",
        "sport": "Délégation officielle", "discipline": "Mixte", "quota_id": quota_staff.id,
        "delegation_user_ids": [(6, 0, [user_delegation.id])],
        "notes": "Encadrants, VIP et presse — cadre simulé.",
    })
    ctx_hand = Context.create({
        "event_id": event.id, "external_id": "INS-DEMO-CTX-HAND-F",
        "team_name": "Équipe Nationale — Handball Féminin", "delegation_name": "Délégation Handball",
        "competition_name": "Tournoi national de handball féminin",
        "sport": "Handball", "discipline": "Féminin", "quota_id": quota_hand.id,
        "delegation_user_ids": [(6, 0, [user_delegation.id])],
        "notes": "Cadre sportif simulé — Inscription Sportive (mock).",
    })

    # ------------------------------------------------------------------
    # Personnes et listes
    # ------------------------------------------------------------------
    athletes = [
        _make_partner(env, "Youssef Benali", "#2563EB", "youssef.benali@demo.local"),
        _make_partner(env, "Amine Cherif", "#1D4ED8", "amine.cherif@demo.local"),
        _make_partner(env, "Karim Haddad", "#3B82F6", "karim.haddad@demo.local"),
        _make_partner(env, "Lucas Martin", "#2563EB", "lucas.martin@demo.local"),
        _make_partner(env, "Mehdi Lahlou", "#60A5FA", "mehdi.lahlou@demo.local"),
        _make_partner(env, "Omar Tahiri", "#1E40AF", "omar.tahiri@demo.local"),
    ]
    youssef, amine, karim, lucas, mehdi, omar = athletes
    nadia = _make_partner(env, "Nadia El Amrani", "#1F3864", "nadia.elamrani@demo.local")
    sophie = _make_partner(env, "Sophie Laurent", "#7C3AED", "sophie.laurent@demo.local")
    camille = _make_partner(env, "Camille Dubois", "#E63946", "camille.dubois@demo.local")
    handball_players = [
        _make_partner(env, "Inès Bensalem", "#0EA5E9", "ines.bensalem@demo.local"),
        _make_partner(env, "Sarah Moreau", "#0284C7", "sarah.moreau@demo.local"),
        _make_partner(env, "Lina Haddad", "#0369A1", "lina.haddad@demo.local"),
        _make_partner(env, "Emma Rousseau", "#38BDF8", "emma.rousseau@demo.local"),
    ]
    ilias = _make_partner(env, "Ilias Bensaïd", "#2563EB", "ilias.bensaid@demo.local")

    # 1) Football : liste provisoire -> pré-dossiers, aucun badge
    prov_foot = _create_roster(env, event, ctx_foot, "provisional", "Liste provisoire transmise par la délégation (démonstration).", [
        (youssef, cat_ath, "Gardien", "pre_registered"),
        (amine, cat_ath, "Défenseur", "pre_registered"),
        (karim, cat_ath, "Milieu", "pre_registered"),
        (lucas, cat_ath, "Attaquant", "pre_registered"),
        (mehdi, cat_ath, "Suppléant — défenseur", "pre_registered"),
        (omar, cat_ath, "Non retenu", "pre_registered"),
    ])
    prov_foot.action_confirm_provisional()
    _assert(prov_foot.line_ids.mapped("dossier_id") and not prov_foot.line_ids.mapped("dossier_id.active_badge_id"),
            "une liste provisoire ne doit produire aucun badge.")

    # 2) Délégation officielle : liste provisoire -> pré-dossiers
    prov_staff = _create_roster(env, event, ctx_staff, "provisional", "Encadrants, protocole et presse (démonstration).", [
        (nadia, cat_staff, "Sélectionneur / chef de délégation", "pre_registered"),
        (sophie, cat_vip, "Protocole — accueil VIP", "pre_registered"),
        (camille, cat_press, "Attachée de presse", "pre_registered"),
    ])
    prov_staff.action_confirm_provisional()

    # 3) Handball féminin : reste à l'état provisoire (pré-dossiers uniquement)
    prov_hand = _create_roster(env, event, ctx_hand, "provisional", "Liste provisoire en attente de validation sportive.", [
        (handball_players[0], cat_ath, "Gardienne", "pre_registered"),
        (handball_players[1], cat_ath, "Ailière", "pre_registered"),
        (handball_players[2], cat_ath, "Arrière", "pre_registered"),
        (handball_players[3], cat_ath, "Pivot", "pre_registered"),
    ])
    prov_hand.action_confirm_provisional()

    # ------------------------------------------------------------------
    # Dossiers : complétude, décision, liste finale, badges
    # ------------------------------------------------------------------
    foot_line_by_partner = {line.partner_id.id: line for line in prov_foot.line_ids}
    for person in (youssef, amine, karim, lucas):
        _prepare_dossier(env, foot_line_by_partner[person.id].dossier_id, today, approve=True)
    # Le suppléant a un dossier prêt à décider, sans badge.
    _prepare_dossier(env, foot_line_by_partner[mehdi.id].dossier_id, today, approve=False)

    staff_line_by_partner = {line.partner_id.id: line for line in prov_staff.line_ids}
    for person in (nadia, sophie, camille):
        _prepare_dossier(env, staff_line_by_partner[person.id].dossier_id, today, approve=True)

    final_foot = _create_roster(env, event, ctx_foot, "final", "Liste finale confirmée — 4 sélectionnés, 1 suppléant, 1 non retenu.", [
        (youssef, cat_ath, "Gardien", "selected"),
        (amine, cat_ath, "Défenseur", "selected"),
        (karim, cat_ath, "Milieu", "selected"),
        (lucas, cat_ath, "Attaquant", "selected"),
        (mehdi, cat_ath, "Suppléant — défenseur", "reserve"),
        (omar, cat_ath, "Non retenu", "withdrawn"),
    ])
    final_foot.action_confirm_final()
    foot_final_lines = {line.partner_id.id: line for line in final_foot.line_ids}
    _assert(final_foot.state == "confirmed", "la liste finale doit être confirmée.")
    _assert(len([l for l in final_foot.line_ids if l.state == "selected" and l.dossier_id.active_badge_id]) == 4,
            "la confirmation finale doit générer un badge pour chaque sélectionné approuvé.")
    _assert(not foot_final_lines[mehdi.id].dossier_id.active_badge_id,
            "un suppléant ne doit pas recevoir de badge avant promotion.")
    _assert(foot_final_lines[omar.id].dossier_id.state == "cancelled",
            "un non retenu doit voir son dossier annulé.")

    final_staff = _create_roster(env, event, ctx_staff, "final", "Liste finale de la délégation officielle.", [
        (nadia, cat_staff, "Sélectionneur / chef de délégation", "selected"),
        (sophie, cat_vip, "Protocole — accueil VIP", "selected"),
        (camille, cat_press, "Attachée de presse", "selected"),
    ])
    final_staff.action_confirm_final()
    staff_final_lines = {line.partner_id.id: line for line in final_staff.line_ids}
    _assert(final_staff.state == "confirmed", "la liste finale délégation doit être confirmée.")
    _assert(len([l for l in final_staff.line_ids if l.dossier_id.active_badge_id]) == 3,
            "la liste finale délégation doit générer 3 badges.")

    # ------------------------------------------------------------------
    # Cycle de vie des badges : impression, remise, révocation, remplacement
    # ------------------------------------------------------------------
    badge_youssef = foot_final_lines[youssef.id].dossier_id.active_badge_id
    badge_amine = foot_final_lines[amine.id].dossier_id.active_badge_id
    badge_karim = foot_final_lines[karim.id].dossier_id.active_badge_id
    badge_lucas = foot_final_lines[lucas.id].dossier_id.active_badge_id
    badge_nadia = staff_final_lines[nadia.id].dossier_id.active_badge_id
    badge_sophie = staff_final_lines[sophie.id].dossier_id.active_badge_id
    badge_camille = staff_final_lines[camille.id].dossier_id.active_badge_id

    badge_youssef.write({"handover_location": "Village des athlètes — guichet A"})
    badge_youssef.action_mark_printed()
    badge_youssef.action_hand_over()
    _assert(badge_youssef.state == "active", "le badge de Youssef doit être actif après remise.")

    # Amine est actif puis remplacé sur la liste finale.
    badge_amine.write({"handover_location": "Village des athlètes — guichet A"})
    badge_amine.action_mark_printed()
    badge_amine.action_hand_over()
    replace_wizard = env["accreditation.replace.wizard"].create({
        "old_line_id": foot_final_lines[amine.id].id,
        "new_partner_id": ilias.id,
        "new_category_id": cat_ath.id,
        "reason": "Blessure — remplacement sur la liste finale",
    })
    replace_wizard.action_replace()
    old_amine_badge = badge_amine
    _assert(old_amine_badge.state == "revoked", "le badge de la personne remplacée doit être révoqué.")
    _assert(final_foot.version == 2, "le remplacement doit incrémenter la version du roster.")
    new_ilias_line = replace_wizard.new_line_id
    new_ilias_dossier = new_ilias_line.dossier_id
    _assert(new_ilias_dossier.state == "ready", "le dossier de remplacement incomplet doit rester prêt à décider.")
    _assert(not new_ilias_dossier.active_badge_id, "aucun badge ne doit être généré tant que le dossier incomplet n'est pas approuvé.")
    _prepare_dossier(env, new_ilias_dossier, today, approve=True)
    badge_ilias = new_ilias_dossier.active_badge_id
    _assert(badge_ilias and badge_ilias.state == "draft", "le dossier approuvé après remplacement doit générer un badge.")
    badge_ilias.write({"handover_location": "Guichet B — remplacement"})

    # Karim : imprimé, en attente de remise. Lucas : généré (brouillon).
    badge_karim.action_mark_printed()
    badge_lucas.write({"handover_location": "Guichet B"})

    # Délégation officielle : Nadia active, Sophie active, Camille imprimée non remise.
    badge_nadia.write({"handover_location": "Accueil délégations"})
    badge_nadia.action_mark_printed()
    badge_nadia.action_hand_over()
    badge_sophie.write({"handover_location": "Salon VIP"})
    badge_sophie.action_mark_printed()
    badge_sophie.action_hand_over()
    badge_camille.write({"handover_location": "Accueil presse"})
    badge_camille.action_mark_printed()

    # ------------------------------------------------------------------
    # Prestataires et personnel prestataire
    # ------------------------------------------------------------------
    Provider = env["accreditation.provider"]
    provider_sec = Provider.create({
        "name": "Sécurité Pro Événement", "code": "DEMO-PROV-SEC",
        "contact_name": "Paul Moreau", "email": "contact@securite-pro.demo",
        "phone": "+33 1 23 45 67 89",
        "user_ids": [(6, 0, [user_provider.id])],
        "notes": "Société de sécurité — prestataire de démonstration.",
    })
    provider_traiteur = Provider.create({
        "name": "Saveurs & Events — Traiteur officiel", "code": "DEMO-PROV-TRAIT",
        "contact_name": "Julie Fontaine", "email": "contact@saveurs-events.demo",
        "phone": "+33 1 98 76 54 32",
        "notes": "Restauration officielle — prestataire de démonstration (sans compte utilisateur dédié).",
    })
    paul = _make_partner(env, "Paul Moreau", "#64748B", "paul.moreau@demo.local")
    julie = _make_partner(env, "Julie Fontaine", "#64748B", "julie.fontaine@demo.local")
    Person = env["accreditation.provider.person"]
    paul_person = Person.create({
        "provider_id": provider_sec.id, "partner_id": paul.id, "event_id": event.id,
        "category_id": cat_provider.id, "job_title": "Chef d'équipe sécurité",
        "valid_from": today - timedelta(days=1), "valid_to": today + timedelta(days=7),
        "state": "draft",
    })
    julie_person = Person.create({
        "provider_id": provider_traiteur.id, "partner_id": julie.id, "event_id": event.id,
        "category_id": cat_provider.id, "job_title": "Responsable logistique",
        "valid_from": today - timedelta(days=1), "valid_to": today + timedelta(days=7),
        "state": "draft",
    })
    paul_person.action_create_dossier()
    _prepare_dossier(env, paul_person.dossier_id, today, approve=True)
    paul_person.dossier_id.action_create_badge()
    badge_paul = paul_person.dossier_id.active_badge_id
    _assert(badge_paul, "un badge doit pouvoir être généré pour un prestataire approuvé.")
    badge_paul.write({"handover_location": "PC sécurité"})
    badge_paul.action_mark_printed()
    badge_paul.action_hand_over()
    paul_person.write({"state": "active"})

    # ------------------------------------------------------------------
    # Contrôles d'accès : autorisés, refusés, liste noire
    # ------------------------------------------------------------------
    Scan = env["accreditation.scan"]
    scan_youssef_ok = Scan.process_scan(zone_id=zone_field.id, token=badge_youssef.token, terminal_id=term_field.id, direction="entry")
    scan_youssef_vip = Scan.process_scan(zone_id=zone_vip.id, token=badge_youssef.token, terminal_id=term_vip.id, direction="entry")
    _assert(scan_youssef_ok.result == "granted", "le badge actif de Youssef doit être autorisé sur le terrain.")
    _assert(scan_youssef_vip.result == "denied", "un athlète ne doit pas accéder à l'espace VIP.")

    scan_sophie_ok = Scan.process_scan(zone_id=zone_vip.id, token=badge_sophie.token, terminal_id=term_vip.id, direction="entry")
    scan_sophie_back = Scan.process_scan(zone_id=zone_back.id, token=badge_sophie.token, terminal_id=term_back.id, direction="entry")
    _assert(scan_sophie_ok.result == "granted", "le badge VIP actif doit être autorisé dans l'espace VIP.")
    _assert(scan_sophie_back.result == "denied", "un VIP ne doit pas accéder au backstage.")

    scan_nadia_ok = Scan.process_scan(zone_id=zone_back.id, token=badge_nadia.token, terminal_id=term_back.id, direction="entry")
    _assert(scan_nadia_ok.result == "granted", "le badge encadrant actif doit être autorisé au backstage.")

    scan_paul_ok = Scan.process_scan(zone_id=zone_back.id, token=badge_paul.token, terminal_id=term_back.id, direction="entry")
    _assert(scan_paul_ok.result == "granted", "le badge prestataire actif doit être autorisé au backstage.")

    # Camille a un badge imprimé mais non remis : le contrôle doit refuser.
    scan_camille_denied = Scan.process_scan(zone_id=zone_press.id, token=badge_camille.token, terminal_id=term_press.id, direction="entry")
    _assert(scan_camille_denied.result == "denied", "un badge non remis ne doit pas être autorisé.")
    # L'ancien badge d'Amine est révoqué : le contrôle doit refuser.
    scan_amine_denied = Scan.process_scan(zone_id=zone_field.id, token=old_amine_badge.token, terminal_id=term_field.id, direction="entry")
    _assert(scan_amine_denied.result == "denied", "un badge révoqué ne doit pas être autorisé.")

    env["accreditation.blacklist"].create({
        "event_id": event.id, "partner_id": omar.id,
        "reason": "Incident de sécurité — donnée de démonstration",
        "date_from": today - timedelta(days=1), "date_to": today + timedelta(days=7),
    })

    env["ir.config_parameter"].sudo().set_str("sport_accreditation.default_event_id", str(event.id))
    return event
