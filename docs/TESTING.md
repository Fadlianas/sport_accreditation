# Tests et recette — `sport_accreditation`

> **Version :** 1.2.2 — **Odoo 20**
>
> Ce document décrit les tests automatisés, la procédure d'exécution et la recette manuelle à réaliser avant livraison ou après une mise à jour. Pour l'architecture, voir [`ARCHITECTURE.md`](ARCHITECTURE.md). Pour l'exploitation, voir [`OPERATIONS.md`](OPERATIONS.md).

---

## 1. Périmètre de validation

La validation couvre :

- l'installation et la mise à jour du module ;
- le flux roster provisoire → dossier → roster final → badge ;
- les quotas, suppléants, retraits et remplacements ;
- le cycle de vie du badge ;
- les scans, la liste noire et l'anti-passback ;
- les droits par groupe et l'isolation prestataire ;
- le rapport PDF, le QR et le tableau de bord ;
- l'API externe (recette manuelle) ;
- l'icône et le cache navigateur ;
- le cron d'expiration.

---

## 2. Tests automatisés

### 2.1 Fichier et classe

```text
tests/test_accreditation.py
@tagged("post_install", "-at_install")
class TestAccreditation(TransactionCase)
```

Les tests s'exécutent après l'installation (`post_install`) et créent leurs propres données.

### 2.2 Couverture

| Test | Ce qui est vérifié |
|---|---|
| `test_01_provisional_final_quota_and_reserve` | Confirmation provisoire, pré-dossiers sans badge, blocage d'approbation, liste finale, quotas, suppléant sans badge, badge à l'approbation. |
| `test_02_promote_reserve_after_withdrawal` | Retrait d'un sélectionné, révocation, promotion d'un suppléant, quota final. |
| `test_03_scan_lifecycle_blacklist_and_antipassback` | Badge non remis, remise, zone autorisée/interdite, liste noire, anti-passback, réimpression/token, suspension/levée, révocation. |
| `test_04_badge_expiry_and_cron` | Refus hors période, expiration, cron. |
| `test_05_replacement_and_single_active_badge` | Remplacement avec auto-approbation, remplacement nécessitant instruction, liens ancien/nouveau badge, unicité du badge actif. |
| `test_06_security_roles_and_record_permissions` | Délégation, prestataire (dépôt sans validation/approbation), auditeur, contrôleur. |
| `test_07_report_and_dashboard` | Rendu HTML du rapport, wrapper `article`, absence du token en clair, QR PNG/data URI, tableau de bord. |

### 2.3 Résultat de référence

La validation de la version 1.2.2 a été effectuée avec :

```text
0 failed, 0 error(s)
```

Ce résultat doit être refait après toute modification du code, des données, des vues ou de la sécurité.

### 2.4 Exécution sous Windows

Utiliser une base de test dédiée et vierge :

```powershell
& 'C:\odoo\venv\Scripts\python.exe' 'C:\odoo\odoo-bin' `
  -c 'C:\odoo\odoo.conf' -d ma_base_test -i sport_accreditation `
  --test-enable --test-tags /sport_accreditation `
  --stop-after-init --http-port=8079
```

### 2.5 Exécution sous Linux/macOS

```bash
./venv/bin/python ./odoo-bin -c ./odoo.conf -d ma_base_test \
  -i sport_accreditation \
  --test-enable --test-tags /sport_accreditation \
  --stop-after-init --http-port=8079
```

### 2.6 Précautions

- Ne pas lancer les tests sur une base de production ou de démonstration.
- Les tests créent et modifient des données métier.
- Sans `--with-demo`, la base est installée sans données de démonstration.
- Vérifier que Pillow est disponible.
- Conserver les logs de test en cas d'échec.

---

## 3. Recette manuelle

Les tests automatisés ne couvrent pas visuellement le PDF, le rendu de l'icône dans le navigateur, l'API HTTP réelle ni l'intégration matérielle. La recette suivante complète la couverture.

### 3.1 Installation et mise à jour

| ID | Scénario | Étapes | Attendu |
|---|---|---|---|
| INS-01 | Installation neuve | Installer sur une base vierge. | Module installé, menu **Accréditation** visible. |
| INS-02 | Installation avec démo | Nouvelle base avec `--with-demo`. | Événement `DEMO-CNS<année>`, comptes `acc.demo.*`, données cohérentes. |
| INS-03 | Mise à jour | Mettre à jour un module 1.2.1 vers 1.2.2. | Migration exécutée, version 1.2.2, données intactes. |
| INS-04 | Mise à jour répétée | Relancer `-u sport_accreditation`. | Aucun doublon, aucune erreur. |
| INS-05 | Désinstallation | Désinstaller sur une base de test. | Les tables du module sont supprimées sans casser Odoo. |

### 3.2 Icône et interface

| ID | Scénario | Étapes | Attendu |
|---|---|---|---|
| UI-01 | Icône Apps | Ouvrir les Apps. | Icône du module affichée. |
| UI-02 | Icône menu racine | Ouvrir le menu **Accréditation**. | Icône correcte, pas d'ancienne image en cache. |
| UI-03 | URL versionnée | Inspecter l'URL de l'icône. | Contient `?v=1.2.2`. |
| UI-04 | Tableau de bord | Ouvrir **Tableau de bord**. | Quatre colonnes, cartes lisibles, aucune erreur JS. |
| UI-05 | Styles | Parcourir les autres vues Odoo. | Aucun style du module ne fuit hors du tableau de bord. |
| UI-06 | Responsive | Tester une largeur réduite. | Cartes et colonnes restent utilisables. |

### 3.3 Roster provisoire et dossiers

| ID | Scénario | Étapes | Attendu |
|---|---|---|---|
| ROS-01 | Création | Créer un roster provisoire avec plusieurs lignes. | Roster en brouillon, lignes enregistrées. |
| ROS-02 | Confirmation | Cliquer sur **Confirmer la liste provisoire**. | Pré-dossiers créés/réutilisés, aucun badge. |
| ROS-03 | Quota | Dépasser le quota provisoire. | Confirmation refusée avec message. |
| DOS-01 | Documents | Ajouter et valider les pièces. | Documents validés, dates d'expiration contrôlées. |
| DOS-02 | Blocage photo | Tenter d'approuver sans photo obligatoire. | Approbation bloquée. |
| DOS-03 | Blocage document | Tenter d'approuver avec un document manquant. | Approbation bloquée. |
| DOS-04 | Éligibilité | Approuver sans éligibilité. | Approbation bloquée. |
| DOS-05 | Approbation | Compléter puis approuver. | Dossier approuvé, audit écrit. |
| DOS-06 | Refus | Refuser avec motif. | Dossier refusé, motif conservé. |

### 3.4 Roster final, quotas et remplacement

| ID | Scénario | Étapes | Attendu |
|---|---|---|---|
| FIN-01 | Confirmation finale | Confirmer une liste finale avec sélectionnés, suppléant et retiré. | Badges pour sélectionnés approuvés, aucun pour suppléant/retiré. |
| FIN-02 | Quota final | Dépasser le quota final. | Confirmation refusée. |
| FIN-03 | Promotion | Promouvoir un suppléant. | Ligne sélectionnée, badge si dossier approuvé. |
| FIN-04 | Retrait | Retirer un sélectionné. | Badge révoqué, dossier annulé, place libérée. |
| FIN-05 | Remplacement auto | Remplacer par une personne avec photo/documents complets. | Nouveau dossier approuvé, nouveau badge, ancien révoqué. |
| FIN-06 | Remplacement à instruire | Remplacer par une personne incomplète. | Nouveau dossier en attente, pas de badge immédiat. |
| FIN-07 | Ancienne version | Confirmer une nouvelle liste finale. | Ancienne liste remplacée, badges hors liste révoqués. |

### 3.5 Badges

| ID | Scénario | Étapes | Attendu |
|---|---|---|---|
| BAD-01 | Génération | Approuver un sélectionné final. | Badge créé avec numéro et token. |
| BAD-02 | Unicité | Tenter un deuxième badge actif pour la même personne. | Blocage. |
| BAD-03 | Impression | Imprimer le badge. | PDF généré, une page, QR présent. |
| BAD-04 | Remise | Cliquer sur **Remettre et activer**. | Badge actif, date et utilisateur enregistrés. |
| BAD-05 | Suspension | Suspendre avec motif. | Badge suspendu, accès refusé. |
| BAD-06 | Levée | Lever la suspension. | Badge actif. |
| BAD-07 | Révocation | Révoquer. | Badge révoqué, accès refusé. |
| BAD-08 | Réimpression | Réimprimer. | Nouveau token, ancien QR refusé, compteur incrémenté. |
| BAD-09 | Expiration | Dépasser la date de validité. | Accès refusé ; cron passe le badge en expiré. |

### 3.6 Rapport PDF et QR

| ID | Scénario | Étapes | Attendu |
|---|---|---|---|
| PDF-01 | Accents | Imprimer un badge avec accents. | Texte correct, pas de caractères illisibles. |
| PDF-02 | Pagination | Imprimer plusieurs badges. | Une page par badge, pas de page blanche finale. |
| PDF-03 | Photo | Imprimer avec et sans photo. | Photo affichée ou cadre de remplacement. |
| PDF-04 | QR | Scanner le QR avec un lecteur standard. | Token récupéré, pas une URL. |
| PDF-05 | Token masqué | Inspecter le HTML/PDF. | Token non affiché en clair. |
| PDF-06 | Zones | Vérifier les zones autorisées. | Liste cohérente avec les droits du badge. |

### 3.7 Contrôle d'accès

| ID | Scénario | Étapes | Attendu |
|---|---|---|---|
| SCN-01 | Accès autorisé | Scanner un badge actif sur une zone autorisée. | `granted`, scan créé. |
| SCN-02 | Zone interdite | Scanner sur une zone non autorisée. | `denied`, motif, scan créé. |
| SCN-03 | Badge non remis | Scanner un badge `printed`. | `denied`, motif. |
| SCN-04 | Badge suspendu | Scanner un badge suspendu. | `denied`, motif. |
| SCN-05 | Badge révoqué | Scanner un badge révoqué. | `denied`, motif. |
| SCN-06 | Badge expiré | Scanner un badge hors période. | `denied`, motif. |
| SCN-07 | Token inconnu | Scanner un token inexistant. | `denied`, motif, scan créé. |
| SCN-08 | Liste noire | Scanner une personne bloquée. | `denied`, motif. |
| SCN-09 | Anti-passback | Entrée, puis entrée sans sortie. | Deuxième entrée refusée. |
| SCN-10 | Sortie | Enregistrer une sortie puis une entrée. | Entrée autorisée. |
| SCN-11 | Journal | Consulter **Journal des scans**. | Tous les scans visibles avec motifs. |
| SCN-12 | Audit | Consulter **Journal d'audit**. | Refus journalisés, journal non modifiable. |

### 3.8 API externe

| ID | Scénario | Étapes | Attendu |
|---|---|---|---|
| API-01 | Clé absente | Appeler sans `api_key`. | `error: unauthorized`. |
| API-02 | Clé invalide | Appeler avec une mauvaise clé. | `error: unauthorized`. |
| API-03 | Zone absente | Appeler sans `zone_code`. | `error: missing_zone`. |
| API-04 | Badge absent | Appeler sans token ni numéro. | `error: missing_badge`. |
| API-05 | Zone inconnue | Envoyer un code de zone inexistant. | `error: zone_not_found`. |
| API-06 | Accès autorisé | Envoyer un badge actif et une zone autorisée. | `result: granted`, `scan_id` présent. |
| API-07 | Accès refusé | Envoyer une zone interdite. | `result: denied`, motif. |
| API-08 | Token inconnu | Envoyer un token inexistant. | `result: denied`, motif. |
| API-09 | Terminal inconnu | Envoyer un `terminal_code` inexistant. | Scan accepté, terminal non rattaché. |
| API-10 | `event_code` | Tester avec et sans `event_code`. | Zone correcte si l'événement est fourni. |
| API-11 | Journal | Consulter les scans. | Les appels API apparaissent. |
| API-12 | HTTPS | Tester en production. | Aucun appel en clair. |

### 3.9 Sécurité et rôles

| ID | Scénario | Étapes | Attendu |
|---|---|---|---|
| SEC-01 | Délégation | Se connecter comme délégation. | Seuls ses cadres sportifs sont visibles. |
| SEC-02 | Prestataire | Se connecter comme prestataire. | Seule sa société est visible. |
| SEC-03 | Prestataire - validation | Tenter de valider un document. | Refus. |
| SEC-04 | Prestataire - approbation | Tenter d'approuver un dossier. | Refus. |
| SEC-05 | Auditeur | Se connecter comme auditeur. | Lecture seule. |
| SEC-06 | Contrôleur | Se connecter comme contrôleur. | Peut scanner, ne modifie pas les dossiers. |
| SEC-07 | Responsable | Se connecter comme responsable. | Accès complet, configuration visible. |
| SEC-08 | Audit immuable | Tenter de modifier/supprimer un log. | Refus. |

### 3.10 Cron et démonstration

| ID | Scénario | Étapes | Attendu |
|---|---|---|---|
| CRN-01 | Cron actif | Vérifier l'action planifiée. | Cron quotidien présent. |
| CRN-02 | Expiration | Exécuter le cron avec un badge expiré. | Badge `expired`, audit écrit. |
| DEM-01 | Seed | Installer avec `--with-demo`. | Données et comptes créés. |
| DEM-02 | Idempotence | Relancer le seed. | Aucun doublon. |
| DEM-03 | Comptes | Se connecter avec chaque compte. | Périmètres conformes. |

---

## 4. Fiche de preuve

À remplir pour chaque campagne de recette :

| Champ | Valeur |
|---|---|
| Date | |
| Version du module | |
| Version Odoo | |
| Base de test | |
| Système d'exploitation | |
| Navigateur | |
| Testeur | |
| Tests automatisés | `__ passed, __ failed, __ errors` |
| Recette manuelle | `__ / __` |
| Anomalies ouvertes | |
| Décision | Validé / Validé avec réserves / Refusé |

---

## 5. Couverture non automatisée

Les éléments suivants doivent rester dans la recette manuelle :

- rendu visuel exact du PDF et des accents ;
- lisibilité du QR avec un lecteur réel ;
- comportement du cache navigateur pour l'icône ;
- appels HTTP réels de l'API ;
- configuration `wkhtmltopdf` ;
- droits fins des groupes sur toutes les combinaisons d'écrans ;
- intégration matérielle (imprimantes, lecteurs, tourniquets) ;
- performance sur un volume important de scans.

---

## 6. Critères de sortie

Une version est considérée comme validée lorsque :

- les 7 tests automatisés passent sans échec ;
- les scénarios critiques `INS`, `ROS`, `FIN`, `BAD`, `PDF`, `SCN`, `SEC` sont conformes ;
- l'API est testée si elle est activée ;
- aucun blocage de sécurité prestataire/auditeur n'est constaté ;
- le cron d'expiration fonctionne ;
- les données de démonstration sont absentes ou neutralisées en production ;
- la sauvegarde et la restauration ont été testées.
