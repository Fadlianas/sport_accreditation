# Système d'Accréditation (`sport_accreditation`)

Module Odoo 20 de gestion de l'accréditation d'un événement sportif : roster nominatif (liste provisoire puis liste finale), dossiers d'accréditation, badges, droits de zone, contrôle d'accès, prestataires, audit et reporting.

Le module est autonome : les données fournies normalement par les autres briques du projet (Inscription Sportive, RH & Volontaires, etc.) sont **simulées dans le module** pour la démonstration. Elles sont isolées afin de pouvoir être remplacées ultérieurement par les données réelles, sans changer les objets métier de l'accréditation. `res.partner` reste le point d'ancrage de l'identité des personnes.

> **Documentation :** voir [`docs/README.md`](docs/README.md) pour l'index complet, et [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) pour l'architecture, le modèle de données, les API, les données mockées et les choix d'implémentation.

---

## Périmètre fonctionnel

- **Événements d'accréditation** : dates, période de validité des badges, langues, paramètres et référentiels associés.
- **Sites, zones et terminaux** : arborescence de zones, règles d'accès par catégorie, terminaux de contrôle.
- **Catégories d'accréditation** : documents obligatoires, photo obligatoire, zones par défaut, modèle de badge, couleur.
- **Cadres sportifs et quotas** : équipe, compétition, sport, discipline, délégation et quotas `provisional_max`, `final_max`, `reserve_max` configurables.
- **Roster provisoire** : confirmation de la liste provisoire → création/réutilisation des **pré-dossiers**, sans aucun badge.
- **Roster final** : confirmation de la liste finale → badges générés uniquement pour les personnes **sélectionnées et approuvées** ; les suppléants restent sans badge jusqu'à leur promotion.
- **Dossiers d'accréditation** : pièces justificatives, photo, vérification d'identité, éligibilité, décision d'approbation/refus, blocage d'approbation motivé.
- **Badges** : cycle de vie complet, QR opaque, droits de zone, impression, remise, suspension/levée, révocation, expiration, réimpression et remplacement.
- **Contrôle d'accès** : assistant de scan, journal des scans, décisions accordées/refusées motivées, liste noire, anti-passback optionnel.
- **Prestataires** : sociétés prestataires, personnel rattaché, dossiers et badges, accès restreint à leur propre périmètre.
- **Audit** : journal des actions sensibles (génération, impression, remise, suspension, révocation, remplacement, scans, etc.).
- **Tableau de bord** : vue Kanban compacte, organisée en colonnes Dossiers / Badges / Contrôle & pilotage / Raccourcis ; indicateurs cliquables et accès direct au contrôle d'accès et au journal d'audit.
- **Paramètres** : événement par défaut, anti-passback, clé API, durée de conservation.
- **API optionnelle** : endpoint de contrôle pour terminaux externes.

---

## Récupérer le module depuis GitHub

Dépôt public : [github.com/fadlianas/sport_accreditation](https://github.com/fadlianas/sport_accreditation)

### Option 1 – Cloner avec Git

Placer le module dans le dossier d'addons personnalisé de votre Odoo, sous le nom exact `sport_accreditation` :

```bash
git clone https://github.com/fadlianas/sport_accreditation.git <chemin_addons>/sport_accreditation
```

Exemple sous Windows (PowerShell) :

```powershell
git clone https://github.com/fadlianas/sport_accreditation.git C:\odoo\custom_addons\sport_accreditation
```

### Option 2 – Télécharger l'archive ZIP

Depuis GitHub : **Code → Download ZIP**, puis extraire l'archive dans `<chemin_addons>` et renommer le dossier extrait en `sport_accreditation`.

> Le nom du dossier doit être `sport_accreditation` : c'est le nom technique du module attendu par Odoo.

---

## Prérequis et installation

- **Odoo** : 20.0
- **Version du module** : 1.2.2 (branche `main`, tag `v1.2.2`)
- **Dépendances** : `base`, `web` (déjà présents dans Odoo). Le module n'installe pas `mail` et n'ajoute donc pas l'application Discuss.
- **Dossier d'addons** : le dossier parent de `sport_accreditation` doit être déclaré dans `addons_path` (ne pas pointer directement sur le dossier du module).

Exemple de configuration dans `odoo.conf` :

```ini
[options]
addons_path = C:\odoo\addons,C:\odoo\custom_addons
```

Sous Linux/macOS, adapter les chemins (`/opt/odoo/addons,/opt/odoo/custom_addons`). Redémarrer Odoo après toute modification de `addons_path`.

### Installation depuis l'interface

1. Mettre à jour la liste des applications.
2. Rechercher **Système d'Accréditation**.
3. Installer le module.

> Pour obtenir le jeu de données de démonstration, le plus simple est d'utiliser une **nouvelle base dédiée** avec la commande `--with-demo` ci-dessous (voir aussi la section « Données de démonstration »).

### Installation en ligne de commande

Remplacer `C:\odoo\...` (ou `./...` sous Linux/macOS) par les chemins de votre installation, et `ma_base` par le nom de votre base. Odoo crée la base si elle n'existe pas encore (l'utilisateur PostgreSQL doit disposer du droit de création).

Sans données de démonstration (comportement par défaut en Odoo 20) :

```powershell
# Windows (PowerShell)
& 'C:\odoo\venv\Scripts\python.exe' 'C:\odoo\odoo-bin' `
  -c 'C:\odoo\odoo.conf' -d ma_base -i sport_accreditation `
  --stop-after-init
```

```bash
# Linux/macOS
./venv/bin/python ./odoo-bin -c ./odoo.conf -d ma_base -i sport_accreditation --stop-after-init
```

Avec les données de démonstration, sur une **nouvelle base dédiée** (`ma_base_demo`) :

```powershell
# Windows (PowerShell)
& 'C:\odoo\venv\Scripts\python.exe' 'C:\odoo\odoo-bin' `
  -c 'C:\odoo\odoo.conf' -d ma_base_demo -i sport_accreditation `
  --with-demo --stop-after-init
```

```bash
# Linux/macOS
./venv/bin/python ./odoo-bin -c ./odoo.conf -d ma_base_demo -i sport_accreditation --with-demo --stop-after-init
```

> En Odoo 20, les données de démonstration ne sont pas installées par défaut. Le fichier `demo/demo.xml` est volontairement minimal ; le jeu de démonstration réaliste est généré par le `post_init_hook` (`hooks.py` → `demo/seed.py`) uniquement lorsque le drapeau démo du module est actif.
>
> `--with-demo` s'applique à une nouvelle base (ou à une installation initiale). Sur une base existante créée sans démo, il ne transforme pas la base : utiliser une base de démonstration dédiée, ou suivre la procédure « Ajouter les données de démo à une base existante » ci-dessous.

---

## Données de démonstration

### Base de démonstration dédiée (recommandé)

1. Lancer l'installation avec `--with-demo` sur un **nouveau nom de base** (par exemple `ma_base_demo`) comme indiqué ci-dessus.
2. Démarrer Odoo et ouvrir cette base (par exemple `http://localhost:8069/web/login?db=ma_base_demo`).
3. Se connecter avec l'un des comptes de démonstration ci-dessous.

Le module crée automatiquement :

- un événement dynamique **Championnats Nationaux d'Été `<année>`** (code `DEMO-CNS<année>`), avec des dates relatives à la date d'installation ;
- un site, 6 zones, 4 terminaux, 4 types de documents, 5 catégories, des règles d'accès, des modèles de badge, 3 quotas et 3 cadres sportifs ;
- des partenaires et dossiers couvrant les cas principaux :
  - football : liste provisoire puis finale avec sélectionnés, suppléant et retiré ;
  - délégation : personnel, VIP, presse ;
  - handball : flux provisoire sans confirmation finale ;
  - remplacement : ancien badge révoqué, nouveau dossier incomplet, puis complété/approuvé ;
  - prestataires et scans accordés/refusés.

### Ajouter les données de démo à une base existante

Si le module est déjà installé sur une base sans démo, le chargement automatique ne se déclenche pas. Sur une base de **test ou de démonstration uniquement**, lancer Odoo en mode shell :

```powershell
# Windows (PowerShell)
& 'C:\odoo\venv\Scripts\python.exe' 'C:\odoo\odoo-bin' shell `
  -c 'C:\odoo\odoo.conf' -d ma_base
```

```bash
# Linux/macOS
./venv/bin/python ./odoo-bin shell -c ./odoo.conf -d ma_base
```

Puis, dans la console Python Odoo :

```python
from odoo.addons.sport_accreditation.demo.seed import seed_demo_data

seed_demo_data(env)
env.cr.commit()
```

Le script est idempotent : si un événement de démonstration `DEMO-CNS...` existe déjà, il ne recrée rien. Recharger Odoo et se connecter avec l'un des comptes de démonstration ci-dessous.

### Comptes de démonstration

Mot de passe commun : **`Accreditation2026!`**

| Identifiant | Rôle |
|---|---|
| `acc.demo.manager` | Responsable d'accréditation |
| `acc.demo.agent` | Agent d'accréditation |
| `acc.demo.controle` | Contrôleur d'accès |
| `acc.demo.delegation` | Délégation / chef de mission |
| `acc.demo.prestataire` | Prestataire (`Sécurité Pro Événement`) |
| `acc.demo.auditeur` | Auditeur (lecture seule) |

> Le prestataire de démonstration `Saveurs & Events — Traiteur officiel` n'a volontairement aucun utilisateur rattaché afin d'illustrer l'isolation par société.

---

## Rôles et sécurité

Les groupes sont définis dans `security/security.xml` et les permissions dans `security/ir.access.csv` au format Odoo 20 (`ir.access`). Les restrictions par groupe sont portées directement par le **domaine** de la ligne de permission du groupe concerné ; il n'y a pas de lignes `rule_*` globales.

- **Délégation / chef de mission** : accède aux rostres, dossiers, badges et scans de ses cadres sportifs uniquement (`delegation_user_ids`).
- **Agent d'accréditation** : gère les dossiers, documents, badges et scans.
- **Contrôleur d'accès** : consulte les badges/dossiers nécessaires et effectue les scans ; ne modifie pas les dossiers.
- **Prestataire** : ne voit que sa société, son personnel, ses dossiers, documents, badges et scans. Il peut créer un pré-dossier pour son personnel et déposer des pièces, mais **ne peut pas valider un document ni approuver un dossier** (champs sensibles protégés dans `dossier.py` et `document.py`).
- **Auditeur** : lecture seule, y compris sur le journal d'audit.
- **Responsable d'accréditation** : droits complets sur le module.

---

## Cycle métier principal

### 1. Roster provisoire

1. Créer un roster de type `provisional` rattaché à un cadre sportif.
2. Ajouter les lignes (personne, catégorie, état : pré-inscrit, sélectionné, suppléant, retiré…).
3. Confirmer la liste provisoire (`action_confirm_provisional`).
4. Le système crée ou réutilise un **pré-dossier** par personne. **Aucun badge n'est créé.**

### 2. Instruction du dossier

- Dépôt et validation des pièces obligatoires.
- Photo (selon la catégorie), vérification d'identité, éligibilité.
- Passage en état prêt puis approbation ou refus.
- L'approbation reste bloquée tant que les prérequis obligatoires ne sont pas satisfaits (`approval_block_reason`).

### 3. Roster final

1. Créer un roster `final` avec les personnes retenues, suppléants et retirés.
2. Confirmer la liste finale (`action_confirm_final`).
3. Les dossiers existants sont réutilisés ; un retiré/non retenu voit son dossier annulé.
4. Les badges sont générés **uniquement pour les lignes sélectionnées dont le dossier est approuvé**.
5. Un sélectionné encore non approuvé reçoit son badge plus tard, lors de l'approbation de son dossier.
6. Un **suppléant** reste sans badge. Il ne peut être promu (`action_promote`) que si le quota final et la place libérée le permettent ; la promotion d'un suppléant déjà approuvé génère son badge.
7. Un retrait (`action_withdraw`) révoque le badge actif et libère la place.

### 4. Remplacement sur liste finale

L'assistant `accreditation.replace.wizard` :

- incrémente la version du roster ;
- retire/remplace l'ancienne ligne et **révoque l'ancien badge** ;
- crée une nouvelle ligne et un nouveau dossier (réutilisé si la personne avait déjà un dossier dans l'événement) ;
- rattache le nouveau badge à l'ancien (`replaces_badge_id` / `replaced_by_badge_id`) ;
- approuve et génère automatiquement le nouveau badge **uniquement si** photo, documents et autres prérequis sont satisfaits ; sinon le dossier reste à instruire.

### 5. Cycle de vie du badge

États principaux : `draft` → `to_print`/`printed` → `issued`/`active` → `suspended` → `revoked`/`expired`/`replaced`.

- **Une seule badge active par personne et par événement** (états actifs : brouillon, à imprimer, imprimé, remis, actif, suspendu).
- L'impression marque le badge comme imprimé ; la remise (`action_hand_over`) l'active.
- Le QR contient un **token opaque** et est généré comme image PNG intégrée au rapport (aucune URL externe requise) ; sa valeur peut être scannée par un lecteur QR puis saisie dans l'assistant de scan ou transmise à l'API. Le badge n'ouvre l'accès qu'en état `active`, dans sa période de validité, avec un droit de zone valide, sans liste noire active.
- **Réimpression** : génère un nouveau token et invalide immédiatement l'ancien.
- **Suspension / levée** : un badge suspendu refuse l'accès ; la levée le réactive.
- **Révocation** : définitive, motif conservé dans le journal et l'audit.
- **Expiration** : un cron quotidien passe les badges actifs expirés en `expired`.

### 6. Contrôle d'accès

Le contrôle est assuré par l'assistant de scan (`accreditation.scan.wizard`) ou par `accreditation.scan.process_scan`.

Contrôles effectués :

- badge inconnu / token invalide ;
- badge non imprimé, non remis, suspendu, révoqué, expiré, remplacé ;
- période de validité du badge et du droit de zone ;
- zone autorisée par le droit de zone du badge ;
- personne en liste noire active pour l'événement et la période ;
- anti-passback optionnel : refuse une nouvelle **entrée** dans la même zone sans **sortie** enregistrée depuis le dernier scan accordé.

Chaque tentative (accordée ou refusée) crée un enregistrement `accreditation.scan` avec motif et opérateur.

---

## Paramètres et API externe

Les paramètres sont accessibles dans **Paramètres → Accréditation** (vue `views/settings_views.xml`) ou via `ir.config_parameter` :

| Clé technique | Rôle |
|---|---|
| `sport_accreditation.default_event_id` | Événement présélectionné |
| `sport_accreditation.enable_anti_passback` | Active l'anti-passback |
| `sport_accreditation.api_key` | Clé API des terminaux externes |
| `sport_accreditation.retention_days` | Durée de conservation (jours) |

### Endpoint optionnel de contrôle

`POST /api/accreditation/v1/check` — type `jsonrpc`, accès public protégé par la clé API.

Exemple d'appel (JSON-RPC 2.0) :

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
      "terminal_code": "TERM-01",
      "token": "TOKEN_OPAQUE_DU_BADGE",
      "direction": "entry"
    },
    "id": 1
  }'
```

Paramètres utiles :

- `api_key` (obligatoire, doit correspondre au paramètre) ;
- `zone_code` (obligatoire), `event_code` (optionnel, filtre la zone) ;
- `token` ou `badge_number` (au moins l'un des deux) ;
- `terminal_code` (optionnel), `direction` : `entry` (défaut) ou `exit`.

La réponse contient `ok`, `result` (`granted`/`denied`), `reason`, `scan_id`, `scanned_at`, `zone`, `badge_number`, `partner`. Si la clé API est absente ou invalide : `ok: false`, `error: "unauthorized"`.

> L'endpoint est volontairement optionnel : le module fonctionne entièrement sans terminal externe. Les scans effectués via l'API sont journalisés comme ceux de l'assistant Odoo.

---

## Impression des badges et hypothèses de contrôle

- Le rapport QWeb `report/badge_template.xml` produit un badge HTML/PDF (une page par badge) avec photo, identité, catégorie, événement, numéro de badge, zones autorisées, validité et **QR code PNG intégré** encodant le token opaque (`qr_payload`). Le QR est autonome : il est généré côté serveur et embarqué en data URI, sans dépendre de l'URL ou du port du serveur Odoo.
- L'impression PDF nécessite `wkhtmltopdf` correctement configuré dans Odoo.
- Le module gère le cycle **édition → impression → remise → activation → contrôle → suspension/révocation/réimpression** au niveau logiciel.
- L'intégration matérielle (imprimantes de badges, lecteurs QR fixes, tourniquets) n'est pas incluse : les scans peuvent être saisis via l'assistant Odoo ou envoyés à l'API externe.
- La réimpression invalide l'ancien token ; les badges papier déjà distribués avec l'ancien QR sont donc refusés.

---

## Données mockées et frontière avec les autres modules

- **Inscription Sportive** : dans le module, les cadres sportifs (`accreditation.sport_context`), quotas et champs de contexte (équipe, compétition, sport, discipline, engagement) sont saisis/mockés localement. L'accréditation ne gère ni les inscriptions, ni les compétitions elles-mêmes.
- **RH & Volontaires / autres briques** : les personnes sont des `res.partner` ; les informations de personnel prestataire sont portées par `accreditation.provider.person` et les données de démonstration sont générées localement.
- Le module ne dépend d'aucun module partagé de type « core » et n'ajoute pas de dépendance à `mgsi_test` ou à un autre module métier.
- Les contrats d'interface à remplacer plus tard sont isolés dans les modèles `sport_context` / `quota` et les données de démonstration (`demo/seed.py`) ; le reste du module ne présuppose pas la provenance des données.

---

## Interface, icône et intégration Odoo (v1.2.0)

- **Aucune modification globale d'Odoo** : le thème, la barre de navigation, les feuilles de formulaire et les listes Odoo restent ceux d'origine. Les styles du module sont tous portés par `.acc_dashboard` et ne s'appliquent qu'au tableau de bord.
- **Tableau de bord Kanban** : vraie vue `<kanban>` Odoo, groupée par section, avec cartes compactes inspirées des interfaces de travail minimalistes (fond neutre, filets fins, chiffres en monospace, accents rares). Les icônes des raccourcis sont des SVG dédiés au module, pas des icônes Odoo génériques. Les 15 indicateurs et les 2 actions sont cliquables ; le flux d'accréditation est rappelé dans une carte dédiée.
- **Icône** : `static/description/icon.png` reste l'icône fournie par le projet, inchangée. Pour éviter le cache navigateur de 7 jours sur les fichiers statiques, l'URL de l'icône de l'application est versionnée (`.../icon.png?v=1.2.2`) et l'icône du menu racine est reconstruite depuis le fichier. L'URL versionnée est réappliquée après chaque `update_list()` et lors des mises à jour du module. Si l'icône est remplacée plus tard, incrémenter le suffixe de version dans `hooks.py`, puis mettre à jour le module.
- **Pas de dépendance à `mail`** : le module n'installe ni Discuss ni le chatter. Le journal d'audit métier reste disponible et consultable depuis le tableau de bord et le menu Reporting & audit. La base `main` retrouve donc la liste d'applications antérieure au module, avec Apps comme écran d'accueil.

### Correctif 1.2.2 (icône et cache navigateur)

- **URL de l'icône versionnée conservée après mise à jour** : `update_list()` réinitialisait `ir.module.module.icon` avec le chemin statique sans suffixe, ce qui réaffichait l'ancienne icône mise en cache par le navigateur pendant 7 jours. L'URL versionnée (`?v=1.2.2`) est maintenant réappliquée après chaque mise à jour de la liste des applications et par la migration 1.2.2.
- **Icône du menu racine rafraîchie** : `refresh_module_icon()` force également la reconstruction de l'attachment `web_icon_data` du menu Accréditation à partir de `static/description/icon.png`.
- **Fichier icône inchangé** : `static/description/icon.png` reste le logo fourni par le projet ; seul le mécanisme de cache/version est corrigé.

### Correctif 1.2.1 (rapport de badge)

- **Texte du badge propre** : le rapport utilise le conteneur `article` standard d'Odoo ; wkhtmltopdf conserve ainsi l'encodage UTF-8 (accents et tirets cadratins corrects) au lieu d'afficher des caractères illisibles.
- **QR code réellement présent et scannable** : le QR est généré côté serveur (`accreditation.badge.qr_image`) et intégré au rapport en PNG/data URI. Il encode le token opaque du badge et se vérifie avec l'assistant de contrôle d'accès ou l'API.
- **PDF plus propre** : une seule page par badge (suppression de la page blanche finale) et styles de tableau neutralisés pour éviter les bordures parasites.

---

## Tests automatisés

Les tests sont dans `tests/test_accreditation.py` (7 tests) :

1. flux provisoire → final → quotas → suppléant sans badge / badge à l'approbation ;
2. promotion d'un suppléant après retrait et révocation ;
3. cycle de scan : brouillon, remise, zone autorisée/interdite, liste noire, anti-passback, réimpression, suspension/levée, révocation ;
4. expiration et cron ;
5. remplacement sur liste finale (auto-approbation et dossier à instruire), unicité du badge actif ;
6. sécurité par rôles : délégation, prestataire (dont dépôt de pièce et refus de validation/approbation), auditeur, contrôleur ;
7. rendu HTML du rapport de badge et tableau de bord.

Exécution sur une base de test dédiée (remplacer les chemins et `ma_base_test` par les vôtres) :

```powershell
# Windows (PowerShell)
& 'C:\odoo\venv\Scripts\python.exe' 'C:\odoo\odoo-bin' `
  -c 'C:\odoo\odoo.conf' -d ma_base_test -i sport_accreditation `
  --test-enable --test-tags /sport_accreditation `
  --stop-after-init --http-port=8079
```

```bash
# Linux/macOS
./venv/bin/python ./odoo-bin -c ./odoo.conf -d ma_base_test -i sport_accreditation \
  --test-enable --test-tags /sport_accreditation \
  --stop-after-init --http-port=8079
```

> Utiliser une base de test dédiée et vierge : les tests créent et modifient des données métier. Sans `--with-demo`, la base est installée sans données de démonstration (comportement par défaut en Odoo 20).

---

## Points v1.2 à confirmer / différés

Ces points restent volontairement ouverts pour validation avec l'encadrant :

- modalités précises de gestion des **prestataires** (périmètre exact, circuit de validation, sous-traitants) ;
- choix définitif **un badge par personne** vs plusieurs badges par personne ;
- niveau d'intégration **impression / contrôle matériel** ;
- contraintes de **déploiement et de montée en charge** ;
- critères d'**évaluation** et indicateurs attendus ;
- signification fonctionnelle précise de « **Langue écrite** » (langue du badge / des documents / des notifications).

---

## Structure du module

```
sport_accreditation/
├── __manifest__.py
├── hooks.py                 # post_init_hook (démo si drapeau démo actif)
├── controllers/api.py       # endpoint optionnel /api/accreditation/v1/check
├── data/                    # séquences, paramètres, cron
├── demo/                    # demo.xml minimal + seed.py (jeu réaliste)
├── models/                  # événement, référentiels, roster, dossiers, badges, accès, prestataires, audit, dashboard Kanban, settings
├── migrations/              # rafraîchissement de l'icône et de son URL versionnée
├── report/                  # rapport QWeb badge/QR
├── security/                # groupes + ir.access Odoo 20
├── static/description/      # icône du module
├── static/src/img/          # icônes SVG propres au tableau de bord
├── static/src/scss/         # styles strictement limités à .acc_dashboard
├── tests/                   # tests automatisés
├── views/                   # vues, menus, assistants, paramètres
└── wizard/                  # assistant de scan + remplacement
```

---

## Auteur et licence

Projet ERP — Groupe 3. Licence **LGPL-3** (voir le manifeste du module).
