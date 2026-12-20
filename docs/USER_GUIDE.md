# Guide utilisateur — `sport_accreditation`

> **Version :** 1.2.2 — **Odoo 20**
>
> Ce guide décrit les écrans et les actions du module pour les utilisateurs fonctionnels. Pour l'installation et l'exploitation, voir [`OPERATIONS.md`](OPERATIONS.md). Pour les détails internes, voir [`ARCHITECTURE.md`](ARCHITECTURE.md).

---

## 1. Accès et rôles

Le module ajoute un menu racine **Accréditation**. Les menus visibles dépendent du groupe de l'utilisateur.

| Groupe | Usage principal |
|---|---|
| **Délégation / chef de mission** | Suivre les rostres, dossiers, badges et scans de ses cadres sportifs. |
| **Agent d'accréditation** | Gérer les rostres, dossiers, documents, badges et contrôles. |
| **Agent de contrôle d'accès** | Scanner les badges et consulter les journaux ; ne modifie pas les dossiers. |
| **Prestataire** | Gérer sa société, son personnel, ses dossiers et déposer ses pièces. |
| **Auditeur** | Consulter en lecture seule les données et le journal d'audit. |
| **Responsable accréditation** | Configurer le module et intervenir sur tous les objets. |

Un utilisateur peut cumuler plusieurs groupes. En cas de doute, demander au responsable de vérifier les groupes dans **Paramètres → Utilisateurs**.

---

## 2. Carte des menus

```text
Accréditation
├── Tableau de bord
├── Rosters
├── Dossiers
├── Badges
├── Contrôle d'accès
│   ├── Écran de contrôle
│   ├── Journal des scans
│   ├── Terminaux
│   └── Liste noire
├── Prestataires
│   ├── Sociétés prestataires
│   └── Personnels prestataires
├── Reporting et audit
│   └── Journal d'audit
└── Configuration
    ├── Événements
    ├── Sites
    ├── Zones
    ├── Catégories
    ├── Types de documents
    ├── Règles d'accès
    ├── Modèles de badge
    ├── Quotas
    └── Cadres sportifs
```

Le menu **Configuration** est réservé au responsable. Les menus **Terminaux** et **Liste noire** ont également des restrictions.

---

## 3. Concepts à connaître

- **Événement** : cadre global de l'accréditation (dates, validité des badges, langues).
- **Site** et **zone** : découpage physique contrôlé (terrain, VIP, backstage, presse, etc.).
- **Terminal** : point de contrôle associé à un site et éventuellement à une zone.
- **Catégorie** : type d'accréditation (athlète, staff, VIP, presse, prestataire) avec photo, documents et zones par défaut.
- **Cadre sportif** : équipe/délégation, compétition, sport, discipline ; données simulées d'Inscription Sportive.
- **Quota** : nombre maximal de personnes en liste provisoire, en liste finale et en réserve.
- **Roster** : liste nominative provisoire ou finale.
- **Dossier** : ensemble des pièces, vérifications et décision pour une personne.
- **Badge** : objet nominatif imprimable, avec token, QR et droits de zone.
- **Droit de zone** : autorisation d'un badge sur une zone, avec période et niveau.
- **Scan** : tentative de contrôle, accordée ou refusée, toujours journalisée.
- **Liste noire** : blocage d'accès pour une personne sur un événement.

---

## 4. Configurer un événement

Réservé au **Responsable accréditation**.

### 4.1 Créer l'événement

1. Ouvrir **Accréditation → Configuration → Événements**.
2. Créer un événement : nom, code unique, dates de début et de fin.
3. Renseigner la période de validité des badges (`badge_valid_from`, `badge_valid_to`) ou laisser les dates de l'événement servir de repli.
4. Choisir la langue par défaut.
5. Enregistrer.

### 4.2 Créer les sites et les zones

1. **Configuration → Sites** : créer les sites de l'événement.
2. **Configuration → Zones** : créer les zones, rattachées à un site.
3. Pour une sous-zone, renseigner la zone parente.
4. Vérifier le nom complet (`complete_name`) utilisé dans les scans et le rapport.

### 4.3 Créer les catégories et les documents

1. **Configuration → Types de documents** : créer les pièces demandées (pièce d'identité, licence, certificat médical, etc.).
2. Indiquer si une date d'expiration est requise.
3. **Configuration → Catégories** : créer les catégories.
4. Pour chaque catégorie :
   - cocher la photo obligatoire si nécessaire ;
   - sélectionner les documents requis ;
   - choisir les zones par défaut ;
   - choisir le modèle de badge ;
   - définir la couleur.

### 4.4 Configurer les règles d'accès

**Configuration → Règles d'accès** permet de définir, pour une catégorie et une zone :

- la période de validité ;
- le niveau d'accès (`full`, `escort`, `restricted`).

À la création d'un badge, les droits sont générés à partir des règles actives. En l'absence de règle, les zones par défaut de la catégorie sont utilisées.

> **Important :** le niveau `full` / `escort` / `restricted` est enregistré et affiché, mais le contrôle d'accès actuel vérifie surtout l'existence d'un droit de zone valide. Il ne bloque pas encore spécifiquement un niveau `restricted` ni n'exige un accompagnement pour `escort`.

### 4.5 Configurer les quotas et les cadres sportifs

1. **Configuration → Quotas** : définir les maxima provisoire, final et réserve.
2. **Configuration → Cadres sportifs** : créer les équipes/délégations et les rattacher à l'événement, au quota et aux utilisateurs de délégation.
3. Vérifier que le cadre sportif appartient au même événement que le roster.

### 4.6 Créer un modèle de badge

**Configuration → Modèles de badge** :

- rattacher le modèle à l'événement ;
- éventuellement le rattacher à une catégorie ;
- renseigner l'en-tête, le pied de page, la couleur et le logo ;
- définir la langue du modèle.

Un modèle spécifique à la catégorie est prioritaire ; sinon, un modèle générique de l'événement est utilisé.

---

## 5. Roster provisoire

### 5.1 Créer le roster

1. Ouvrir **Accréditation → Rosters**.
2. Créer un roster.
3. Choisir l'événement, le cadre sportif et le type **Liste provisoire**.
4. Ajouter les personnes dans l'onglet **Personnes du roster**.
5. Pour chaque ligne : personne, catégorie, rôle, état.

### 5.2 Confirmer la liste provisoire

1. Vérifier le nombre de personnes et le quota provisoire.
2. Cliquer sur **Confirmer la liste provisoire**.

Résultat :

- un pré-dossier est créé ou réutilisé pour chaque personne non retirée ;
- aucun badge n'est généré ;
- les dossiers existants en brouillon passent en **Pré-dossier** ;
- les personnes retirées voient leur dossier annulé.

### 5.3 Vérifier les dossiers

Cliquer sur **Voir les dossiers** ou ouvrir **Accréditation → Dossiers**. Les dossiers créés sont en attente d'instruction.

---

## 6. Instruire un dossier

### 6.1 Ouvrir le dossier

**Accréditation → Dossiers**, puis sélectionner la personne.

### 6.2 Déposer et vérifier les documents

1. Dans l'onglet **Documents**, ajouter les pièces.
2. Pour chaque pièce, renseigner le type, le fichier et la date d'expiration si nécessaire.
3. Cliquer sur **Valider** ou **Rejeter**.
4. Un document valide avec date d'expiration requise sans date est refusé par le contrôle.

### 6.3 Vérifier la photo et l'éligibilité

1. Vérifier la photo (obligatoire selon la catégorie).
2. Cocher les vérifications d'identité et de photo.
3. Cocher **Éligibilité confirmée** lorsque c'est fait.

### 6.4 Prendre la décision

- **Prêt à décider** : passe le dossier en `ready` si les éléments sont prêts.
- **Approuver** : possible uniquement si `approval_block_reason` est vide.
- **Refuser** : un motif est obligatoire.
- **Annuler le dossier** : révoque le badge actif éventuel.

L'approbation peut être bloquée pour :

- photo obligatoire manquante ;
- document obligatoire manquant ou non validé ;
- éligibilité non confirmée ;
- autre badge actif déjà existant pour la personne sur l'événement.

> Un badge n'est généré à l'approbation que si la personne est **sélectionnée** sur une **liste finale confirmée**. Sinon, le dossier peut être approuvé mais le badge sera créé plus tard.

---

## 7. Roster final

### 7.1 Créer le roster final

1. **Accréditation → Rosters**, créer un roster de type **Liste finale**.
2. Ajouter les personnes retenues.
3. Pour chaque ligne, choisir l'état :
   - **Retenu** (`selected`) : aura un badge si le dossier est approuvé ;
   - **Suppléant / réserve** (`reserve`) : aucun badge tant qu'il n'est pas promu ;
   - **Retiré** (`withdrawn`) : dossier annulé ;
   - **Remplacé** (`replaced`) : utilisé par l'assistant de remplacement.

### 7.2 Confirmer la liste finale

Cliquer sur **Confirmer la liste finale**.

Résultat :

- les lignes encore en pré-inscription deviennent retirées ;
- les quotas final et réserve sont vérifiés ;
- les dossiers sont créés ou réutilisés ;
- les dossiers pré-dossiers passent en prêt à décider ;
- les badges sont générés pour les sélectionnés déjà approuvés ;
- les suppléants restent sans badge ;
- les non-retenus voient leur dossier annulé ;
- une ancienne liste finale confirmée du même cadre sportif devient **Remplacée** et les badges des personnes non reprises sont révoqués.

### 7.3 Promouvoir un suppléant

Sur une ligne **Suppléant** d'une liste finale confirmée :

1. Cliquer sur **Promouvoir**.
2. Le quota final est vérifié.
3. La ligne passe en **Retenu**.
4. Le dossier est préparé ; si le dossier est déjà approuvé, le badge est généré.

### 7.4 Retirer une personne

Cliquer sur **Retirer** :

- le badge actif est révoqué ;
- la ligne passe en **Retiré** ;
- le dossier est annulé.

Une ligne d'un roster confirmé ne peut pas être supprimée. Utiliser **Retirer** ou **Remplacer**.

### 7.5 Remplacer une personne

1. Sur une ligne **Retenue** d'une liste finale confirmée, cliquer sur **Remplacer**.
2. Sélectionner la nouvelle personne et sa catégorie.
3. Renseigner le motif.
4. Valider.

Le module :

- incrémente la version du roster ;
- révoque l'ancien badge ;
- crée une nouvelle ligne et un dossier (réutilisé si la personne en avait déjà un dans le même cadre) ;
- approuve et génère le badge automatiquement si la photo, les documents et les autres prérequis sont satisfaits ;
- sinon, ouvre le dossier pour instruction.

---

## 8. Badges

### 8.1 Consulter un badge

**Accréditation → Badges**, puis ouvrir le badge.

Le formulaire affiche :

- le numéro, le token et le QR ;
- la personne, l'événement, la catégorie et le cadre sportif ;
- la période de validité ;
- les droits de zone ;
- le journal des scans ;
- les informations d'impression, de remise, de suspension et de révocation.

### 8.2 Imprimer

1. Cliquer sur **Imprimer le badge**.
2. Le rapport PDF s'ouvre ou se télécharge.
3. Vérifier la photo, le nom, les zones, la validité et le QR.
4. Cliquer sur **Marquer imprimé** après impression.

### 8.3 Remettre et activer

- **Remettre et activer** : passe le badge en `active` et enregistre la remise.
- **Activer** : alternative pour un badge imprimé/remis.
- Un badge `printed` ou `issued` ne permet pas encore l'accès : il doit être `active`.

### 8.4 Suspendre, lever la suspension, révoquer

- **Suspendre** : uniquement un badge actif ; un motif est obligatoire.
- **Lever la suspension** : réactive un badge suspendu et efface le motif.
- **Révoquer** : rend le badge définitivement inutilisable ; un motif est conservé.
- **Réimprimer (nouveau token)** : génère un nouveau token et invalide l'ancien QR. Les badges papier avec l'ancien QR ne fonctionnent plus.

### 8.5 Un seul badge actif

Le module interdit qu'une même personne possède plusieurs badges actifs pour le même événement. Les états considérés comme actifs incluent `draft`, `to_print`, `printed`, `issued`, `active` et `suspended`. Si un badge existe déjà, révoquez-le ou utilisez le remplacement avant d'en créer un autre.

---

## 9. Contrôle d'accès

### 9.1 Écran de contrôle

1. Ouvrir **Accréditation → Contrôle d'accès → Écran de contrôle**.
2. Choisir la **zone contrôlée**.
3. Choisir éventuellement le **terminal**.
4. Vérifier l'opérateur.
5. Choisir le sens : **Entrée** ou **Sortie**.
6. Saisir ou scanner :
   - le **token / QR** ;
   - ou le **numéro de badge**.
7. Cliquer sur le bouton de contrôle.

Le résultat affiche :

- **Accès autorisé** ou **Accès refusé** ;
- le motif du refus ;
- le badge identifié ;
- la personne, la catégorie, l'état et les zones du badge ;
- le scan enregistré.

### 9.2 Journal des scans

**Contrôle d'accès → Journal des scans** affiche toutes les tentatives, avec date, zone, terminal, opérateur, sens, résultat et motif.

### 9.3 Liste noire

**Contrôle d'accès → Liste noire** permet de bloquer une personne :

- sur un événement ;
- pour une période ;
- éventuellement pour un badge précis ;
- avec un motif.

Une entrée sans badge s'applique à tous les badges de la personne.

### 9.4 Anti-passback

Si l'option est active, une nouvelle **entrée** dans la même zone est refusée lorsque le dernier scan accordé pour ce badge et cette zone était déjà une entrée, sans sortie enregistrée.

### 9.5 Motifs de refus fréquents

- badge inconnu ou token invalide ;
- badge non imprimé, non remis, suspendu, révoqué, expiré ou remplacé ;
- badge hors période de validité ;
- zone non autorisée ;
- personne en liste noire ;
- anti-passback.

---

## 10. Prestataires

### 10.1 Créer une société prestataire

**Accréditation → Prestataires → Sociétés prestataires** :

- nom et code unique ;
- contact société ;
- personne de contact, email, téléphone ;
- utilisateurs rattachés ;
- notes.

### 10.2 Ajouter du personnel prestataire

**Prestataires → Personnels prestataires** :

- société, personne, événement, catégorie ;
- fonction ;
- période de validité.

### 10.3 Créer le dossier

Depuis le personnel prestataire, utiliser l'action de création de dossier. Le dossier est créé en **Pré-dossier** avec la photo du partenaire.

### 10.4 Ce qu'un prestataire peut faire

- consulter sa société et son personnel ;
- créer un pré-dossier pour son personnel ;
- déposer des documents et une photo ;
- consulter ses badges et ses scans.

### 10.5 Ce qu'un prestataire ne peut pas faire

- valider un document ;
- approuver ou refuser un dossier ;
- modifier les champs sensibles d'un dossier ;
- accéder aux données d'une autre société.

Si un prestataire signale qu'il ne peut pas approuver, c'est le comportement attendu : l'agent ou le responsable doit prendre la décision.

---

## 11. Tableau de bord et audit

### 11.1 Tableau de bord

**Accréditation → Tableau de bord** affiche quatre colonnes :

- **Dossiers** : total, pré-dossiers, prêts à décider, approuvés, refusés, annulés ;
- **Badges** : total, actifs, à imprimer/remettre, révoqués/remplacés ;
- **Contrôle & pilotage** : scans, refus, liste noire, listes finales confirmées, prestataires ;
- **Raccourcis** : contrôle d'accès, journal d'audit, rappel du flux.

Les cartes sont cliquables et ouvrent la liste filtrée correspondante. Les compteurs sont **globaux**, tous événements confondus.

### 11.2 Journal d'audit

**Accréditation → Reporting et audit → Journal d'audit** affiche les actions sensibles :

- confirmation de roster ;
- approbation/refus/annulation de dossier ;
- génération, impression, remise, suspension, révocation, réimpression de badge ;
- refus d'accès ;
- remplacement sur liste finale.

Le journal est en lecture seule.

---

## 12. Scénario de prise en main avec la démonstration

### 12.1 Connexion

Utiliser une base installée avec `--with-demo` et se connecter avec :

| Identifiant | Mot de passe | Profil |
|---|---|---|
| `acc.demo.manager` | `Accreditation2026!` | Responsable |
| `acc.demo.agent` | `Accreditation2026!` | Agent |
| `acc.demo.controle` | `Accreditation2026!` | Contrôleur |
| `acc.demo.delegation` | `Accreditation2026!` | Délégation |
| `acc.demo.prestataire` | `Accreditation2026!` | Prestataire |
| `acc.demo.auditeur` | `Accreditation2026!` | Auditeur |

### 12.2 Parcours conseillé

1. **Responsable** : ouvrir **Tableau de bord**, puis **Rosters** pour observer la liste provisoire et la liste finale du football.
2. **Agent** : ouvrir **Dossiers**, consulter un dossier prêt, vérifier les documents et l'éligibilité.
3. **Agent** : ouvrir **Badges**, imprimer un badge actif et vérifier le QR.
4. **Contrôleur** : ouvrir **Écran de contrôle**, choisir la zone du terrain et scanner le badge de Youssef Benali : accès autorisé.
5. **Contrôleur** : choisir la zone VIP et scanner le même badge : accès refusé.
6. **Contrôleur** : scanner le badge de Camille (imprimé mais non remis) : accès refusé.
7. **Auditeur** : ouvrir **Journal d'audit** et vérifier les traces des opérations.
8. **Prestataire** : ouvrir **Dossiers** et vérifier qu'il ne voit que son périmètre et ne peut pas approuver.

Les données exactes et les résultats attendus sont décrits dans [`ARCHITECTURE.md`](ARCHITECTURE.md#15-données-de-démonstration-et-frontière-avec-les-autres-modules).

---

## 13. Messages et situations fréquentes

| Situation | Que faire |
|---|---|
| « Approbation bloquée : Photo obligatoire manquante » | Ajouter une photo au dossier ou vérifier la catégorie. |
| « Approbation bloquée : document(s) obligatoire(s) manquant(s) » | Déposer et valider les pièces requises. |
| « Approbation bloquée : Éligibilité non confirmée » | Cocher l'éligibilité après vérification. |
| « Un badge actif existe déjà… » | Révoquer l'ancien badge ou utiliser le remplacement. |
| « Impossible de supprimer une ligne d'un roster confirmé » | Utiliser **Retirer** ou **Remplacer**. |
| « Ce badge n'est pas en attente d'impression » | Vérifier l'état du badge ; utiliser **Réimprimer** si nécessaire. |
| « Seul un badge actif peut être suspendu » | Le badge doit d'abord être remis/activé. |
| « Accès refusé : badge non remis / non activé » | Remettre le badge via **Remettre et activer**. |
| « Accès refusé : zone non autorisée » | Vérifier les règles d'accès et les droits de zone du badge. |
| Un prestataire ne peut pas valider un document | Comportement normal ; un agent doit valider. |
| Les compteurs du tableau de bord semblent globaux | C'est le comportement actuel ; filtrer dans les vues liste. |

---

## 14. Limites fonctionnelles à connaître

- Les compteurs du tableau de bord ne sont pas filtrés par événement.
- Les niveaux d'accès `full`, `escort` et `restricted` ne sont pas encore appliqués finement par le contrôle.
- La durée de conservation `retention_days` n'est pas encore appliquée par un cron de purge.
- L'événement par défaut n'est pas encore appliqué automatiquement comme filtre de vue.
- Le module ne pilote pas les imprimantes de badges, les tourniquets ou les lecteurs QR matériels.
- Il n'existe pas de page publique de vérification d'un badge : le contrôle passe par Odoo ou l'API protégée.
- Un seul badge actif est autorisé par personne et par événement.

Ces points sont détaillés dans [`ARCHITECTURE.md`](ARCHITECTURE.md#17-points-dattention-et-limites-connues).
