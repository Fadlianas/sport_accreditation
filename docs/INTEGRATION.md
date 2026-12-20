# Intégration et remplacement des données mockées — `sport_accreditation`

> **Version :** 1.2.2 — **Odoo 20**
>
> Ce document décrit la frontière entre le module et les autres briques du projet, les champs disponibles pour l'intégration et la démarche recommandée pour remplacer les données simulées par les données réelles. Pour l'architecture interne, voir [`ARCHITECTURE.md`](ARCHITECTURE.md). Pour l'API de contrôle, voir [`API.md`](API.md).

---

## 1. Objectif

Le module `sport_accreditation` est volontairement autonome : il ne dépend ni d'Inscription Sportive, ni de RH & Volontaires, ni d'un module « core » partagé. Les données qui viendraient normalement de ces briques sont simulées localement afin de pouvoir démontrer et tester l'accréditation de bout en bout.

L'intégration future doit permettre de :

- remplacer les données simulées **sans casser** les objets métier de l'accréditation ;
- conserver les règles de quotas, de dossiers, de badges et de contrôle d'accès ;
- éviter de dupliquer les personnes et les référentiels ;
- garder le module installable seul pour les démonstrations et les tests.

---

## 2. Principe d'architecture recommandé

La stabilité du module d'accréditation est un objectif. L'intégration doit donc être réalisée de préférence dans un **module connecteur séparé**, qui :

1. dépend du module externe concerné et de `sport_accreditation` ;
2. lit ou reçoit les données d'inscription, de RH, de prestataires ou de compétition ;
3. crée ou met à jour les objets d'accréditation via l'ORM Odoo ou les méthodes d'action ;
4. ne modifie pas le code du module d'accréditation, sauf pour des évolutions génériques validées ;
5. reste testable indépendamment.

Cette séparation évite de recréer une dépendance forte entre `sport_accreditation` et les autres modules du projet.

### 2.1 Responsabilités

| Domaine | Source de vérité cible | Rôle de `sport_accreditation` |
|---|---|---|
| Personnes | `res.partner` / référentiel RH ou inscriptions | Consomme le partenaire, stocke les dossiers et badges. |
| Cadres sportifs, équipes, compétitions | Inscription Sportive | Stocke une copie ou une référence dans `accreditation.sport_context`. |
| Quotas | Inscription Sportive | Stocke ou synchronise `accreditation.quota`, applique les contrôles. |
| Engagements | Inscription Sportive | Utilise `engagement_state` et les utilisateurs de délégation. |
| Personnel prestataire | RH / référentiel prestataires | Stocke `accreditation.provider.person` et son dossier. |
| Rosters, dossiers, badges | `sport_accreditation` | Source de vérité. |
| Scans et contrôle d'accès | `sport_accreditation` | Source de vérité. |
| Audit | `sport_accreditation` | Source de vérité. |

---

## 3. Modèles et champs de frontière

### 3.1 `accreditation.sport_context`

Champs utilisables pour la synchronisation :

| Champ | Type | Usage |
|---|---|---|
| `external_id` | Char | Référence de l'équipe/délégation dans Inscription Sportive. |
| `event_id` | Many2one | Événement d'accréditation cible. |
| `team_name` | Char | Nom de l'équipe ou de la délégation. |
| `delegation_name` | Char | Nom de la délégation. |
| `competition_name` | Char | Compétition. |
| `sport` | Char | Sport. |
| `discipline` | Char | Discipline. |
| `quota_id` | Many2one | Quota associé. |
| `engagement_state` | Selection | `draft`, `validated`, `suspended`, `withdrawn`. |
| `delegation_user_ids` | Many2many | Utilisateurs autorisés à suivre ce cadre. |
| `active` | Boolean | Activation. |
| `notes` | Text | Notes de synchronisation. |

Le nom calculé `name` combine l'équipe et la compétition. Pour une synchronisation fiable, rechercher par `(event_id, external_id)` lorsque `external_id` est renseigné.

### 3.2 `accreditation.quota`

| Champ | Type | Usage |
|---|---|---|
| `external_id` | Char | Référence du quota dans Inscription Sportive. |
| `event_id` | Many2one | Événement. |
| `sport` | Char | Sport. |
| `discipline` | Char | Discipline. |
| `competition` | Char | Compétition. |
| `provisional_max` | Integer | Maximum en liste provisoire. |
| `final_max` | Integer | Maximum en liste finale. |
| `reserve_max` | Integer | Maximum de suppléants. |
| `source` | Char | Origine de la donnée ; par défaut `Inscription Sportive (mock)` en démonstration. |
| `active` | Boolean | Activation. |

Les quotas doivent être synchronisés **avant** les cadres sportifs, car `sport_context.quota_id` pointe vers `accreditation.quota`.

### 3.3 `res.partner`

Le partenaire reste le pivot de l'identité. Le module ajoute :

| Champ | Type | Usage |
|---|---|---|
| `identity_document_type` | Selection | `passport`, `id_card`, `other`. |
| `identity_document_number` | Char | Numéro de pièce d'identité. |
| `accreditation_dossier_ids` | One2many | Dossiers de la personne. |
| `accreditation_badge_ids` | One2many | Badges de la personne. |
| `accreditation_dossier_count` | Integer | Compteur calculé. |
| `accreditation_badge_count` | Integer | Compteur des badges `printed`, `issued`, `active`. |

L'intégration doit réutiliser le partenaire existant plutôt que créer un doublon. Si Inscription Sportive possède son propre identifiant de personne, prévoir une table de correspondance ou un champ d'identification externe dans le connecteur.

### 3.4 `accreditation.provider.person`

| Champ | Type | Usage |
|---|---|---|
| `provider_id` | Many2one | Société prestataire. |
| `partner_id` | Many2one | Personne. |
| `event_id` | Many2one | Événement. |
| `category_id` | Many2one | Catégorie d'accréditation. |
| `job_title` | Char | Fonction. |
| `valid_from`, `valid_to` | Date | Période de validité. |
| `state` | Selection | `draft`, `active`, `suspended`, `revoked`. |
| `dossier_id` | Many2one | Dossier créé par `action_create_dossier()`. |
| `notes` | Text | Notes. |

### 3.5 Objets d'accréditation à ne pas contourner

Les objets suivants portent des règles métier importantes :

- `accreditation.roster` et `accreditation.roster.line` ;
- `accreditation.dossier` et `accreditation.document` ;
- `accreditation.badge` et `accreditation.zone.right` ;
- `accreditation.scan`, `accreditation.blacklist`, `accreditation.audit.log`.

Un connecteur ne doit pas créer directement un badge approuvé ou un droit de zone sans passer par les règles du module. Il doit utiliser les actions prévues :

- `action_confirm_provisional()`, `action_confirm_final()` ;
- `action_mark_ready()`, `action_approve()`, `action_refuse()`, `action_cancel()` ;
- `action_mark_printed()`, `action_hand_over()`, `action_activate()` ;
- `action_suspend()`, `action_unsuspend()`, `action_revoke()` ;
- `action_replace()` et l'assistant `accreditation.replace.wizard` ;
- `process_scan()` pour les contrôles.

---

## 4. Flux de synchronisation cible

### 4.1 Référentiels

```text
Inscription Sportive
  └── quota (external_id)
        └── sport_context (external_id, event_id, quota_id)
              └── utilisateurs de délégation

RH / prestataires
  └── res.partner
        └── accreditation.provider
              └── accreditation.provider.person
```

### 4.2 Personnes et rosters

1. Le connecteur crée ou met à jour le `res.partner`.
2. Il crée le roster provisoire ou final et ses lignes.
3. Il laisse le module créer les dossiers via la confirmation du roster.
4. Il déclenche l'instruction et l'approbation selon le circuit métier retenu.
5. Il ne crée les badges que par les actions de confirmation/approbation.

### 4.3 Idempotence

Pour chaque objet synchronisé, définir une clé fonctionnelle :

| Objet | Clé recommandée |
|---|---|
| Quota | `(event_id, external_id)` ou `(event_id, sport, discipline, competition)`. |
| Cadre sportif | `(event_id, external_id)` ou `(event_id, team_name, competition_name)`. |
| Partenaire | Identifiant externe ou table de correspondance. |
| Roster | `(event_id, sport_context_id, list_type, version)`. |
| Ligne de roster | `(roster_id, partner_id)`. |
| Personnel prestataire | `(provider_id, partner_id, event_id)`. |

Une synchronisation répétée doit mettre à jour l'existant plutôt que créer un doublon. Les contraintes d'unicité du module protègent certaines clés, mais pas toutes les correspondances externes.

### 4.4 Quotas et engagements

- Un cadre `engagement_state = withdrawn` ne devrait pas être proposé à l'accréditation, ou doit être traité selon la règle métier retenue.
- Les quotas `provisional_max`, `final_max` et `reserve_max` sont appliqués par le module lors des confirmations et promotions.
- Une modification de quota dans Inscription Sportive doit être synchronisée avant la confirmation d'un roster, sinon le module appliquera l'ancienne valeur.

### 4.5 Dossiers et badges

Le module reste maître du cycle de vie :

- un dossier est créé en `pre_registered` par la confirmation d'un roster ou par un prestataire ;
- l'approbation est bloquée tant que photo, documents et éligibilité ne sont pas conformes ;
- un badge n'est créé que pour un dossier approuvé d'une personne sélectionnée sur une liste finale confirmée, sauf action explicite autorisée ;
- un badge actif est unique par personne et par événement ;
- les scans et l'audit sont écrits par le module.

---

## 5. Intégration d'un terminal de contrôle

Deux possibilités :

| Mode | Usage | Avantages | Limites |
|---|---|---|---|
| **API JSON-RPC** | Terminal ou logiciel externe | Découplage, journalisation centralisée, pas de dépendance Python. | Nécessite HTTPS, clé API et gestion réseau. |
| **Appel direct `process_scan()`** | Module Odoo interne ou connecteur | Contrôle total, pas de couche HTTP. | Couplage à l'ORM Odoo. |

Pour l'API, voir [`API.md`](API.md). Pour l'algorithme de décision, voir [`ARCHITECTURE.md`](ARCHITECTURE.md#92-algorithme-exact-de-décision).

Points d'attention :

- le terminal doit envoyer une zone active ;
- `event_code` est recommandé en multi-événement ;
- un terminal inconnu est accepté comme libellé ;
- une réimpression invalide l'ancien token ;
- les refus sont journalisés ;
- l'anti-passback dépend du bon envoi des entrées et sorties ;
- les niveaux `escort` et `restricted` ne sont pas encore appliqués finement par le contrôle.

---

## 6. Sécurité de l'intégration

- Le connecteur doit utiliser un utilisateur Odoo dédié, avec les droits minimaux nécessaires.
- Ne pas utiliser `sudo()` dans le connecteur sans justification.
- Ne pas exposer la clé API dans les logs ou les interfaces.
- Utiliser HTTPS pour l'API.
- Restreindre les partenaires et documents aux personnes autorisées.
- Journaliser les synchronisations côté connecteur (source, date, nombre d'objets, erreurs).
- Prévoir une procédure de reprise en cas d'échec partiel.
- Vérifier les droits des utilisateurs de délégation avant de rattacher un cadre sportif.

---

## 7. Checklist de migration des données mockées

### 7.1 Analyse

- [ ] Lister les données actuellement simulées et leur source cible.
- [ ] Définir les clés de correspondance (identifiants externes).
- [ ] Identifier les champs réellement utilisés par l'accréditation.
- [ ] Valider le propriétaire de chaque donnée (source de vérité).
- [ ] Vérifier les règles de quotas et d'engagement.

### 7.2 Développement du connecteur

- [ ] Créer un module connecteur séparé.
- [ ] Déclarer les dépendances externes et `sport_accreditation`.
- [ ] Implémenter les créations/mises à jour idempotentes.
- [ ] Utiliser les actions métier du module d'accréditation.
- [ ] Gérer les erreurs et les reprises.
- [ ] Ajouter des tests d'intégration.

### 7.3 Données

- [ ] Créer les événements et référentiels d'accréditation.
- [ ] Synchroniser les quotas.
- [ ] Synchroniser les cadres sportifs.
- [ ] Synchroniser ou rattacher les partenaires.
- [ ] Vérifier les utilisateurs de délégation.
- [ ] Synchroniser les personnels prestataires.
- [ ] Charger les rosters et laisser le module créer les dossiers.

### 7.4 Recette

- [ ] Une personne existe une seule fois.
- [ ] Un cadre sportif pointe vers le bon quota.
- [ ] Les quotas sont appliqués correctement.
- [ ] Les dossiers et badges sont créés par les actions prévues.
- [ ] Les scans et l'audit fonctionnent.
- [ ] Les droits des rôles sont respectés.
- [ ] Une synchronisation répétée ne crée pas de doublon.
- [ ] Les données de démonstration ne sont pas chargées en production.

---

## 8. Risques et points à décider

| Sujet | Point d'attention |
|---|---|
| **Doublons de personnes** | `res.partner` est partagé ; une table de correspondance ou un identifiant externe est nécessaire. |
| **Quotas** | La source de vérité doit être claire ; le module applique les valeurs présentes dans `accreditation.quota`. |
| **Engagements retirés** | Définir si un cadre retiré doit annuler les dossiers/badges associés. |
| **Un ou plusieurs badges** | Le module impose un seul badge actif par personne et par événement. |
| **Périmètre prestataire** | Le circuit de validation et les sous-traitants restent à préciser. |
| **Langue** | La langue du modèle de badge est stockée mais le rendu n'applique pas encore de traduction automatique. |
| **Contrôle matériel** | Les imprimantes, lecteurs et tourniquets ne sont pas pilotés. |
| **Rétention** | `retention_days` n'est pas encore appliqué par un cron de purge. |
| **Tableau de bord** | Les compteurs sont globaux, sans filtre par événement. |

Ces points recoupent les limites connues détaillées dans [`ARCHITECTURE.md`](ARCHITECTURE.md#17-points-dattention-et-limites-connues).
