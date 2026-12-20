import base64
import io
from datetime import timedelta
from types import SimpleNamespace

from PIL import Image

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase, tagged


def _photo_b64():
    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), (37, 99, 235)).save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


@tagged("post_install", "-at_install")
class TestAccreditation(TransactionCase):

    def setUp(self):
        super().setUp()
        self.env = self.env(user=self.env.ref("base.user_admin").id)
        manager_group = self.env.ref("sport_accreditation.group_accreditation_manager")
        if not self.env.user.has_group("sport_accreditation.group_accreditation_manager"):
            self.env.user.write({"group_ids": [(4, manager_group.id)]})
        self.photo = _photo_b64()
        self.today = fields.Date.today()
        self.base = self._setup_base()

    # ------------------------------------------------------------------
    # Fixtures
    # ------------------------------------------------------------------
    def _setup_base(self, provisional_max=10, final_max=2, reserve_max=1):
        today = self.today
        event = self.env["accreditation.event"].create({
            "name": "Événement de test",
            "code": "TEST-EVT",
            "date_start": today,
            "date_end": today + timedelta(days=10),
            "badge_valid_from": today - timedelta(days=1),
            "badge_valid_to": today + timedelta(days=10),
            "default_language": "fr",
        })
        site = self.env["accreditation.site"].create({
            "name": "Site de test", "code": "SITE-T", "event_id": event.id,
        })
        Zone = self.env["accreditation.zone"]
        zone_site = Zone.create({
            "name": "Site", "code": "Z-SITE", "site_id": site.id, "level": "site",
        })
        zone_allowed = Zone.create({
            "name": "Zone autorisée", "code": "Z-OK", "site_id": site.id,
            "parent_id": zone_site.id, "level": "field",
        })
        zone_forbidden = Zone.create({
            "name": "Zone interdite", "code": "Z-NO", "site_id": site.id,
            "parent_id": zone_site.id, "level": "vip",
        })
        doc_id = self.env["accreditation.document.type"].create({
            "name": "Pièce d'identité", "code": "TEST-ID", "requires_expiry": True,
        })
        Category = self.env["accreditation.category"]
        cat_ath = Category.create({
            "name": "Athlète test", "code": "TEST-ATH", "color": "#2563EB",
            "requires_photo": True,
            "required_document_type_ids": [(6, 0, [doc_id.id])],
            "default_zone_ids": [(6, 0, [zone_allowed.id])],
        })
        cat_staff = Category.create({
            "name": "Staff test", "code": "TEST-STAFF", "color": "#1F3864",
            "requires_photo": True,
            "default_zone_ids": [(6, 0, [zone_allowed.id])],
        })
        for cat in (cat_ath, cat_staff):
            self.env["accreditation.access.rule"].create({
                "category_id": cat.id,
                "zone_id": zone_allowed.id,
                "access_level": "full",
            })
        self.env["accreditation.badge.template"].create({
            "name": "Modèle de test",
            "event_id": event.id,
            "language": "fr",
            "header_text": "ACCÈS TEST",
            "footer_text": "Badge de test",
            "background_color": "#1F3864",
        })
        quota = self.env["accreditation.quota"].create({
            "event_id": event.id,
            "sport": "Sport test",
            "discipline": "Mixte",
            "competition": "Compétition test",
            "provisional_max": provisional_max,
            "final_max": final_max,
            "reserve_max": reserve_max,
        })
        context = self.env["accreditation.sport_context"].create({
            "event_id": event.id,
            "team_name": "Équipe test",
            "competition_name": "Compétition test",
            "sport": "Sport test",
            "discipline": "Mixte",
            "quota_id": quota.id,
        })
        return SimpleNamespace(
            event=event, site=site, zone_site=zone_site,
            zone_allowed=zone_allowed, zone_forbidden=zone_forbidden,
            doc_id=doc_id, cat_ath=cat_ath, cat_staff=cat_staff,
            quota=quota, context=context,
        )

    def _partner(self, name):
        return self.env["res.partner"].create({"name": name, "image_1920": self.photo})

    def _roster(self, list_type, lines, context=None, version=1):
        roster = self.env["accreditation.roster"].create({
            "event_id": self.base.event.id,
            "sport_context_id": (context or self.base.context).id,
            "list_type": list_type,
            "version": version,
        })
        for partner, category, state in lines:
            self.env["accreditation.roster.line"].create({
                "roster_id": roster.id,
                "partner_id": partner.id,
                "category_id": category.id,
                "state": state,
            })
        return roster

    def _validate_documents(self, dossier):
        for doc_type in dossier.category_id.required_document_type_ids:
            doc = self.env["accreditation.document"].create({
                "dossier_id": dossier.id,
                "document_type_id": doc_type.id,
                "name": doc_type.name,
                "expiry_date": self.today + timedelta(days=30) if doc_type.requires_expiry else False,
            })
            doc.action_validate()

    def _approve(self, dossier, add_documents=True, approve=True):
        if add_documents:
            self._validate_documents(dossier)
        vals = {
            "eligibility_ok": True,
            "photo_verified": True,
            "identity_verified": True,
        }
        if dossier.category_id.requires_photo and not dossier.photo:
            vals["photo"] = dossier.partner_id.image_1920 or self.photo
        dossier.write(vals)
        if dossier.state in ("draft", "pre_registered"):
            dossier.action_mark_ready()
        if approve and dossier.state != "approved":
            dossier.action_approve()
        return dossier

    def _single_badge(self, name="Titulaire", category=None):
        """Crée une liste finale confirmée avec un seul sélectionné approuvé."""
        partner = self._partner(name)
        category = category or self.base.cat_staff
        provisional = self._roster("provisional", [(partner, category, "pre_registered")])
        provisional.action_confirm_provisional()
        dossier = provisional.line_ids.dossier_id
        self._approve(dossier)
        final = self._roster("final", [(partner, category, "selected")])
        final.action_confirm_final()
        badge = dossier.active_badge_id
        self.assertTrue(badge)
        return partner, final, dossier, badge

    def _user(self, login, group_xmlid):
        group = self.env.ref(group_xmlid)
        base_user = self.env.ref("base.group_user")
        return self.env["res.users"].with_context(no_reset_password=True).create({
            "name": login,
            "login": login,
            "group_ids": [(6, 0, [base_user.id, group.id])],
        })

    # ------------------------------------------------------------------
    # 1. Cycle provisoire -> final -> quotas -> réserve sans badge
    # ------------------------------------------------------------------
    def test_01_provisional_final_quota_and_reserve(self):
        b = self.base
        p1, p2, p3 = (self._partner("Athlète 1"), self._partner("Athlète 2"), self._partner("Athlète 3"))

        provisional = self._roster("provisional", [
            (p1, b.cat_ath, "pre_registered"),
            (p2, b.cat_ath, "pre_registered"),
            (p3, b.cat_ath, "pre_registered"),
        ])
        provisional.action_confirm_provisional()
        self.assertEqual(provisional.state, "confirmed")
        self.assertEqual(len(provisional.line_ids), 3)
        self.assertTrue(all(line.dossier_id for line in provisional.line_ids))
        self.assertTrue(all(line.dossier_id.state == "pre_registered" for line in provisional.line_ids))
        self.assertFalse(self.env["accreditation.badge"].search([("event_id", "=", b.event.id)]))

        d1, d2, d3 = provisional.line_ids.dossier_id
        # Approbation bloquée tant que les pièces et l'éligibilité manquent.
        self.assertTrue(d1.approval_block_reason)
        with self.assertRaises(UserError):
            d1.action_approve()

        self._approve(d1)
        self.assertEqual(d1.state, "approved")
        self.assertFalse(d1.active_badge_id, "Aucun badge avant la liste finale confirmée.")

        final = self._roster("final", [
            (p1, b.cat_ath, "selected"),
            (p2, b.cat_ath, "selected"),
            (p3, b.cat_ath, "reserve"),
        ])
        final.action_confirm_final()
        self.assertEqual(final.state, "confirmed")
        fd1, fd2, fd3 = final.line_ids.dossier_id
        self.assertEqual(fd1, d1, "Le dossier provisoire doit être réutilisé.")
        self.assertEqual(self.env["accreditation.badge"].search_count([("event_id", "=", b.event.id)]), 1)
        self.assertTrue(d1.active_badge_id)
        self.assertEqual(d1.active_badge_id.state, "draft")

        # Le sélectionné non encore approuvé reste sans badge...
        self.assertEqual(fd2.state, "ready")
        self.assertFalse(fd2.active_badge_id)
        # ... et reçoit son badge dès son approbation (liste finale déjà confirmée).
        self._approve(fd2)
        self.assertTrue(fd2.active_badge_id)
        self.assertEqual(self.env["accreditation.badge"].search_count([("event_id", "=", b.event.id)]), 2)

        # Le suppléant reste sans badge, même avec un dossier prêt.
        self.assertEqual(fd3.state, "ready")
        self.assertFalse(fd3.active_badge_id)
        with self.assertRaises(UserError):
            final.line_ids.filtered(lambda l: l.partner_id == p3).action_promote()

    def test_02_promote_reserve_after_withdrawal(self):
        self.env.cr.execute("UPDATE accreditation_quota SET final_max = 1 WHERE id = %s", (self.base.quota.id,))
        self.base.quota.invalidate_recordset()
        self.base.context.invalidate_recordset()
        b = self.base
        p1, p2 = self._partner("Titulaire"), self._partner("Suppléant")
        provisional = self._roster("provisional", [
            (p1, b.cat_staff, "pre_registered"),
            (p2, b.cat_staff, "pre_registered"),
        ])
        provisional.action_confirm_provisional()
        for line in provisional.line_ids:
            self._approve(line.dossier_id)
        final = self._roster("final", [
            (p1, b.cat_staff, "selected"),
            (p2, b.cat_staff, "reserve"),
        ])
        final.action_confirm_final()
        line1 = final.line_ids.filtered(lambda l: l.partner_id == p1)
        line2 = final.line_ids.filtered(lambda l: l.partner_id == p2)
        badge1 = line1.dossier_id.active_badge_id
        self.assertTrue(badge1)
        self.assertFalse(line2.dossier_id.active_badge_id)

        with self.assertRaises(UserError):
            line2.action_promote()
        self.assertEqual(line2.state, "reserve")

        line1.action_withdraw()
        self.assertEqual(line1.state, "withdrawn")
        self.assertEqual(badge1.state, "revoked")
        self.assertEqual(line1.dossier_id.state, "cancelled")

        line2.action_promote()
        self.assertEqual(line2.state, "selected")
        badge2 = line2.dossier_id.active_badge_id
        self.assertTrue(badge2)
        self.assertEqual(badge2.state, "draft")
        self.assertNotEqual(badge2, badge1)

    # ------------------------------------------------------------------
    # 2. Badges : contrôle d'accès, liste noire, anti-passback, réimpression
    # ------------------------------------------------------------------
    def test_03_scan_lifecycle_blacklist_and_antipassback(self):
        b = self.base
        partner, final, dossier, badge = self._single_badge("Contrôlé")
        Scan = self.env["accreditation.scan"]
        zone_ok, zone_no = b.zone_allowed, b.zone_forbidden

        # Un badge non remis n'ouvre aucun accès.
        self.assertEqual(Scan.process_scan(zone_id=zone_ok.id, token=badge.token).result, "denied")
        badge.action_mark_printed()
        scan = Scan.process_scan(zone_id=zone_ok.id, token=badge.token)
        self.assertEqual(scan.result, "denied")
        self.assertIn("non remis", scan.reason)
        badge.action_hand_over()
        self.assertEqual(badge.state, "active")

        scan_ok = Scan.process_scan(zone_id=zone_ok.id, token=badge.token)
        self.assertEqual(scan_ok.result, "granted")
        scan_zone_no = Scan.process_scan(zone_id=zone_no.id, token=badge.token)
        self.assertEqual(scan_zone_no.result, "denied")
        self.assertIn("Zone non autorisée", scan_zone_no.reason)

        # Liste noire active puis désactivée.
        blacklist = self.env["accreditation.blacklist"].create({
            "event_id": b.event.id,
            "partner_id": partner.id,
            "reason": "Test liste noire",
            "date_from": self.today - timedelta(days=1),
            "date_to": self.today + timedelta(days=1),
        })
        scan_black = Scan.process_scan(zone_id=zone_ok.id, token=badge.token)
        self.assertEqual(scan_black.result, "denied")
        self.assertIn("liste noire", scan_black.reason)
        blacklist.active = False
        self.assertEqual(Scan.process_scan(zone_id=zone_ok.id, token=badge.token).result, "granted")

        # Anti-passback : une sortie clôt l'entrée précédente, puis entrée,
        # seconde entrée refusée, sortie et nouvelle entrée autorisée.
        Param = self.env["ir.config_parameter"].sudo()
        Param.set_bool("sport_accreditation.enable_anti_passback", True)
        try:
            self.assertEqual(Scan.process_scan(zone_id=zone_ok.id, token=badge.token, direction="exit").result, "granted")
            self.assertEqual(Scan.process_scan(zone_id=zone_ok.id, token=badge.token, direction="entry").result, "granted")
            scan_ap = Scan.process_scan(zone_id=zone_ok.id, token=badge.token, direction="entry")
            self.assertEqual(scan_ap.result, "denied")
            self.assertIn("Anti-passback", scan_ap.reason)
            self.assertEqual(Scan.process_scan(zone_id=zone_ok.id, token=badge.token, direction="exit").result, "granted")
            self.assertEqual(Scan.process_scan(zone_id=zone_ok.id, token=badge.token, direction="entry").result, "granted")
            # On referme le cycle pour la suite du test.
            Scan.process_scan(zone_id=zone_ok.id, token=badge.token, direction="exit")
        finally:
            Param.set_bool("sport_accreditation.enable_anti_passback", False)

        # Réimpression : l'ancien token est invalidé, le nouveau fonctionne.
        old_token = badge.token
        badge.action_reprint()
        self.assertNotEqual(badge.token, old_token)
        self.assertEqual(badge.reprint_count, 1)
        self.assertEqual(Scan.process_scan(zone_id=zone_ok.id, token=old_token).result, "denied")
        self.assertEqual(Scan.process_scan(zone_id=zone_ok.id, token=badge.token).result, "granted")

        # Suspension / levée / révocation.
        badge.write({"reason": "Contrôle complémentaire"})
        badge.action_suspend()
        scan_suspended = Scan.process_scan(zone_id=zone_ok.id, token=badge.token)
        self.assertEqual(scan_suspended.result, "denied")
        self.assertIn("suspendu", scan_suspended.reason)
        badge.action_unsuspend()
        self.assertEqual(badge.state, "active")
        self.assertEqual(Scan.process_scan(zone_id=zone_ok.id, token=badge.token).result, "granted")

        badge.action_revoke("Test révocation")
        scan_revoked = Scan.process_scan(zone_id=zone_ok.id, token=badge.token)
        self.assertEqual(scan_revoked.result, "denied")
        self.assertIn("révoqué", scan_revoked.reason)

    def test_04_badge_expiry_and_cron(self):
        b = self.base
        partner, final, dossier, badge = self._single_badge("Expiré")
        badge.action_mark_printed()
        badge.action_hand_over()
        badge.write({
            "valid_from": self.today - timedelta(days=10),
            "valid_to": self.today - timedelta(days=1),
        })
        self.env["accreditation.zone.right"].search([("badge_id", "=", badge.id)]).write({
            "valid_from": self.today - timedelta(days=10),
            "valid_to": self.today - timedelta(days=1),
        })
        Scan = self.env["accreditation.scan"]
        scan = Scan.process_scan(zone_id=b.zone_allowed.id, token=badge.token)
        self.assertEqual(scan.result, "denied")
        self.assertIn("expiré", scan.reason)
        self.env["accreditation.badge"]._cron_expire_badges()
        self.assertEqual(badge.state, "expired")

    # ------------------------------------------------------------------
    # 3. Remplacement sur liste finale et unicité du badge actif
    # ------------------------------------------------------------------
    def test_05_replacement_and_single_active_badge(self):
        b = self.base
        p_old, p_new, p_new2 = self._partner("Remplacé"), self._partner("Remplaçant"), self._partner("Remplaçant 2")
        provisional = self._roster("provisional", [(p_old, b.cat_ath, "pre_registered")])
        provisional.action_confirm_provisional()
        self._approve(provisional.line_ids.dossier_id)
        final = self._roster("final", [(p_old, b.cat_ath, "selected")])
        final.action_confirm_final()
        old_line = final.line_ids
        old_badge = old_line.dossier_id.active_badge_id
        old_badge.action_mark_printed()
        old_badge.action_hand_over()

        # Remplacement vers une catégorie sans pièce obligatoire : auto-approbation.
        wiz = self.env["accreditation.replace.wizard"].create({
            "old_line_id": old_line.id,
            "new_partner_id": p_new.id,
            "new_category_id": b.cat_staff.id,
            "reason": "Blessure",
        })
        wiz.action_replace()
        self.assertEqual(final.version, 2)
        self.assertEqual(old_line.state, "replaced")
        self.assertEqual(old_badge.state, "revoked")
        new_line = final.line_ids.filtered(lambda l: l.partner_id == p_new)
        self.assertEqual(new_line.state, "selected")
        self.assertEqual(new_line.replaces_line_id, old_line)
        self.assertEqual(new_line.dossier_id.state, "approved")
        new_badge = new_line.dossier_id.active_badge_id
        self.assertTrue(new_badge)
        self.assertEqual(new_badge.replaces_badge_id, old_badge)

        # Remplacement vers une catégorie avec pièce obligatoire : reste prêt à décider.
        wiz2 = self.env["accreditation.replace.wizard"].create({
            "old_line_id": new_line.id,
            "new_partner_id": p_new2.id,
            "new_category_id": b.cat_ath.id,
            "reason": "Remplacement complémentaire",
        })
        wiz2.action_replace()
        self.assertEqual(final.version, 3)
        self.assertEqual(new_badge.state, "revoked")
        line2 = final.line_ids.filtered(lambda l: l.partner_id == p_new2)
        dossier2 = line2.dossier_id
        self.assertEqual(dossier2.state, "ready")
        self.assertFalse(dossier2.active_badge_id)
        self._approve(dossier2)
        badge2 = dossier2.active_badge_id
        self.assertEqual(badge2.state, "draft")
        self.assertEqual(badge2.replaces_badge_id, new_badge)
        # Un seul badge actif par personne et par événement.
        self.assertEqual(self.env["accreditation.badge"].search_count([
            ("partner_id", "=", p_new2.id),
            ("event_id", "=", b.event.id),
            ("state", "in", ["draft", "to_print", "printed", "issued", "active", "suspended"]),
        ]), 1)

        # Contrainte directe : deux dossiers approuvés pour la même personne.
        px = self._partner("Doublon")
        Dossier = self.env["accreditation.dossier"]
        d_a = Dossier.create({
            "partner_id": px.id, "event_id": b.event.id,
            "category_id": b.cat_staff.id, "state": "approved",
        })
        d_b = Dossier.create({
            "partner_id": px.id, "event_id": b.event.id,
            "category_id": b.cat_staff.id, "state": "approved",
        })
        self.env["accreditation.badge"].create({"dossier_id": d_a.id})
        with self.assertRaises(ValidationError):
            self.env["accreditation.badge"].create({"dossier_id": d_b.id})

    # ------------------------------------------------------------------
    # 4. Sécurité : rôles, restrictions délégation et prestataire
    # ------------------------------------------------------------------
    def test_06_security_roles_and_record_permissions(self):
        b = self.base
        user_delegation = self._user("test.delegation", "sport_accreditation.group_accreditation_delegation")
        user_provider = self._user("test.provider", "sport_accreditation.group_accreditation_provider")
        user_auditor = self._user("test.auditor", "sport_accreditation.group_accreditation_auditor")
        user_controller = self._user("test.controller", "sport_accreditation.group_accreditation_controller")
        b.context.write({"delegation_user_ids": [(6, 0, [user_delegation.id])]})

        # Dossier de la délégation
        p_main, final, dossier, badge = self._single_badge("Délégation")
        badge.action_mark_printed()
        badge.action_hand_over()

        # Autre cadre sportif non délégué
        other_context = self.env["accreditation.sport_context"].create({
            "event_id": b.event.id, "team_name": "Autre équipe",
            "competition_name": "Autre compétition", "sport": "Autre sport",
            "quota_id": b.quota.id,
        })
        self.assertFalse(other_context.delegation_user_ids)
        p_other = self._partner("Hors délégation")
        other_roster = self._roster("provisional", [(p_other, b.cat_staff, "pre_registered")], context=other_context)
        other_roster.action_confirm_provisional()
        other_dossier = other_roster.line_ids.dossier_id

        # La délégation ne voit que ses cadres sportifs.
        visible_contexts = self.env["accreditation.sport_context"].with_user(user_delegation).search([("event_id", "=", b.event.id)])
        self.assertIn(b.context, visible_contexts)
        self.assertNotIn(other_context, visible_contexts)
        with self.assertRaises(AccessError):
            other_dossier.with_user(user_delegation).read(["name"])
        self.assertEqual(
            self.env["accreditation.roster"].with_user(user_delegation).search_count([("sport_context_id", "=", other_context.id)]),
            0,
        )
        self.assertTrue(dossier.with_user(user_delegation).read(["name"]))

        # Prestataire : accès limité à sa société, son personnel et ses dossiers/badges.
        # La société est créée par le responsable d'accréditation, puis rattachée au compte prestataire.
        Provider = self.env["accreditation.provider"]
        provider = Provider.create({
            "name": "Prestataire test", "code": "TEST-PROV",
            "user_ids": [(6, 0, [user_provider.id])],
        })
        Provider.create({
            "name": "Autre prestataire", "code": "TEST-PROV-2",
        })
        visible_providers = Provider.with_user(user_provider).search([])
        self.assertEqual(visible_providers, provider)
        with self.assertRaises(AccessError):
            Provider.with_user(user_provider).create({"name": "Interdit", "code": "TEST-PROV-3"})

        p_prov = self._partner("Agent prestataire")
        prov_person = self.env["accreditation.provider.person"].with_user(user_provider).create({
            "provider_id": provider.id,
            "partner_id": p_prov.id,
            "event_id": b.event.id,
            "category_id": b.cat_ath.id,
            "valid_from": self.today - timedelta(days=1),
            "valid_to": self.today + timedelta(days=1),
        })
        prov_person.action_create_dossier()
        prov_dossier = self.env["accreditation.dossier"].browse(prov_person.dossier_id.id)
        self.assertEqual(prov_dossier.state, "pre_registered")
        # Le prestataire peut déposer une pièce pour son personnel, sans pouvoir la valider.
        prov_doc = self.env["accreditation.document"].with_user(user_provider).create({
            "dossier_id": prov_dossier.id,
            "document_type_id": b.doc_id.id,
            "name": "Pièce d'identité",
            "expiry_date": self.today + timedelta(days=30),
        })
        with self.assertRaises(AccessError):
            prov_doc.with_user(user_provider).action_validate()
        with self.assertRaises(AccessError):
            prov_dossier.with_user(user_provider).write({"eligibility_ok": True})
        # L'agent d'accréditation valide la pièce et met le dossier en état d'être décidé.
        admin_doc = self.env["accreditation.document"].browse(prov_doc.id)
        admin_doc.action_validate()
        self._approve(prov_dossier, add_documents=False, approve=False)
        self.assertEqual(prov_dossier.state, "ready")
        # Même prêt, un prestataire ne peut pas approuver son propre dossier.
        with self.assertRaises(AccessError):
            prov_dossier.with_user(user_provider).action_approve()
        prov_dossier.action_approve()
        prov_dossier.action_create_badge()
        prov_badge = prov_dossier.active_badge_id
        self.assertTrue(prov_badge)
        self.assertEqual(self.env["accreditation.dossier"].with_user(user_provider).search([]), prov_dossier)
        self.assertTrue(prov_badge.with_user(user_provider).read(["badge_number"]))
        with self.assertRaises(AccessError):
            badge.with_user(user_provider).read(["badge_number"])
        with self.assertRaises(AccessError):
            badge.with_user(user_provider).action_revoke("Interdit")

        # Auditeur : lecture seule.
        self.assertTrue(dossier.with_user(user_auditor).read(["name"]))
        with self.assertRaises(AccessError):
            self.env["accreditation.event"].with_user(user_auditor).create({
                "name": "Interdit", "code": "TEST-AUDIT",
                "date_start": self.today, "date_end": self.today + timedelta(days=1),
            })
        with self.assertRaises(AccessError):
            badge.with_user(user_auditor).action_revoke("Interdit")

        # Contrôleur : peut contrôler les accès mais pas gérer les dossiers.
        wiz = self.env["accreditation.scan.wizard"].with_user(user_controller).create({
            "zone_id": b.zone_allowed.id,
            "token_input": badge.token,
        })
        wiz.action_check()
        self.assertEqual(wiz.result, "granted")
        self.assertTrue(dossier.with_user(user_controller).read(["name"]))
        with self.assertRaises(AccessError):
            dossier.with_user(user_controller).write({"eligibility_ok": False})

    # ------------------------------------------------------------------
    # 5. Rapport badge et tableau de bord
    # ------------------------------------------------------------------
    def test_07_report_and_dashboard(self):
        b = self.base
        partner, final, dossier, badge = self._single_badge("Rapport")
        badge.action_mark_printed()
        badge.action_hand_over()
        report = self.env.ref("sport_accreditation.action_report_accreditation_badge")
        html, _fmt = self.env["ir.actions.report"]._render_qweb_html(report.id, badge.ids)
        html_text = html.decode("utf-8") if isinstance(html, bytes) else html
        self.assertIn("class=\"article\"", html_text)
        self.assertIn(badge.badge_number, html_text)
        self.assertNotIn(badge.token, html_text)
        self.assertEqual(badge.qr_payload, badge.token)
        qr_b64 = badge.qr_image.to_base64()
        self.assertTrue(base64.b64decode(qr_b64).startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertIn(f"data:image/png;base64,{qr_b64}", html_text)
        self.assertNotIn("/report/barcode/QR/", html_text)

        dashboard = self.env["accreditation.dashboard"].create({})
        self.assertGreaterEqual(dashboard.dossier_total, 1)
        self.assertGreaterEqual(dashboard.badge_total, 1)
        self.assertGreaterEqual(dashboard.scan_total, 0)
        action = dashboard.action_open_dossiers()
        self.assertEqual(action["res_model"], "accreditation.dossier")
