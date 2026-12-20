# Exploitation et maintenance — `sport_accreditation`

> **Version :** 1.2.2 — **Odoo 20**
>
> Ce document décrit l'installation, la mise à jour, la configuration, la sauvegarde, la supervision et le dépannage du module. Pour la compréhension interne, voir [`ARCHITECTURE.md`](ARCHITECTURE.md). Pour l'utilisation fonctionnelle, voir [`USER_GUIDE.md`](USER_GUIDE.md).

---

## 1. Périmètre

Le module est une application Odoo autonome qui ajoute :

- des modèles métier d'accréditation ;
- des menus, vues, assistants et un rapport PDF ;
- un endpoint JSON-RPC optionnel pour terminaux externes ;
- des données de démonstration générées par code ;
- un cron d'expiration des badges.

Il ne dépend que de `base` et `web`. Il ne modifie pas le thème global d'Odoo et n'ajoute pas de dépendance à `mail`, Discuss ou `mgsi_test`.

---

## 2. Prérequis

| Élément | Exigence | Remarque |
|---|---|---|
| Odoo | **20.0** | Le module utilise les API Odoo 20 (`ir.access`, `models.Constraint`, `BinaryBytes`). |
| PostgreSQL | Version supportée par votre Odoo 20 | Base dédiée recommandée pour la démonstration et les tests. |
| wkhtmltopdf | Installé et configuré dans Odoo | Nécessaire pour générer les badges PDF. |
| Pillow | Fourni avec Odoo | Utilisé uniquement pour les avatars du jeu de démonstration. |
| Navigateur | Navigateur moderne | Le tableau de bord utilise une vue Kanban et du CSS standard. |
| Réseau | HTTPS en production | Obligatoire si l'API de contrôle est exposée à des terminaux. |

Le dossier d'addons doit contenir le module sous le nom exact `sport_accreditation`, et c'est **le dossier parent** qui doit être déclaré dans `addons_path`.

Exemple :

```ini
[options]
addons_path = C:\odoo\addons,C:\odoo\custom_addons
```

---

## 3. Installation

### 3.1 Nouvelle base sans démonstration

```powershell
& 'C:\odoo\venv\Scripts\python.exe' 'C:\odoo\odoo-bin' `
  -c 'C:\odoo\odoo.conf' -d ma_base -i sport_accreditation `
  --stop-after-init
```

Puis démarrer Odoo et vérifier que l'application **Accréditation** apparaît dans les Apps et dans la barre de menus.

### 3.2 Nouvelle base avec démonstration

Utiliser une **base dédiée** et le drapeau `--with-demo` :

```powershell
& 'C:\odoo\venv\Scripts\python.exe' 'C:\odoo\odoo-bin' `
  -c 'C:\odoo\odoo.conf' -d ma_base_demo -i sport_accreditation `
  --with-demo --stop-after-init
```

Le seed de démonstration est exécuté par `post_init_hook` uniquement lorsque le drapeau démo du module est actif. Il crée l'événement `DEMO-CNS<année>`, les comptes `acc.demo.*` et les scénarios associés.

### 3.3 Installation depuis l'interface

1. Mettre à jour la liste des applications.
2. Rechercher **Système d'Accréditation**.
3. Installer le module.
4. Pour une démonstration, préférer une nouvelle base installée avec `--with-demo`.

### 3.4 Ajouter la démonstration à une base existante

Sur une base de **test ou de démonstration uniquement** :

```powershell
& 'C:\odoo\venv\Scripts\python.exe' 'C:\odoo\odoo-bin' shell `
  -c 'C:\odoo\odoo.conf' -d ma_base
```

Puis :

```python
from odoo.addons.sport_accreditation.demo.seed import seed_demo_data

seed_demo_data(env)
env.cr.commit()
```

Le seed est idempotent au niveau global : si un événement `DEMO-CNS...` existe déjà, il ne recrée rien. Il ne répare pas un jeu partiellement présent.

---

## 4. Mise à jour du module

### 4.1 Procédure recommandée

1. **Sauvegarder** la base et le filestore.
2. Tester la mise à jour sur une copie de la base.
3. Mettre à jour le code du module.
4. Redémarrer Odoo.
5. Mettre à jour le module :

```powershell
& 'C:\odoo\venv\Scripts\python.exe' 'C:\odoo\odoo-bin' `
  -c 'C:\odoo\odoo.conf' -d ma_base -u sport_accreditation `
  --stop-after-init
```

6. Vérifier les logs, l'icône, le tableau de bord, un dossier, un badge et un scan.
7. Vérifier la version du module dans les Apps ou dans la fiche technique.

### 4.2 Migrations présentes

| Version | Migration | Effet |
|---|---|---|
| 1.1.0 | `migrations/1.1.0/post-migrate.py` | Reconstruit l'attachment `web_icon_data` du menu racine. |
| 1.2.0 | `migrations/1.2.0/post-migrate.py` | Réapplique l'icône et son URL versionnée. |
| 1.2.2 | `migrations/1.2.2/post-migrate.py` | Réapplique l'URL `?v=1.2.2` et rafraîchit l'icône du menu. |

Les migrations ne modifient pas les données métier. Elles concernent l'icône et son cache.

### 4.3 Après une mise à jour

- Vérifier que l'URL de l'icône contient bien `?v=1.2.2`.
- Vérifier que le menu racine affiche la bonne icône.
- Vérifier qu'un badge existant s'imprime toujours et que son QR est lisible.
- Vérifier que les scans et le cron fonctionnent.
- Vérifier les droits des groupes si de nouvelles données ont été ajoutées.

---

## 5. Configuration

Les paramètres sont accessibles dans **Paramètres → Accréditation** ou via `ir.config_parameter`.

| Clé | Rôle | État dans 1.2.2 |
|---|---|---|
| `sport_accreditation.default_event_id` | Événement présélectionné | Stocké et exposé ; pas encore appliqué automatiquement comme domaine de vue. |
| `sport_accreditation.enable_anti_passback` | Active l'anti-passback | Utilisé par le contrôle d'accès. |
| `sport_accreditation.api_key` | Clé du endpoint externe | Utilisé par l'API ; si vide, l'API refuse tous les appels. |
| `sport_accreditation.retention_days` | Durée de conservation (jours) | Stocké ; aucun cron de purge n'est encore implémenté. |

### 5.1 Clé API

Pour un terminal externe :

1. générer une valeur aléatoire longue, par exemple avec Python :

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

2. la saisir dans **Paramètres → Accréditation → Clé API** ;
3. la configurer dans le terminal ;
4. ne jamais la committer dans un dépôt ;
5. la faire transiter uniquement en HTTPS.

Sans clé configurée, l'endpoint retourne `unauthorized`.

### 5.2 Anti-passback

À activer uniquement si les terminaux envoient correctement les entrées **et** les sorties. Le contrôle compare le dernier scan accordé pour le même badge et la même zone. Une entrée successive sans sortie est refusée.

### 5.3 Paramètres non encore actifs

`default_event_id` et `retention_days` sont présents dans l'interface et la base, mais ne doivent pas être présentés comme des automatismes opérationnels :

- les vues ne filtrent pas encore automatiquement sur l'événement par défaut ;
- aucun cron ne purge les scans ou l'audit selon `retention_days`.

Ces limites sont détaillées dans [`ARCHITECTURE.md`](ARCHITECTURE.md#17-points-dattention-et-limites-connues).

---

## 6. Exploitation courante

### 6.1 Cron d'expiration

Le cron `Accréditation : expiration des badges` :

- s'exécute **une fois par jour** ;
- utilise l'utilisateur `base.user_root` ;
- appelle `model._cron_expire_badges()` ;
- passe en `expired` les badges actifs dont `valid_to` est dépassé ;
- écrit une entrée d'audit par badge expiré.

Vérifier dans **Paramètres → Technique → Automatisation → Actions planifiées** que le cron est actif. En cas d'échec, consulter les logs Odoo et relancer manuellement après correction.

### 6.2 Séquences

| Séquence | Format | Usage |
|---|---|---|
| `accreditation.dossier` | `DOS/<année>/00001` | Référence d'un dossier. |
| `accreditation.badge` | `BAD/<année>/000001` | Numéro d'un badge. |

Les séquences sont sans société (`company_id = False`) pour rester simples dans le cadre du projet.

### 6.3 Données de démonstration

Le seed crée un jeu complet mais ne doit pas être utilisé comme données de production. Pour le réinitialiser, le plus sûr est de restaurer une base de démonstration dédiée ou de recréer une base avec `--with-demo`.

### 6.4 Tableau de bord

Les compteurs du tableau de bord sont **globaux**, tous événements confondus. Il n'existe pas encore de filtre par événement dans la vue SQL. Pour une analyse par événement, utiliser les vues liste et les filtres standard.

---

## 7. Sauvegarde et restauration

### 7.1 Éléments à sauvegarder

| Élément | Contenu |
|---|---|
| Base PostgreSQL | Dossiers, badges, scans, paramètres, utilisateurs, audit. |
| Filestore Odoo | Photos, documents joints, pièces justificatives, icône du menu. |
| Configuration Odoo | `odoo.conf`, `addons_path`, paramètres système. |

Le QR est calculé à la volée : il n'a pas besoin d'être sauvegardé séparément. En revanche, les photos et documents joints vivent dans le filestore.

### 7.2 Sauvegarde

Exemple PostgreSQL :

```bash
pg_dump -Fc -d ma_base -f ma_base.dump
```

Sauvegarder également le répertoire :

```text
<data_dir>/filestore/ma_base/
```

Pour une sauvegarde cohérente, arrêter Odoo ou utiliser la procédure de sauvegarde recommandée par votre infrastructure.

### 7.3 Restauration

1. Restaurer la base dans une base de test.
2. Restaurer le filestore correspondant.
3. Démarrer Odoo avec la configuration pointant vers la base restaurée.
4. Vérifier un dossier avec document, un badge avec photo et le rapport PDF.

Ne jamais écraser directement la base de production sans sauvegarde vérifiée.

---

## 8. Sécurité en production

### 8.1 Accès à Odoo

- Utiliser HTTPS.
- Appliquer le moindre privilège : les comptes de démonstration ne doivent pas être conservés en production.
- Réserver le groupe **Responsable accréditation** aux administrateurs fonctionnels.
- Utiliser des comptes nominatifs ; ne pas partager un compte agent.
- Vérifier les comptes prestataires et leur rattachement à la bonne société.
- L'auditeur doit rester en lecture seule.

### 8.2 API de contrôle

- Exposer l'endpoint uniquement derrière un reverse proxy HTTPS.
- Restreindre l'accès réseau aux adresses des terminaux.
- Ajouter une limitation de débit au niveau du proxy : elle n'est pas intégrée au module.
- Faire tourner la clé API en cas de perte ou de changement de prestataire.
- Surveiller les réponses `unauthorized` et les refus répétés.
- Ne pas exposer l'endpoint publiquement sans nécessité.

### 8.3 Données personnelles

Le module stocke des photos, pièces d'identité, badges, scans et motifs de refus. Prévoir :

- une politique de conservation et de suppression ;
- un accès restreint aux documents ;
- une procédure de réponse aux demandes d'accès ou de suppression ;
- la suppression des données de démonstration avant mise en production.

`retention_days` existe mais n'est pas encore appliqué automatiquement : la purge doit être opérée manuellement ou via un futur cron.

### 8.4 Journal d'audit

Le journal est non modifiable et non supprimable via l'ORM. Il doit être sauvegardé avec la base. Une modification SQL directe reste techniquement possible : restreindre les accès PostgreSQL aux administrateurs.

---

## 9. Supervision

Surveiller au minimum :

- les erreurs Odoo dans les logs ;
- l'exécution quotidienne du cron d'expiration ;
- les échecs de génération PDF ;
- les scans refusés anormalement nombreux ;
- les appels API `unauthorized` ou `zone_not_found` ;
- l'espace disque du filestore (photos et documents) ;
- la cohérence des compteurs du tableau de bord.

Les scans et les décisions d'accréditation sont consultables dans **Accréditation → Contrôle d'accès → Journal des scans** et **Accréditation → Reporting et audit → Journal d'audit**.

---

## 10. Dépannage

### Le module n'apparaît pas dans les Apps

- Vérifier que le dossier s'appelle exactement `sport_accreditation`.
- Vérifier que `addons_path` pointe sur le **dossier parent**.
- Redémarrer Odoo.
- Mettre à jour la liste des applications.
- Vérifier les logs au démarrage.

### La mise à jour ne change pas la version

- Vérifier que le module est bien installé.
- Relancer avec `-u sport_accreditation`.
- Vérifier les droits PostgreSQL.
- Consulter les logs de migration.

### L'icône reste l'ancienne

- Vérifier l'URL `.../icon.png?v=1.2.2`.
- Mettre à jour le module.
- Vider le cache du navigateur ou tester en navigation privée.
- Vérifier que `refresh_module_icon()` et la migration 1.2.2 ont été exécutés.
- Ne pas modifier `static/description/icon.png` pour corriger un problème de cache.

### Le PDF du badge est vide, décalé ou mal encodé

- Vérifier `wkhtmltopdf` et son chemin dans Odoo.
- Vérifier que le rapport utilise bien le conteneur `article`.
- Vérifier qu'il n'y a qu'une page par badge et pas de page blanche finale.
- Tester avec un badge simple, puis avec photo et accents.
- Vérifier les logs du serveur de rapport.

### Le QR ne fonctionne pas

- Vérifier que le badge possède un token.
- Vérifier que le QR est bien présent dans le PDF.
- Scanner le QR avec un lecteur standard et saisir le token dans **Écran de contrôle**.
- Vérifier que le badge est `active` et que la zone est autorisée.
- En cas de réimpression, utiliser le **nouveau** token : l'ancien est invalidé.

### L'API retourne `unauthorized`

- Vérifier que `sport_accreditation.api_key` est renseigné.
- Vérifier que la clé envoyée est identique, sans espace parasite.
- Vérifier que le paramètre est bien lu dans la base utilisée.
- Vérifier que l'appel utilise bien `POST` et `Content-Type: application/json`.

### L'API retourne `zone_not_found`

- Vérifier `zone_code`.
- Vérifier que la zone est active.
- Vérifier `event_code` si plusieurs événements utilisent le même code de zone.
- Vérifier que la zone appartient à l'événement attendu.

### Un scan est refusé

Lire le motif retourné :

- badge inconnu ou token invalide ;
- badge non imprimé, non remis, suspendu, révoqué, expiré ou remplacé ;
- badge hors période ;
- zone non autorisée ;
- personne en liste noire ;
- anti-passback : entrée déjà enregistrée sans sortie.

### Un prestataire ne peut pas approuver un dossier

C'est le comportement attendu. Un prestataire peut déposer des pièces, mais la validation des documents et l'approbation du dossier sont réservées aux agents/responsables. Voir [`ARCHITECTURE.md`](ARCHITECTURE.md#103-protections-python-complémentaires).

### Les tests échouent

- Utiliser une base de test dédiée et vierge.
- Ne pas lancer les tests sur la base de démonstration ou de production.
- Vérifier les dépendances Python, notamment Pillow.
- Vérifier que le module est installé avec `--test-enable` et le bon tag.
- Consulter [`TESTING.md`](TESTING.md).

---

## 11. Checklist de mise en production

- [ ] Base et filestore sauvegardés.
- [ ] Module installé ou mis à jour sur une copie de la base.
- [ ] Version 1.2.2 vérifiée.
- [ ] Icône et URL versionnée vérifiées.
- [ ] `wkhtmltopdf` testé avec un badge réel.
- [ ] QR testé avec l'assistant de contrôle.
- [ ] Clé API générée et stockée hors dépôt.
- [ ] Endpoint API restreint par HTTPS et pare-feu.
- [ ] Comptes de démonstration supprimés ou désactivés.
- [ ] Groupes et comptes prestataires vérifiés.
- [ ] Cron d'expiration actif.
- [ ] Politique de conservation des données définie.
- [ ] Sauvegarde et restauration testées.
- [ ] Recette manuelle réalisée selon [`TESTING.md`](TESTING.md).
