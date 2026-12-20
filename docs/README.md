# Documentation — `sport_accreditation`

> **Version :** 1.2.2 — **Odoo 20**
>
> Ce dossier rassemble la documentation technique et opérationnelle du module. Le [`README.md`](../README.md) reste le point d'entrée pour l'installation rapide, les comptes de démonstration et l'historique des versions.

---

## 1. À qui s'adresse cette documentation ?

| Lecteur | Documents prioritaires |
|---|---|
| **Développeur / relecteur technique** | [`ARCHITECTURE.md`](ARCHITECTURE.md), [`TESTING.md`](TESTING.md), [`INTEGRATION.md`](INTEGRATION.md) |
| **Administrateur Odoo / DevOps** | [`OPERATIONS.md`](OPERATIONS.md), [`ARCHITECTURE.md`](ARCHITECTURE.md) (sections sécurité et hooks) |
| **Agent, responsable ou contrôleur** | [`USER_GUIDE.md`](USER_GUIDE.md), [`../README.md`](../README.md) |
| **Intégrateur d'un terminal ou d'un autre module** | [`API.md`](API.md), [`INTEGRATION.md`](INTEGRATION.md) |
| **Formateur / démonstrateur** | [`USER_GUIDE.md`](USER_GUIDE.md), [`../README.md`](../README.md) (comptes de démo) |

---

## 2. Carte des documents

| Document | Contenu | Quand le consulter |
|---|---|---|
| [`../README.md`](../README.md) | Présentation, installation, données de démonstration, rôles, cycle métier, API résumée, tests, historique 1.2.x. | Première découverte et installation. |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Architecture interne, modèle de données, relations, workflows, sécurité, tableau de bord, rapport/QR, API détaillée, seed, tests et limites. | Revue de code, maintenance, compréhension profonde. |
| [`OPERATIONS.md`](OPERATIONS.md) | Prérequis, installation/mise à jour, configuration, sauvegarde, cron, durcissement, supervision et dépannage. | Exploitation et mise en production. |
| [`USER_GUIDE.md`](USER_GUIDE.md) | Guide par rôle, chemins de menus, boutons, scénarios pas à pas et messages fréquents. | Formation et utilisation quotidienne. |
| [`API.md`](API.md) | Contrat du endpoint de contrôle, authentification, exemples, erreurs, sécurité et checklist d'intégration. | Connexion d'un terminal ou d'un logiciel externe. |
| [`TESTING.md`](TESTING.md) | Tests automatisés, commandes, matrice de recette manuelle et fiche de preuve. | Validation avant livraison ou après mise à jour. |
| [`INTEGRATION.md`](INTEGRATION.md) | Frontière avec les modules simulés, correspondances de champs, stratégie de remplacement et checklist de migration. | Remplacement des données mockées par Inscription Sportive, RH, etc. |

---

## 3. Parcours de lecture conseillés

### Découvrir le module

1. [`../README.md`](../README.md) — périmètre et installation.
2. [`USER_GUIDE.md`](USER_GUIDE.md) — prise en main avec les comptes de démonstration.
3. [`ARCHITECTURE.md`](ARCHITECTURE.md) — comprendre ce qui se passe derrière l'interface.

### Faire une revue technique

1. [`ARCHITECTURE.md`](ARCHITECTURE.md) — modèle, workflows, sécurité, décisions.
2. [`TESTING.md`](TESTING.md) — ce qui est couvert et ce qui doit être vérifié manuellement.
3. [`INTEGRATION.md`](INTEGRATION.md) — hypothèses et frontières avec les autres briques.
4. [`OPERATIONS.md`](OPERATIONS.md) — contraintes de déploiement et points de vigilance.

### Mettre en production

1. [`OPERATIONS.md`](OPERATIONS.md) — prérequis, sauvegarde, configuration, durcissement.
2. [`TESTING.md`](TESTING.md) — recette sur une base de test.
3. [`API.md`](API.md) — si des terminaux externes sont utilisés.

### Connecter un terminal de contrôle

1. [`API.md`](API.md) — contrat, exemples et erreurs.
2. [`OPERATIONS.md`](OPERATIONS.md) — clé API, HTTPS et restriction réseau.
3. [`ARCHITECTURE.md`](ARCHITECTURE.md) — algorithme de décision et limites du contrôle.

---

## 4. Conventions de cette documentation

- La documentation est rédigée en **français**, comme l'interface et le README.
- Les chemins de menus sont indiqués avec `→`, par exemple **Accréditation → Badges**.
- Les noms techniques (`accreditation.badge`, `action_approve`, `process_scan`) sont conservés tels quels pour permettre la recherche dans le code.
- Les exemples de commandes Windows utilisent `C:\odoo\...` ; adaptez-les à votre installation. Les équivalents Linux/macOS sont fournis lorsque c'est utile.
- Les documents décrivent l'état du module **1.2.2**. Toute évolution fonctionnelle doit mettre à jour le document concerné et, si nécessaire, le [`README.md`](../README.md).
- La source de vérité reste le code ; en cas de divergence, le comportement réel du module et ses tests priment.

---

## 5. État de la documentation

| Sujet | Document | État |
|---|---|---|
| Architecture et modèle de données | [`ARCHITECTURE.md`](ARCHITECTURE.md) | Complet pour 1.2.2 |
| Exploitation et dépannage | [`OPERATIONS.md`](OPERATIONS.md) | Complet pour 1.2.2 |
| Guide utilisateur par rôle | [`USER_GUIDE.md`](USER_GUIDE.md) | Complet pour 1.2.2 |
| API externe | [`API.md`](API.md) | Complet pour 1.2.2 |
| Tests et recette | [`TESTING.md`](TESTING.md) | Complet pour 1.2.2 |
| Intégration future | [`INTEGRATION.md`](INTEGRATION.md) | Cadre et checklist pour 1.2.2 |

> Les limites connues (compteurs globaux, niveaux d'accès non appliqués, rétention non implémentée, absence de page publique de vérification, etc.) sont détaillées dans [`ARCHITECTURE.md`](ARCHITECTURE.md#17-points-dattention-et-limites-connues).
