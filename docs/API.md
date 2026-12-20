# API de contrôle d'accès — `sport_accreditation`

> **Version :** 1.2.2 — **Odoo 20**
>
> Ce document est destiné aux intégrateurs de terminaux, portiques, applications de contrôle ou scripts externes. Pour l'algorithme interne complet, voir [`ARCHITECTURE.md`](ARCHITECTURE.md#9-contrôle-daccès). Pour l'exploitation et la sécurité, voir [`OPERATIONS.md`](OPERATIONS.md).

---

## 1. Principe

Le module expose un endpoint JSON-RPC optionnel qui permet à un terminal externe de demander si un badge peut accéder à une zone.

Le endpoint :

- ne crée pas de session utilisateur Odoo ;
- est protégé par une **clé API** ;
- crée un enregistrement `accreditation.scan` pour chaque tentative ;
- retourne un résultat `granted` ou `denied` avec un motif ;
- ne remplace pas l'écran de contrôle Odoo, qui reste disponible.

Sans terminal externe, le module fonctionne entièrement avec l'assistant **Écran de contrôle**.

---

## 2. Route et transport

```text
POST /api/accreditation/v1/check
```

| Propriété | Valeur |
|---|---|
| Type de route Odoo | `jsonrpc` |
| Authentification Odoo | `public` |
| CSRF | désactivé |
| Méthode | `POST` |
| Format | JSON-RPC 2.0 |
| En-tête | `Content-Type: application/json` |

L'endpoint est public au sens Odoo : il ne nécessite pas de session, mais il exige la clé API dans les paramètres.

---

## 3. Authentification

La clé attendue est lue dans le paramètre système :

```text
sport_accreditation.api_key
```

Elle se configure dans **Paramètres → Accréditation → Clé API** ou via `ir.config_parameter`.

Règles :

- si le paramètre est vide, tous les appels sont refusés ;
- si la clé fournie est absente ou différente, la réponse est `unauthorized` ;
- la clé circule dans le corps de la requête ;
- utiliser HTTPS et restreindre l'accès réseau ;
- ne jamais versionner la clé dans un dépôt.

---

## 4. Requête

### 4.1 Enveloppe JSON-RPC

```json
{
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
}
```

### 4.2 Paramètres

| Paramètre | Obligatoire | Type | Description |
|---|---|---|---|
| `api_key` | Oui | string | Clé API configurée dans Odoo. |
| `zone_code` | Oui | string | Code d'une zone **active**. |
| `event_code` | Non | string | Code de l'événement ; filtre la recherche de zone. |
| `token` | Oui* | string | Token opaque du badge, tel qu'encodé dans le QR. |
| `badge_number` | Oui* | string | Numéro de badge, si le token n'est pas fourni. |
| `terminal_code` | Non | string | Code du terminal ; utilisé comme libellé et rattaché si le terminal existe. |
| `direction` | Non | string | `entry` (défaut) ou `exit`. |

\* Au moins l'un de `token` ou `badge_number` est requis. Si les deux sont fournis, **le token est prioritaire**.

### 4.3 Exemple avec numéro de badge

```json
{
  "jsonrpc": "2.0",
  "method": "call",
  "params": {
    "api_key": "VOTRE_CLE_API",
    "zone_code": "ZONE-FIELD",
    "event_code": "DEMO-CNS2026",
    "badge_number": "BAD/2026/000001",
    "direction": "entry"
  },
  "id": 2
}
```

### 4.4 Exemple cURL

```bash
curl -X POST https://odoo.example.com/api/accreditation/v1/check \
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

---

## 5. Traitement de la requête

Le contrôleur :

1. fusionne les paramètres reçus dans la requête JSON-RPC et le corps JSON ;
2. vérifie la clé API ;
3. vérifie `zone_code` et la présence d'un token ou d'un numéro de badge ;
4. recherche la zone active, avec filtre `event_code` si fourni ;
5. recherche le terminal si `terminal_code` est fourni ;
6. appelle `accreditation.scan.process_scan()` en mode `sudo()` ;
7. retourne le résultat du scan.

Le détail de la décision (état du badge, validité, droits de zone, liste noire, anti-passback) est décrit dans [`ARCHITECTURE.md`](ARCHITECTURE.md#92-algorithme-exact-de-décision).

---

## 6. Réponses

### 6.1 Accès autorisé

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

### 6.2 Accès refusé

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

Un refus métier n'est pas une erreur de transport : la réponse HTTP reste normale et `result` contient `denied`.

### 6.3 Erreurs de validation

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "ok": false,
    "error": "unauthorized",
    "message": "Clé API absente ou invalide."
  }
}
```

| `error` | Cause | Action |
|---|---|---|
| `unauthorized` | Clé absente, incorrecte, ou non configurée. | Vérifier `sport_accreditation.api_key` et la configuration du terminal. |
| `missing_zone` | `zone_code` absent ou vide. | Envoyer le code de zone. |
| `missing_badge` | Ni `token` ni `badge_number`. | Envoyer au moins l'un des deux. |
| `zone_not_found` | Aucune zone active ne correspond. | Vérifier le code, l'événement et l'état actif de la zone. |

### 6.4 Champs de réponse

| Champ | Présent | Description |
|---|---|---|
| `ok` | Toujours | `true` uniquement si le scan est accordé. |
| `result` | Scan | `granted` ou `denied`. |
| `reason` | Scan | Motif lisible du refus ; vide si accordé. |
| `scan_id` | Scan | Identifiant du scan créé. |
| `scanned_at` | Scan | Date/heure du scan. |
| `zone` | Scan | Code de la zone contrôlée. |
| `badge_number` | Scan | Numéro du badge identifié, ou `null`. |
| `partner` | Scan | Nom de la personne, ou `null`. |
| `error` | Erreur | Code d'erreur de validation. |
| `message` | Erreur | Message lisible. |

---

## 7. Effets de bord

Chaque appel qui atteint `process_scan()` crée un `accreditation.scan`, même si le badge est inconnu ou l'accès refusé.

En cas de refus, une entrée est également ajoutée au journal d'audit :

```text
Refus d'accès — <zone> : <motif>
```

Les scans accordés sont consultables dans **Accréditation → Contrôle d'accès → Journal des scans**.

---

## 8. Cas particuliers

### 8.1 Badge inconnu

Un token ou numéro inconnu produit un scan `denied` avec le motif :

```text
Token ou numéro de badge inconnu
```

Ce n'est pas une erreur `missing_badge` : la requête est bien formée, mais le badge n'existe pas.

### 8.2 Terminal inconnu

Si `terminal_code` ne correspond à aucun terminal, la valeur est conservée comme libellé (`terminal_name`) et aucun terminal n'est rattaché. Le contrôle n'est pas bloqué pour autant.

### 8.3 `event_code` absent

Si plusieurs événements utilisent le même `zone_code`, la première zone active trouvée est utilisée. Pour un environnement multi-événement, toujours envoyer `event_code`.

### 8.4 `direction`

`entry` est la valeur par défaut. Utiliser `exit` pour enregistrer une sortie, notamment avec l'anti-passback.

### 8.5 Token et numéro fournis ensemble

Le token est prioritaire. Le numéro de badge est ignoré pour la recherche du badge.

### 8.6 Badge réimprimé

Une réimpression génère un nouveau token. L'ancien QR ne fonctionne plus ; le terminal doit scanner le nouveau badge.

---

## 9. Sécurité

L'API est volontairement simple, mais elle doit être déployée avec des précautions :

- **HTTPS obligatoire** en production ;
- clé API longue et aléatoire ;
- restriction réseau aux terminaux autorisés ;
- limitation de débit au niveau du reverse proxy (non intégrée au module) ;
- rotation de la clé en cas de perte ;
- surveillance des `unauthorized` et des refus répétés ;
- aucun compte de démonstration en production ;
- ne pas exposer l'endpoint sur Internet sans nécessité.

Le module ne fournit pas :

- de signature HMAC ;
- de rotation automatique de clé ;
- de quota par terminal ;
- de page publique de vérification ;
- de certificat client.

---

## 10. Checklist d'intégration terminal

- [ ] Le terminal utilise `POST` et `Content-Type: application/json`.
- [ ] L'enveloppe JSON-RPC 2.0 est correcte.
- [ ] La clé API est configurée dans Odoo et dans le terminal.
- [ ] Le `zone_code` correspond à une zone active.
- [ ] `event_code` est envoyé si plusieurs événements existent.
- [ ] Le terminal envoie `token` ou `badge_number`.
- [ ] Le terminal envoie `direction` correctement (`entry`/`exit`).
- [ ] Le terminal gère `ok`, `result`, `reason`, `error`.
- [ ] Le terminal affiche un message lisible à l'opérateur.
- [ ] Les appels sont journalisés côté terminal.
- [ ] Une procédure de rotation de clé est définie.
- [ ] Un test d'accès autorisé, refusé et inconnu a été réalisé.
- [ ] Le test a été refait après une réimpression de badge.

---

## 11. Test manuel rapide

1. Créer un badge actif avec un droit sur une zone.
2. Récupérer son token dans **Badges**.
3. Configurer la clé API.
4. Envoyer une requête avec `zone_code` correct.
5. Vérifier `result: granted`.
6. Envoyer la même requête sur une zone non autorisée.
7. Vérifier `result: denied` et le motif.
8. Vérifier que les deux scans apparaissent dans **Journal des scans**.
9. Tester une clé incorrecte : `error: unauthorized`.
10. Tester un `zone_code` inconnu : `error: zone_not_found`.

Pour une recette complète, voir [`TESTING.md`](TESTING.md).
