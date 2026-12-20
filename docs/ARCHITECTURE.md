# Architecture technique — `sport_accreditation`

> **Version documentée :** 1.2.2 — **Odoo 20**
>
> Ce document décrit l'implémentation réelle du module : objets métier, relations, workflows, sécurité, API, rapport de badge, données de démonstration et décisions techniques. Il complète le [`README.md`](../README.md), qui reste la référence pour l'installation et l'utilisation.

**Documentation associée :** [`index`](README.md) · [`exploitation`](OPERATIONS.md) · [`guide utilisateur`](USER_GUIDE.md) · [`API`](API.md) · [`tests et recette`](TESTING.md) · [`intégration`](INTEGRATION.md).

---

## 1. Objet du module

`sport_accreditation` couvre l'accréditation d'un événement sportif, de l'inscription nominative jusqu'au contrôle d'accès :

- référentiels de l'événement : sites, zones, terminaux, catégories, documents, quotas, modèles de badge ;
- **rosters** provisoires et finaux, avec quotas et suppléants ;
- **dossiers** d'accréditation, pièces justificatives et décision d'approbation ;
- **badges** nominatifs, QR opaque, droits de zone et cycle de vie ;
- **contrôle d'accès** par assistant Odoo ou API JSON-RPC ;
- **prestataires** et leur personnel ;
- **audit** des actions sensibles ;
- **tableau de bord Kanban** et reporting PDF.

Le module est volontairement **autonome** : les données normalement fournies par les autres briques du projet (Inscription Sportive, RH & Volontaires, etc.) sont simulées localement. `res.partner` reste le point d'ancrage de l'identité des personnes.

---

## 2. Vue d'ensemble de l'architecture

Le module respecte l'architecture déclarative d'Odoo :

```text
┌──────────────────────────────────────────────────────────────┐
│ Interface Odoo (web client)                                  │
│  • menus, vues liste/formulaire/Kanban, assistants             │
│  • boutons d'action et rapports QWeb                          │
└───────────────────────────┬──────────────────────────────────┘
                            │ ORM / RPC
┌───────────────────────────▼──────────────────────────────────┐
│ Couche métier Python                                         │
│  • modèles métier (event, roster, dossier, badge, scan…)     │
│  • assistants (scan, remplacement)                           │
│  • contrôleur API JSON-RPC                                   │
└───────────────────────────┬──────────────────────────────────┘
                            │
┌───────────────────────────▼──────────────────────────────────┐
│ Persistance Odoo                                             │
│  • PostgreSQL : tables métier                                │
│  • ir.attachment : photos, documents, QR, icône de menu       │
│  • ir.config_parameter : paramètres                           │
│  • ir.sequence / ir.cron : numérotation et expiration         │
└──────────────────────────────────────────────────────────────┘
```

Principes structurants :

1. **Aucune dépendance à `mail`** : pas de chatter, pas de Discuss, pas de dépendance circulaire avec les autres modules du projet.
2. **Aucune modification globale d'Odoo** : le thème et les composants Odoo standard ne sont pas surchargés. Les styles du tableau de bord sont limités à `.acc_dashboard`.
3. **Objets métier explicites** : chaque étape du cycle d'accréditation possède son modèle, ses états et ses méthodes d'action.
4. **Traçabilité** : les décisions et actions sensibles écrivent dans `accreditation.audit.log`.
5. **Frontière d'intégration claire** : les données simulées sont isolées dans `sport_context`, `quota` et `demo/seed.py`.

---

## 3. Dépendances et prérequis

| Élément | Rôle | Remarque |
|---|---|---|
| **Odoo 20.0** | Plateforme | Le module utilise les API Odoo 20 (`models.Constraint`, `BinaryBytes`, `ir.access`, etc.). |
| **`base`** | Utilisateurs, partenaires, séquences, paramètres, cron | Dépendance obligatoire. |
| **`web`** | Client web, QWeb, rapports, helpers d'image | Dépendance obligatoire. |
| **PostgreSQL** | Base de données | Nécessaire au fonctionnement standard d'Odoo. |
| **wkhtmltopdf** | Génération PDF | Requis pour imprimer les badges en PDF. |
| **Moteur de codes-barres Odoo** | Génération du QR | Utilisé via `ir.actions.report.barcode('QR', …)` ; aucune bibliothèque QR externe n'est ajoutée. |
| **Pillow** | Génération des avatars de démonstration | Fourni avec Odoo ; utilisé uniquement par `demo/seed.py`. |
| **`secrets` (stdlib)** | Génération des tokens de badge | `token_urlsafe(24)`. |

Le module **ne dépend pas** de :

- `mail` ou Discuss ;
- `mgsi_test` ou d'un autre module métier du projet ;
- un service web externe de vérification ;
- `web.base.url` pour le QR (le QR est embarqué en data URI dans le PDF).

---

## 4. Cartographie du dépôt

```text
sport_accreditation/
├── __manifest__.py              # métadonnées, dépendances, ordre de chargement
├── __init__.py                  # import des modèles, assistants, contrôleurs, hook
├── hooks.py                     # post_init_hook + rafraîchissement de l'icône
│
├── models/                      # modèles métier et extensions Odoo
│   ├── event.py                 # accreditation.event
│   ├── site_zone.py             # accreditation.site, accreditation.zone
│   ├── referential.py           # documents, catégories, règles, modèles, quotas, contextes
│   ├── roster.py                # accreditation.roster, accreditation.roster.line
│   ├── dossier.py               # accreditation.dossier
│   ├── document.py              # accreditation.document
│   ├── badge.py                 # accreditation.badge, QR, cycle de vie, contrôle
│   ├── zone_right.py            # accreditation.zone.right
│   ├── access.py                # terminal, liste noire, scan
│   ├── provider.py              # prestataires et personnel prestataire
│   ├── audit.py                 # journal d'audit immuable
│   ├── res_partner.py           # extension de res.partner
│   ├── dashboard.py             # statistiques transitoires (modèle historique)
│   ├── dashboard_card.py        # vue SQL + cartes Kanban
│   ├── ir_module.py             # icône versionnée / cache navigateur
│   └── settings.py              # res.config.settings
│
├── wizard/
│   ├── scan_wizard.py           # écran de contrôle d'accès
│   └── replace_wizard.py        # remplacement sur liste finale
│
├── controllers/
│   └── api.py                   # POST /api/accreditation/v1/check
│
├── security/
│   ├── security.xml             # groupes, privilège, catégorie
│   └── ir.access.csv            # ACL Odoo 20 + domaines par groupe
│
├── data/
│   ├── sequences.xml            # séquences dossier et badge
│   ├── config_data.xml          # paramètre de rétention par défaut
│   ├── cron.xml                 # expiration quotidienne des badges
│   └── icon_refresh.xml         # rappel de rafraîchissement de l'icône
│
├── demo/
│   ├── demo.xml                 # volontairement minimal
│   └── seed.py                  # jeu de démonstration réaliste
│
├── report/
│   ├── badge_report.xml         # paperformat + action de rapport
│   └── badge_template.xml       # template QWeb du badge
│
├── views/                       # vues liste/formulaire/Kanban, menus, paramètres
├── static/
│   ├── description/icon.png     # icône fournie par le projet
│   └── src/
│       ├── img/                 # SVG dédiés au tableau de bord
│       └── scss/                # styles limités à .acc_dashboard
│
├── tests/
│   └── test_accreditation.py    # 7 tests métier, sécurité et rapport
└── migrations/                  # migrations de l'icône (1.1.0, 1.2.0, 1.2.2)
```

---

## 5. Chargement du module dans Odoo

L'ordre déclaré dans `__manifest__.py` est important :

1. `security/security.xml` : crée la catégorie, le privilège et les groupes.
2. `security/ir.access.csv` : accorde les droits par groupe.
3. `data/sequences.xml`, `data/config_data.xml`, `data/cron.xml` : données techniques.
4. Vues et actions (`views/*.xml`).
5. Menus (`views/menus.xml`).
6. Rapport (`report/*.xml`).
7. `data/icon_refresh.xml` : réapplique l'URL versionnée de l'icône après le chargement des menus.

Le module est marqué `application = True` et `auto_install = False`. Il n'est donc jamais installé automatiquement par un autre module.

`post_init_hook` est exécuté à l'installation. Il :

1. rafraîchit l'icône du module et du menu racine ;
2. si le drapeau démo du module est actif, appelle `demo.seed.seed_demo_data(env)`.

`demo/demo.xml` est volontairement vide : le jeu de démonstration réaliste est généré par du code Python, pas par des enregistrements XML.

---

## 6. Modèle de données

### 6.1 Vue synthétique

| Modèle | Rôle | Relations et contraintes principales |
|---|---|---|
| `accreditation.event` | Événement d'accréditation | `code` unique ; dates de début/fin et période de validité des badges. |
| `accreditation.site` | Site physique de l'événement | `event_id` obligatoire ; `code` unique par événement. |
| `accreditation.zone` | Zone contrôlée, arborescente | `site_id` obligatoire ; `parent_id` ; `code` unique par événement ; `complete_name` récursif. |
| `accreditation.terminal` | Terminal de contrôle | `code` unique ; site et zone par défaut optionnels. |
| `accreditation.document.type` | Type de pièce justificative | `code` unique ; `requires_expiry` impose une date d'expiration à la validation. |
| `accreditation.category` | Catégorie d'accréditation | `code` unique ; photo obligatoire ; documents requis ; zones par défaut ; couleur. |
| `accreditation.access.rule` | Règle catégorie × zone | Catégorie et zone obligatoires ; dates optionnelles ; niveau `full` / `escort` / `restricted`. |
| `accreditation.badge.template` | Modèle d'impression | Événement obligatoire ; catégorie optionnelle ; en-tête, pied, logo, couleur, langue. |
| `accreditation.quota` | Quotas simulés d'Inscription Sportive | `provisional_max`, `final_max`, `reserve_max` positifs ou nuls ; `external_id`, `source`. |
| `accreditation.sport_context` | Cadre sportif simulé | Événement, équipe, compétition, sport, discipline, quota, utilisateurs délégation. |
| `accreditation.roster` | Liste provisoire ou finale | `unique(event_id, sport_context_id, list_type, version)` ; état `draft/confirmed/superseded/cancelled`. |
| `accreditation.roster.line` | Personne dans un roster | `unique(roster_id, partner_id)` ; personne, catégorie, rôle, état, dossier lié, remplacements. |
| `accreditation.dossier` | Dossier d'accréditation | Personne, événement, catégorie ; pièces, photo, éligibilité, décision, badge(s). |
| `accreditation.document` | Pièce d'un dossier | Type, fichier, état `pending/valid/rejected`, expiration, vérificateur. |
| `accreditation.badge` | Badge nominatif | Numéro unique, token unique, QR, dossier, état, validité, droits de zone, scans. |
| `accreditation.zone.right` | Droit d'un badge sur une zone | Badge + zone ; dates de validité ; niveau d'accès. |
| `accreditation.provider` | Société prestataire | `code` unique ; contacts ; utilisateurs rattachés ; personnel. |
| `accreditation.provider.person` | Personnel d'un prestataire | Société, personne, événement, catégorie, validité, dossier, badge. |
| `accreditation.scan` | Journal des contrôles | Badge, zone, terminal, opérateur, date, sens, résultat, motif. |
| `accreditation.blacklist` | Liste noire d'accès | Événement, personne, badge optionnel, période, motif. |
| `accreditation.audit.log` | Journal d'audit métier | Action, utilisateur, objet, description, avant/après. |
| `accreditation.dashboard` | Statistiques transitoires | Modèle `TransientModel` de compteurs ; utilisé par les tests et des appels programmatiques. |
| `accreditation.dashboard.card` | Cartes du tableau de bord | Modèle `_auto = False` adossé à une vue SQL ; lecture seule. |
| `res.partner` (extension) | Identité des personnes | Dossiers, badges, compteurs, pièce d'identité. |

### 6.2 Relations principales

```text
event
 ├─< site ─< zone ─< zone (parent/enfant)
 │             └─< access.rule >─ category
 ├─< quota ─< sport.context ─< roster ─< roster.line
 │                                │          ├─ partner
 │                                │          ├─ category
 │                                │          └─ dossier
 ├─< badge.template
 └─< provider.person >─ provider

partner ─< dossier ─< document
             ├─< badge ─< zone.right
             │      └─< scan >─ zone / terminal
             └─< provider.person

event ─< blacklist >─ partner
event/partner/dossier/badge ─< audit.log (référence générique)
```

Cardinalités importantes :

- un **événement** possède plusieurs sites, quotas, cadres sportifs et modèles de badge ;
- un **cadre sportif** possède plusieurs rosters (provisoire/final, plusieurs versions) ;
- un **roster** possède plusieurs lignes ; une ligne peut être reliée à un dossier ;
- un **dossier** possède plusieurs documents et plusieurs badges historiques, mais un seul **badge actif** à la fois ;
- un **badge** possède plusieurs droits de zone et plusieurs scans ;
- un **prestataire** possède plusieurs personnels ; un personnel possède au plus un dossier/badge actif dans le flux standard ;
- un **scan** est toujours rattaché à une zone ; le badge peut être inconnu (`False`) et le motif est alors conservé.

### 6.3 Contraintes et invariants

Les contraintes sont majoritairement portées par le modèle Python et/ou par des `models.Constraint` Odoo 20 :

- unicité du code d'un événement ;
- unicité `(event_id, code)` pour un site et une zone ;
- unicité du code terminal ;
- unicité du code de type de document, de catégorie, de prestataire ;
- unicité `(event_id, sport_context_id, list_type, version)` d'un roster ;
- unicité `(roster_id, partner_id)` dans un roster ;
- unicité du numéro et du token d'un badge ;
- **un seul badge actif par personne et par événement** ;
- dates de badge, de droit de zone, de règle d'accès et de personnel prestataire cohérentes ;
- quotas positifs ou nuls ;
- un document avec `requires_expiry` ne peut pas être validé sans date d'expiration ;
- un prestataire ne peut pas modifier les champs sensibles d'un dossier ou d'un document.

> Les états considérés comme « actifs » pour l'unicité du badge sont :
> `draft`, `to_print`, `printed`, `issued`, `active`, `suspended`.
> Les états `revoked`, `expired` et `replaced` sont invalides.

---

## 7. États et transitions

### 7.1 Dossier (`accreditation.dossier`)

| État | Signification |
|---|---|
| `draft` | Brouillon technique ; rare dans le flux standard. |
| `pre_registered` | Pré-dossier créé par un roster provisoire ou par un prestataire. |
| `ready` | Dossier complet, prêt à décider. |
| `approved` | Décision favorable. |
| `refused` | Décision défavorable. |
| `cancelled` | Dossier clos, retiré ou remplacé. |

Transitions principales :

- `action_mark_ready()` : `draft` ou `pre_registered` → `ready` ;
- `action_approve()` : `ready` (ou autre état non final) → `approved`, si `approval_block_reason` est vide ;
- `action_refuse()` : exige un `refusal_reason` ; refuse un dossier approuvé avec badge actif ;
- `action_cancel()` : annule et révoque le badge actif éventuel ;
- `_ensure_badge()` : crée le badge uniquement si le dossier est `approved`.

`approval_block_reason` est calculé dynamiquement et bloque l'approbation lorsque :

1. la catégorie exige une photo et que le dossier n'en a pas ;
2. un document obligatoire n'est pas validé ;
3. l'éligibilité n'est pas confirmée ;
4. un autre badge actif existe déjà pour la même personne et le même événement (contrôle effectué tant que le dossier n'est pas finalisé).

### 7.2 Badge (`accreditation.badge`)

| État | Signification |
|---|---|
| `draft` | Badge généré, pas encore imprimé. |
| `to_print` | À imprimer (état nominal disponible, non positionné automatiquement par les actions standard). |
| `printed` | Marqué imprimé. |
| `issued` | Remis (état nominal disponible, non positionné automatiquement par les actions standard). |
| `active` | Badge remis et utilisable au contrôle. |
| `suspended` | Suspendu temporairement ; accès refusé. |
| `revoked` | Révoqué définitivement. |
| `expired` | Expiré par date ou par cron. |
| `replaced` | Remplacé par un autre badge. |

Actions principales :

- `action_mark_printed()` : `draft`/`to_print` → `printed`, horodatage et audit ;
- `action_hand_over()` : badge non invalide et non suspendu → `active`, horodatage et audit ; le lieu de remise est repris s'il est renseigné ;
- `action_activate()` : `to_print`/`printed`/`issued` → `active` ;
- `action_suspend()` : `active` → `suspended`, motif obligatoire ;
- `action_unsuspend()` : `suspended` → `active`, motif effacé ;
- `action_revoke(reason)` : → `revoked`, motif et métadonnées conservés ;
- `action_reprint()` : génère un **nouveau token**, incrémente `reprint_count`, invalide l'ancien QR ;
- `_cron_expire_badges()` : passe à `expired` les badges actifs dont `valid_to` est dépassé ;
- `action_print_badge()` : lance le rapport QWeb.

Un badge n'ouvre l'accès que s'il est **strictement** dans l'état `active`. Les états `printed` ou `issued` ne suffisent pas.

### 7.3 Roster et ligne de roster

**Roster** : `draft` → `confirmed` ; `cancelled` possible ; une ancienne liste finale confirmée peut devenir `superseded` lors de la confirmation d'une nouvelle version.

**Ligne** : `pre_registered` → `selected` / `reserve` / `withdrawn` / `replaced`.

Règles :

- une ligne d'un roster confirmé ne peut pas être supprimée (`unlink` interdit) ;
- une personne ne peut apparaître qu'une fois dans un roster ;
- une ligne `reserve` ne reçoit aucun badge tant qu'elle n'est pas promue ;
- une ligne `withdrawn` ou `replaced` peut révoquer le badge actif et annuler le dossier associé ;
- le remplacement crée une nouvelle ligne `selected` et relie les deux lignes via `replaces_line_id` / `replaced_by_line_id`.

### 7.4 Scan

| Champ | Valeurs |
|---|---|
| `direction` | `entry` (défaut) ou `exit` |
| `result` | `granted` ou `denied` |
| `reason` | Motif lisible du refus, vide si accordé |

Chaque appel crée un enregistrement, même en cas de refus ou de badge inconnu.

---

## 8. Workflows métier détaillés

### 8.1 Roster provisoire

Méthode : `accreditation.roster.action_confirm_provisional()`.

1. Vérifie que le roster est de type `provisional`, à l'état `draft`, et contient au moins une ligne.
2. Vérifie le quota provisoire : toutes les lignes non `withdrawn` comptent.
3. Pour chaque ligne :
   - si elle est `withdrawn`, le dossier existant est annulé s'il n'est pas déjà annulé/refusé ;
   - sinon, `line._ensure_dossier()` crée ou réutilise un dossier dans le même événement, la même personne et le même cadre sportif ;
   - un dossier encore en `draft` passe en `pre_registered`.
4. Passe le roster en `confirmed` et journalise l'action.
5. **Aucun badge n'est généré.**

La réutilisation d'un dossier existant évite de dupliquer les pièces lorsqu'une personne passe d'une liste provisoire à une liste finale.

### 8.2 Instruction et décision du dossier

1. Les documents sont créés dans `accreditation.document` et validés par `action_validate()`.
2. La photo peut être reprise de `res.partner.image_1920` lors de la création du dossier.
3. L'agent renseigne `photo_verified`, `identity_verified`, `eligibility_ok`.
4. `action_mark_ready()` positionne le dossier en `ready`.
5. `action_approve()` vérifie `approval_block_reason`, puis :
   - passe le dossier en `approved` ;
   - enregistre `decision_by_id` et `decision_date` ;
   - écrit un journal d'audit ;
   - génère un badge **uniquement** si le dossier est issu d'une ligne `selected` d'une liste finale confirmée.
6. `action_refuse()` exige un motif et refuse un dossier qui possède encore un badge actif.
7. `action_cancel()` révoque le badge actif éventuel.

Un dossier peut être approuvé avant la confirmation de la liste finale ; dans ce cas, le badge sera créé plus tard, au moment de la confirmation finale.

### 8.3 Roster final

Méthode : `accreditation.roster.action_confirm_final()`.

1. Vérifie le type `final`, l'état `draft` et la présence de lignes.
2. Les lignes encore `pre_registered` deviennent `withdrawn` (non retenues).
3. Vérifie les quotas `final_max` et `reserve_max`.
4. Pour chaque ligne :
   - `selected` ou `reserve` : crée/réutilise le dossier ;
   - un dossier `pre_registered` passe en `ready` ;
   - un `selected` déjà approuvé reçoit son badge ;
   - un `reserve` reste sans badge ;
   - les autres lignes voient leur dossier annulé.
5. Si une autre liste finale confirmée existe pour le même cadre sportif :
   - les personnes sélectionnées qui ne figurent pas dans la nouvelle liste voient leur badge révoqué ;
   - l'ancienne liste passe en `superseded`.
6. La nouvelle liste passe en `confirmed`.

### 8.4 Promotion et retrait d'un suppléant

- `line.action_promote()` : réservé à une liste finale confirmée et à une ligne `reserve`. Vérifie le quota final, passe la ligne en `selected`, prépare le dossier et génère le badge si le dossier est déjà approuvé.
- `line.action_withdraw()` : révoque le badge actif, passe la ligne en `withdrawn` et annule le dossier.

### 8.5 Remplacement sur liste finale

Assistant : `accreditation.replace.wizard`.

1. Vérifie que l'ancienne ligne est `selected` sur une liste finale confirmée.
2. Vérifie que la nouvelle personne n'est pas déjà dans le roster.
3. Incrémente la version du roster (version maximale existante + 1).
4. Révoque l'ancien badge s'il existe.
5. Crée une nouvelle ligne `selected`, avec `replaces_line_id` et le motif.
6. Passe l'ancienne ligne en `replaced`, annule l'ancien dossier.
7. Crée/réutilise le dossier de la nouvelle personne et le passe en `ready`.
8. Si la catégorie n'exige ni photo ni document manquant et qu'aucun autre blocage n'existe, approuve automatiquement le dossier et génère le badge ; sinon, le dossier reste à instruire.
9. Le nouveau badge référence l'ancien via `replaces_badge_id` / `replaced_by_badge_id`.

Le remplacement est donc **un nouveau dossier et un nouveau badge**, pas une simple modification du badge existant.

### 8.6 Cycle de vie du badge et réimpression

- Un badge est créé avec un numéro de séquence et un token aléatoire.
- À la création, les droits de zone sont générés automatiquement :
  - à partir des `access.rule` actives de la catégorie pour l'événement, avec intersection des dates badge/règle ;
  - à défaut, à partir des `category.default_zone_ids` du même événement.
- `action_reprint()` génère un nouveau token : le QR précédent ne permet plus de retrouver le badge.
- La suspension et la révocation sont journalisées.
- Le cron quotidien expire les badges dont la date de fin est dépassée.

### 8.7 Prestataires

- Une société prestataire est créée par un agent/responsable.
- Le personnel prestataire (`accreditation.provider.person`) est rattaché à la société, à un événement et à une catégorie.
- `action_create_dossier()` crée un dossier `pre_registered` avec la photo du partenaire.
- Un utilisateur prestataire ne voit que sa société, son personnel, ses dossiers, documents, badges et scans.
- Il peut déposer des pièces, mais ne peut ni valider un document, ni approuver un dossier : ces champs sont protégés côté Python en plus des ACL.

---

## 9. Contrôle d'accès

### 9.1 Point d'entrée

Deux interfaces utilisent la même méthode `accreditation.scan.process_scan()` :

1. l'assistant Odoo `accreditation.scan.wizard` (`action_check()`) ;
2. l'API JSON-RPC `/api/accreditation/v1/check`.

### 9.2 Algorithme exact de décision

`process_scan()` :

1. vérifie que la zone existe ;
2. cherche le badge par `token` si fourni, sinon par `badge_number` (le token est prioritaire si les deux sont fournis) ;
3. si aucun badge n'est trouvé : motif « Token ou numéro de badge inconnu » ;
4. sinon, `_get_access_denial_reason(zone, direction)` évalue dans cet ordre :
   1. la zone appartient-elle au même événement que le badge ?
   2. la zone est-elle active ?
   3. le badge est-il dans l'état `active` ?
   4. la date du jour est-elle dans `[valid_from, valid_to]` du badge ?
   5. existe-t-il un `zone.right` actif, pour cette zone, dont la période couvre aujourd'hui ?
   6. la personne est-elle en liste noire active pour l'événement (et éventuellement pour ce badge) ?
   7. si l'anti-passback est activé et que le sens est `entry` : le dernier scan accordé pour ce badge et cette zone est-il déjà une entrée ?
5. crée un enregistrement `accreditation.scan` avec le résultat et le motif ;
6. si le résultat est refusé, écrit également une entrée dans le journal d'audit.

### 9.3 Détails importants

- **Seul l'état `active`** ouvre l'accès. Un badge `printed` est refusé avec le motif « non remis / non activé ».
- **Le niveau d'accès** `full`, `escort` ou `restricted` est stocké dans `zone.right`, mais l'algorithme actuel vérifie uniquement l'existence d'un droit valide ; il ne bloque pas spécifiquement un niveau `restricted` ou n'exige pas d'accompagnement pour `escort`.
- **Anti-passback** : option globale (`sport_accreditation.enable_anti_passback`) ; il ne s'applique qu'aux entrées et compare le dernier scan accordé pour le même badge et la même zone.
- **Liste noire** : une entrée sans `badge_id` s'applique à tous les badges de la personne ; une entrée avec `badge_id` ne s'applique qu'à ce badge.
- **Scans refusés** : toujours conservés ; les scans accordés ne créent pas d'entrée d'audit supplémentaire (le journal des scans suffit).
- **Terminal** : le terminal est optionnel ; l'API accepte un code inconnu comme simple libellé.

---

## 10. Sécurité

### 10.1 Groupes

Groupes définis dans `security/security.xml` :

| Groupe | Périmètre synthétique |
|---|---|
| `group_accreditation_delegation` | Délégation / chef de mission ; voit les cadres sportifs dont il est membre. |
| `group_accreditation_agent` | Agent d'accréditation ; gère rosters, dossiers, documents, badges, scans. |
| `group_accreditation_controller` | Contrôleur d'accès ; consulte et scanne, ne modifie pas les dossiers. |
| `group_accreditation_provider` | Prestataire ; limité à sa société et à son personnel. |
| `group_accreditation_auditor` | Auditeur ; lecture seule. |
| `group_accreditation_manager` | Responsable ; droits complets ; hérite des groupes agent, contrôleur et auditeur. |

Le groupe responsable est également rattaché à `base.user_root` et `base.user_admin`.

### 10.2 ACL et domaines

`security/ir.access.csv` utilise le format Odoo 20 (`ir.access`) avec une opération (`r`, `w`, `c`, `u`, `d` ou combinaisons) et un **domaine** qui restreint les enregistrements visibles.

Points structurants :

- **Délégation** : les domaines filtrent par `sport_context_id.delegation_user_ids` ou par les relations équivalentes (`roster`, `dossier`, `badge`, `scan`).
- **Prestataire** : domaines basés sur `provider_id.user_ids` ; la société est en lecture/écriture mais pas en création ; le personnel et les dossiers sont limités à sa société.
- **Contrôleur** : lecture des dossiers/badges/zones, création et lecture des scans, pas de modification des dossiers.
- **Auditeur** : lecture seule sur tous les objets métier et le journal d'audit.
- **Agent / responsable** : droits CRUD sur le périmètre fonctionnel ; le journal d'audit reste en lecture seule.

Il n'y a **pas de `ir.rule` globale** : les restrictions sont portées par les domaines des lignes ACL. C'est un choix de conception Odoo 20 qui évite les règles implicites difficiles à auditer.

### 10.3 Protections Python complémentaires

Les ACL ne suffisent pas à empêcher un prestataire de modifier un champ sensible via une écriture directe. Deux garde-fous Python s'ajoutent :

- `accreditation.dossier._is_provider_only()` : un utilisateur prestataire sans groupe agent ne peut créer un dossier qu'en `pre_registered` et ne peut modifier que `document_ids`, `photo`, `notes`, `eligibility_notes`.
- `accreditation.document._is_provider_only()` : il ne peut modifier que `name`, `file`, `filename`, `expiry_date`, `notes`, `document_type_id` ; l'état de vérification reste contrôlé par l'agent.

Le journal d'audit est **immuable au niveau ORM** : `write()` et `unlink()` lèvent une `UserError`. Ce n'est pas une garantie cryptographique ou SQL absolue, mais cela protège l'usage applicatif normal.

### 10.4 API publique

L'endpoint est `auth='public'` et `csrf=False`. La sécurité repose sur une **clé API** stockée dans `ir.config_parameter` (`sport_accreditation.api_key`). Si la clé est vide ou incorrecte, la réponse est `unauthorized`.

Conséquences à connaître :

- l'endpoint doit être exposé en **HTTPS** en production ;
- la clé circule dans le corps de la requête, pas dans un en-tête signé ;
- il n'y a pas de limitation de débit ni de rotation automatique de clé dans le module ;
- le endpoint est optionnel : sans terminal externe, l'assistant Odoo suffit.

---

## 11. Tableau de bord

### 11.1 Modèle `accreditation.dashboard.card`

Ce modèle est une **vue SQL en lecture seule** :

- `_auto = False` ;
- `init()` supprime et recrée la vue `accreditation_dashboard_card` ;
- la vue contient 18 lignes : 15 indicateurs, 2 actions et 1 carte de flux ;
- chaque ligne possède un `id` stable (1 à 18), un `section`, un `card_type`, un `tone`, éventuellement un `icon`, un `target_model`, un `domain_json`, un `view_mode` ou un `action_xmlid` ;
- `action_open()` retourne soit une action XML connue, soit une action `ir.actions.act_window` construite depuis `target_model`, `view_mode` et `domain_json`.

Les compteurs sont calculés directement en SQL à chaque lecture. Il n'y a donc pas de synchronisation manuelle ni de table de cache.

### 11.2 Vue Kanban

`views/dashboard_views.xml` définit une vraie vue `<kanban>` :

- `default_group_by="section"` ;
- colonnes Dossiers, Badges, Contrôle & pilotage, Raccourcis ;
- `create`, `edit`, `delete` et `quick_create` désactivés ;
- cartes de type `metric` (bouton d'ouverture), `action` (raccourci) et `flow` (rappel du processus) ;
- le bouton `action_open` est un bouton objet standard Odoo.

### 11.3 Styles et intégration

- `static/src/scss/accreditation.scss` est le seul asset backend déclaré.
- Toutes les règles sont sous `.acc_dashboard`.
- Aucun style global Odoo, aucune surcharge de la barre de navigation ou des formulaires standards.
- Les icônes des raccourcis sont des SVG dédiés (`static/src/img/scan.svg`, `audit.svg`).
- Le menu racine a la séquence `510` et son icône est versionnée pour éviter le cache navigateur.

### 11.4 Modèle `accreditation.dashboard`

`models/dashboard.py` est un `TransientModel` de statistiques (compteurs globaux et actions d'ouverture). Il est utilisé par les tests et reste disponible pour des appels programmatiques, mais **l'action de menu du tableau de bord pointe vers `accreditation.dashboard.card`**. Les compteurs des deux modèles sont globaux : ils ne sont pas filtrés par événement.

---

## 12. Rapport de badge et QR

### 12.1 Action de rapport

`report/badge_report.xml` définit :

- un paperformat A4 portrait, marges de 8 mm, `disable_shrinking=True` ;
- une action `ir.actions.report` de type `qweb-pdf` sur `accreditation.badge` ;
- le nom de fichier `Badge - <numéro>` ;
- l'action liée au modèle badge (bouton d'impression dans la vue).

### 12.2 Template QWeb

`report/badge_template.xml` :

- boucle sur les badges ;
- enveloppe chaque badge dans un `div.article` avec les attributs Odoo standard (`data-oe-model`, `data-oe-id`, `data-oe-lang`) ;
- utilise `doc_last` pour éviter une page blanche après le dernier badge ;
- affiche l'événement, l'en-tête du modèle, la photo, l'identité, la catégorie, l'équipe, le numéro, les zones autorisées, la validité et le QR ;
- utilise `border-collapse: separate; border-spacing: 0` pour éviter les artefacts de bordures de wkhtmltopdf ;
- choisit le modèle de badge de la catégorie, sinon un modèle générique de l'événement.

### 12.3 QR code

- `qr_payload` est calculé à partir de `token` : le QR contient le **token opaque**, pas une URL publique.
- `qr_image` est calculé côté serveur avec :

```python
Report.barcode('QR', badge.qr_payload, width=256, height=256, quiet=True, barLevel='Q')
```

- L'image est produite dans un champ binaire calculé (`BinaryBytes`) puis intégrée au template via `image_data_uri`.
- Aucune dépendance à `web.base.url`, au port ou à une route publique de vérification.
- Le QR est donc scannable par un lecteur standard ; le token obtenu se saisit dans l'assistant de contrôle ou s'envoie à l'API.
- La réimpression régénère un token : les anciens QR papier ne fonctionnent plus.

### 12.4 Hypothèses et limites du rapport

- Le PDF nécessite `wkhtmltopdf` correctement configuré dans Odoo.
- Le rapport est conçu pour **un badge par page** ; le multi-badge produit plusieurs pages.
- Le champ `language` du modèle de badge existe, mais le template actuel n'applique pas de traduction automatique du contenu : les textes d'en-tête/pied sont ceux saisis dans le modèle.
- La photo du dossier est prioritaire ; si elle est absente, le template affiche un cadre « PHOTO ».
- Le token n'apparaît pas en clair dans le HTML du rapport : seul le QR l'encode.

---

## 13. API de contrôle d'accès

### 13.1 Route

```text
POST /api/accreditation/v1/check
type = jsonrpc
auth = public
csrf = false
```

Le endpoint est optionnel et destiné aux terminaux externes.

### 13.2 Paramètres

| Paramètre | Obligatoire | Rôle |
|---|---|---|
| `api_key` | Oui | Doit correspondre à `sport_accreditation.api_key`. |
| `zone_code` | Oui | Code d'une zone active. |
| `event_code` | Non | Filtre la zone par code d'événement. |
| `token` | Oui* | Token opaque du badge. |
| `badge_number` | Oui* | Numéro de badge, si le token n'est pas fourni. |
| `terminal_code` | Non | Code du terminal ; utilisé comme libellé et pour rattacher le terminal si trouvé. |
| `direction` | Non | `entry` (défaut) ou `exit`. |

\* Au moins l'un de `token` ou `badge_number` est requis.

### 13.3 Exemple de requête

```bash
curl -X POST http://localhost:8069/api/accreditation/v1/check \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "method": "call",
    "params": {
      "api_key": "VOTRE_CLE_API",
      "zone_code": "ZONE-BACK",
      "event_code": "DEMO-CNS2026",
      "terminal_code": "TERM-BACK",
      "token": "TOKEN_OPAQUE_DU_BADGE",
      "direction": "entry"
    },
    "id": 1
  }'
```

### 13.4 Réponse

En cas de succès du contrôle :

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "ok": true,
    "result": "granted",
    "reason": "",
    "scan_id": 123,
    "scanned_at": "2026-07-15 10:42:00",
    "zone": "ZONE-BACK",
    "badge_number": "BAD/2026/000001",
    "partner": "Youssef Benali"
  }
}
```

En cas de refus métier :

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "ok": false,
    "result": "denied",
    "reason": "Zone non autorisée pour ce badge",
    "scan_id": 124,
    "scanned_at": "2026-07-15 10:43:00",
    "zone": "ZONE-VIP",
    "badge_number": "BAD/2026/000001",
    "partner": "Youssef Benali"
  }
}
```

Erreurs de validation :

| `error` | Cause |
|---|---|
| `unauthorized` | Clé API absente ou incorrecte, ou clé non configurée. |
| `missing_zone` | `zone_code` absent. |
| `missing_badge` | Ni `token` ni `badge_number`. |
| `zone_not_found` | Aucune zone active ne correspond. |

Remarques :

- un badge inconnu n'est pas une erreur de validation : la réponse est `denied` avec un motif ;
- `event_code` filtre la recherche de zone ; si plusieurs événements utilisent le même code de zone et que `event_code` est omis, la première zone trouvée est utilisée ;
- un `terminal_code` inconnu est accepté comme libellé ; aucun terminal n'est rattaché ;
- le scan est créé avec `sudo()`, puis journalisé comme les scans Odoo.

### 13.5 Absence de page publique de vérification

Le module n'expose pas de page publique « vérifier un badge ». Le QR contient uniquement le token opaque ; la vérification passe par l'assistant Odoo ou par l'API protégée par clé. C'est un choix de sécurité et de simplicité : le badge papier ne révèle pas d'URL de vérification.

---

## 14. Hooks, icône et mises à jour

### 14.1 `post_init_hook`

À l'installation :

1. `refresh_module_icon(env)` ;
2. si `module.demo` est vrai, `seed_demo_data(env)`.

### 14.2 Icône et cache navigateur

Odoo sert les fichiers statiques avec un cache navigateur de 7 jours. Pour que le remplacement de l'icône soit visible sans vider le cache :

- `hooks.py` définit `ICON_URL = '/sport_accreditation/static/description/icon.png?v=1.2.2'` ;
- `refresh_module_icon(env)` écrit cette URL dans `ir.module.module.icon` et force la reconstruction de l'attachment `web_icon_data` du menu racine ;
- `models/ir_module.py` réapplique l'URL après `update_list()` ;
- `data/icon_refresh.xml` appelle `refresh_sport_accreditation_icon` à chaque chargement/mise à jour du module ;
- `migrations/1.2.2/post-migrate.py` fournit une sécurité supplémentaire lors du passage à 1.2.2 ;
- `_get_icon_image()` retire la query string avant de lire le fichier pour que `icon_image` reste fonctionnel.

Le fichier `static/description/icon.png` n'est pas modifié par ce mécanisme : seul le cache/URL est géré.

### 14.3 Séquences, cron et paramètres

- `accreditation.dossier` : préfixe `DOS/<année>/`, padding 5.
- `accreditation.badge` : préfixe `BAD/<année>/`, padding 6.
- Cron quotidien : `model._cron_expire_badges()`.
- Paramètres :
  - `sport_accreditation.default_event_id` ;
  - `sport_accreditation.enable_anti_passback` ;
  - `sport_accreditation.api_key` ;
  - `sport_accreditation.retention_days` (valeur par défaut 30).

> État actuel : `default_event_id` et `retention_days` sont stockés et exposés dans les paramètres, mais ne sont pas encore consommés par des domaines de vues ou un cron de purge. L'anti-passback et la clé API sont, eux, utilisés par le code de contrôle.

---

## 15. Données de démonstration et frontière avec les autres modules

### 15.1 Principe

`demo/demo.xml` est minimal. Le jeu réaliste est créé par `demo/seed.py` via `post_init_hook`, uniquement si le drapeau démo du module est actif. Le seed exécute les **vraies méthodes métier** (confirmation de rosters, validation de documents, approbation, scans, remplacement) afin de garantir un état cohérent.

Le seed est idempotent au niveau global : si un événement dont le code commence par `DEMO-CNS` existe déjà, il s'arrête immédiatement. Il ne répare pas un jeu partiellement présent.

### 15.2 Contenu créé

Le seed actuel crée notamment :

- un événement **Championnats Nationaux d'Été `<année>`** (`DEMO-CNS<année>`) avec des dates relatives à l'installation ;
- 1 site, 6 zones, 4 terminaux ;
- 4 types de documents, 5 catégories, des règles d'accès, 6 modèles de badge ;
- 3 quotas et 3 cadres sportifs ;
- 15 dossiers, 9 badges, 2 prestataires et 8 scans ;
- des personnes et avatars générés avec Pillow (initiales et couleurs de catégorie) ;
- des utilisateurs de démonstration.

Scénarios couverts :

- football : liste provisoire puis finale, sélectionnés, suppléant, non retenu ;
- délégation officielle : staff, VIP, presse ;
- handball : liste provisoire sans confirmation finale ;
- remplacement : ancien badge révoqué, nouveau dossier incomplet puis complété/approuvé ;
- prestataire : société, personnel, dossier et badge ;
- contrôles : accès autorisé, zone interdite, badge non remis, badge révoqué ;
- liste noire active.

### 15.3 Comptes de démonstration

Mot de passe commun : **`Accreditation2026!`**

| Identifiant | Rôle |
|---|---|
| `acc.demo.manager` | Responsable d'accréditation |
| `acc.demo.agent` | Agent d'accréditation |
| `acc.demo.controle` | Contrôleur d'accès |
| `acc.demo.delegation` | Délégation / chef de mission |
| `acc.demo.prestataire` | Prestataire (`Sécurité Pro Événement`) |
| `acc.demo.auditeur` | Auditeur (lecture seule) |

Le prestataire `Saveurs & Events — Traiteur officiel` n'a volontairement aucun utilisateur rattaché, afin d'illustrer l'isolation par société.

### 15.4 Frontière d'intégration

| Donnée simulée | Modèle local | Remplacement futur |
|---|---|---|
| Cadre sportif, équipe, compétition, sport, discipline | `accreditation.sport_context` | Données d'Inscription Sportive ; conserver les champs `external_id`, `source`. |
| Quotas provisoire/final/réserve | `accreditation.quota` | Données d'Inscription Sportive ; conserver `external_id`. |
| Identité des personnes | `res.partner` + champs d'identité | Référentiel RH / inscriptions ; `res.partner` reste le pivot. |
| Personnel prestataire | `accreditation.provider.person` | Référentiel RH / prestataires ; conserver la relation société/personne. |
| Scans et terminaux | `accreditation.scan` / `accreditation.terminal` | Intégration matérielle ou API ; le contrat de scan reste `process_scan`. |

Le module ne dépend d'aucun module partagé de type « core » et n'ajoute pas de dépendance à `mgsi_test`.

### 15.5 Ajout des données de démo à une base existante

Le seed n'est pas rejoué automatiquement sur une base déjà installée sans démo. La procédure supportée est le shell Odoo :

```python
from odoo.addons.sport_accreditation.demo.seed import seed_demo_data

seed_demo_data(env)
env.cr.commit()
```

À exécuter uniquement sur une base de test/démonstration.

---

## 16. Tests automatisés

Les tests se trouvent dans `tests/test_accreditation.py` (7 méthodes, tag `post_install`, `-at_install`).

| Test | Couverture |
|---|---|
| `test_01_provisional_final_quota_and_reserve` | Roster provisoire, pré-dossiers sans badge, blocage d'approbation, liste finale, quota, suppléant sans badge, badge à l'approbation. |
| `test_02_promote_reserve_after_withdrawal` | Retrait d'un sélectionné, révocation, promotion d'un suppléant, quota final. |
| `test_03_scan_lifecycle_blacklist_and_antipassback` | Badge non remis, remise, zone autorisée/interdite, liste noire, anti-passback, réimpression/token, suspension/levée, révocation. |
| `test_04_badge_expiry_and_cron` | Refus hors validité, expiration, cron. |
| `test_05_replacement_and_single_active_badge` | Remplacement avec auto-approbation, remplacement nécessitant instruction, liens ancien/nouveau badge, unicité du badge actif. |
| `test_06_security_roles_and_record_permissions` | Délégation, prestataire (dépôt de pièce sans validation/approbation), auditeur, contrôleur. |
| `test_07_report_and_dashboard` | Rendu HTML du rapport, présence du wrapper `article`, absence du token en clair, QR PNG/data URI, tableau de bord. |

Les tests utilisent une base dédiée et ne nécessitent pas `--with-demo`. Ils créent leurs propres données.

Commande type :

```powershell
& 'C:\odoo\venv\Scripts\python.exe' 'C:\odoo\odoo-bin' `
  -c 'C:\odoo\odoo.conf' -d ma_base_test -i sport_accreditation `
  --test-enable --test-tags /sport_accreditation `
  --stop-after-init --http-port=8079
```

L'API JSON-RPC n'est pas couverte par un test automatisé dans l'état actuel ; elle doit être vérifiée manuellement ou via un test d'intégration séparé.

---

## 17. Points d'attention et limites connues

Ces points sont des choix ou des limites de l'état actuel, utiles à connaître avant une revue ou une évolution :

1. **Compteurs globaux** : le tableau de bord et `accreditation.dashboard` comptent tous les événements ; il n'y a pas de filtre par événement dans la vue SQL.
2. **Niveaux d'accès non appliqués** : `full`, `escort` et `restricted` sont enregistrés, mais le contrôle vérifie seulement l'existence d'un droit de zone valide.
3. **Rétention non implémentée** : `retention_days` est un paramètre stocké ; aucun cron de purge des scans/audits n'existe encore.
4. **Événement par défaut non appliqué** : `default_event_id` est stocké, mais les vues ne l'utilisent pas encore comme domaine automatique.
5. **API sans rate limiting** : la clé API protège l'accès, mais il n'y a ni quota, ni signature, ni rotation automatique ; utiliser HTTPS et un reverse proxy en production.
6. **Pas de page publique de vérification** : le token est opaque et le contrôle passe par Odoo ou l'API.
7. **Pas d'intégration matérielle** : imprimantes de badges, lecteurs QR fixes et tourniquets ne sont pas pilotés ; les scans sont saisis ou envoyés à l'API.
8. **Un seul badge actif par personne et par événement** : le modèle ne gère pas plusieurs badges simultanés pour une même personne.
9. **États `to_print` et `issued`** : présents dans le modèle et les vues, mais aucune action standard ne les positionne automatiquement ; le flux courant est `draft → printed → active`.
10. **Langue du modèle de badge** : le champ existe, mais le template QWeb n'applique pas de traduction automatique.
11. **Seed de démonstration** : idempotence globale par code d'événement ; un seed partiel n'est pas réparé automatiquement.
12. **Audit immuable au niveau ORM** : `write`/`unlink` sont bloqués, mais une modification SQL directe reste techniquement possible.

---

## 18. Glossaire

| Terme | Définition |
|---|---|
| **Roster** | Liste nominative provisoire ou finale rattachée à un cadre sportif. |
| **Cadre sportif** | Équipe/délégation, compétition, sport et discipline ; données simulées d'Inscription Sportive. |
| **Dossier** | Objet qui porte les pièces, la photo, l'éligibilité et la décision d'accréditation d'une personne. |
| **Badge** | Objet nominatif imprimable, avec token, QR et droits de zone. |
| **Token** | Chaîne aléatoire opaque encodée dans le QR ; elle identifie le badge au contrôle. |
| **Droit de zone** | Autorisation d'un badge sur une zone, avec période et niveau d'accès. |
| **Scan** | Tentative de contrôle, accordée ou refusée, toujours journalisée. |
| **Anti-passback** | Règle optionnelle empêchant deux entrées successives dans la même zone sans sortie. |
| **Liste noire** | Blocage d'accès pour une personne, un événement et éventuellement un badge. |
| **Prestataire** | Société externe et son personnel, avec un périmètre de données restreint. |
| **Mock** | Donnée simulée localement pour rendre le module autonome en démonstration. |

---

## 19. Fichiers de référence rapide

| Fichier | À lire pour comprendre… |
|---|---|
| `models/roster.py` | Création des pré-dossiers, quotas, confirmation finale, promotion, remplacement. |
| `models/dossier.py` | Règles d'approbation, génération du badge, cycle du dossier. |
| `models/badge.py` | Token, QR, cycle de vie, décision d'accès, cron d'expiration. |
| `models/access.py` | `process_scan`, journal des scans, liste noire. |
| `wizard/scan_wizard.py` | Écran de contrôle Odoo. |
| `wizard/replace_wizard.py` | Remplacement sur liste finale. |
| `controllers/api.py` | Contrat JSON-RPC et validation de la clé API. |
| `models/dashboard_card.py` | Vue SQL et logique des cartes du tableau de bord. |
| `views/dashboard_views.xml` | Structure Kanban et actions des cartes. |
| `report/badge_template.xml` | Rendu du badge et intégration du QR. |
| `demo/seed.py` | Contenu exact du jeu de démonstration. |
| `security/ir.access.csv` | Périmètres réels par groupe. |
| `tests/test_accreditation.py` | Comportements garantis par les tests. |

---

*Document technique maintenu avec le module. Pour l'installation, les commandes GitHub et les comptes de démonstration, voir le [`README.md`](../README.md).*
