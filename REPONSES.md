# REPONSES — Projet NetOps Atlas (E74)

## Niveau 0 : Découverte avec Postman

### 1. Méthode HTTP pour obtenir le jeton (pourquoi pas GET ?)
La méthode utilisée est **POST**. On n'utilise pas **GET** car POST sert à créer une ressource temporaire (le jeton) et à envoyer les identifiants de manière sécurisée (en-tête `Authorization`), alors que GET est réservé à la lecture seule et expose les paramètres dans l'URL.

### 2. En-tête du jeton et expiration
Le jeton est envoyé dans l'en-tête **`X-Auth-Token`**. Quand il expire, l'API renvoie **`401 Unauthorized`** : il faut refaire un `POST` sur `/dna/system/api/v1/auth/token` pour obtenir un nouveau jeton.

### 3. Nombre d'équipements et statut
Le campus compte **4 équipements** (Cisco Catalyst 9000V, modèle `C9KV-UADP-8P`) :
- `10.10.20.175` (`sw1`) — Reachable
- `10.10.20.176` — Reachable
- `10.10.20.177` — Reachable
- `10.10.20.178` — Reachable

**Aucun équipement n'est injoignable** (`"reachabilityStatus": "Reachable"`).

### 4. Code renvoyé sans jeton
Code **`401 Unauthorized`** (`"message": "Unauthorized"`) : la requête n'est pas authentifiée (jeton manquant, invalide ou expiré).

### 5. Signification des codes HTTP
- **200 OK** : requête réussie, données renvoyées.
- **201 Created** : ressource créée avec succès.
- **204 No Content** : requête réussie, aucun corps de réponse.
- **401 Unauthorized** : authentification manquante ou échouée.
- **404 Not Found** : ressource ou URL introuvable.

### 6. Clé JSON des équipements et 3 champs
La clé qui contient le tableau des équipements est **`"response"`**.
Trois exemples de champs : `"hostname"`, `"managementIpAddress"`, `"softwareType"`.

### Preuve : requête réussie partie par partie (`Obtenir un jeton`)
- **Méthode :** `POST`
- **URL :** `https://sandboxdnac.cisco.com/dna/system/api/v1/auth/token`
- **En-têtes :** `Authorization: Basic <base64>` (devnetuser / Cisco123!), `Content-Type: application/json`
- **Code de retour :** `200 OK`
- **Corps (JSON) :**

  ```json
  {
    "Token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
  }
  ```

---

## Niveau 1 : Premier script Python : l'inventaire

### 1. Rôle de `timeout`
Il fixe une durée maximale d'attente (en secondes) pour la réponse du serveur. Sans lui, le script peut rester bloqué indéfiniment si la sandbox ne répond plus.

### 2. Rôle de `raise_for_status()`
Elle vérifie le code HTTP de la réponse : en cas de succès (`2xx`), elle ne fait rien ; en cas d'erreur (`4xx` ou `5xx`, comme le `401` obtenu avec un faux mot de passe), elle lève une exception (`HTTPError`) pour arrêter le script et afficher un message d'erreur clair.

### 3. Pourquoi utiliser `.env` pour les mots de passe ?
Pour ne jamais exposer les identifiants dans le code ni les publier dans Git (`.env` est ignoré par `.gitignore`), et pour pouvoir modifier la configuration facilement sans toucher au code Python.

### 4. Risque de `verify=False` en production
Désactiver la vérification du certificat TLS/SSL expose aux attaques *Man-in-the-Middle* : un attaquant peut se faire passer pour le serveur avec un faux certificat et intercepter les identifiants et le jeton.


## Niveau 2 · Superviser le campus

### 1. Les trois ressources renvoient-elles la même structure JSON ? Laquelle est la plus difficile à lire, et pourquoi ?
Non, les trois ressources ne renvoient pas exactement la même structure JSON :
- **`/dna/intent/api/v1/network-health`** renvoie une liste d'objets simples dans `response`, contenant des champs plats (comme `healthScore`).
- **`/dna/intent/api/v1/issues`** renvoie une liste d'incidents dans `response` avec des champs directs (`name`, `priority`, `status`, etc.).
- **`/dna/intent/api/v1/client-health`** est **la plus difficile à lire**, car sa structure est **fortement imbriquée** : la clé `response` contient une liste de sites, chaque site contient une liste `scoreDetail`, et chaque élément contient la catégorie (`ALL`, `WIRED`, `WIRELESS`), le `clientCount` et le `scoreValue` (avec parfois la valeur spéciale `-1` lorsqu'aucun client n'est connecté, ce qui oblige à ajouter un test particulier dans le code).

### 2. Votre rapport compte combien de requêtes ? Comment le rendre plus rapide s'il fallait le lancer toutes les 5 minutes ?
Notre script `sante.py` effectue **5 requêtes HTTP** au total à chaque exécution :
1. `POST` d'authentification (`jeton()`) pour obtenir le token.
2. `GET /dna/intent/api/v1/network-device` (`equipements()`).
3. `GET /dna/intent/api/v1/network-health`.
4. `GET /dna/intent/api/v1/client-health`.
5. `GET /dna/intent/api/v1/issues`.

Pour le rendre plus rapide en exécution toutes les 5 minutes :
- **Réutiliser le token** (`jeton()`) tant qu'il n'est pas expiré au lieu de se réauthentifier à chaque lancement.
- **Exécuter les 4 requêtes `GET` en parallèle** (avec `concurrent.futures.ThreadPoolExecutor` ou `asyncio` / `aiohttp`).
- **Utiliser une session HTTP persistante** (`requests.Session()`) pour éviter de rouvrir une connexion TLS à chaque appel.
- **Limiter / filtrer les résultats** côté API (paramètres de requête, pagination) ou mettre en cache les données qui changent peu (comme l'inventaire des équipements).

### 3. Comparez avec la supervision SNMP : qu'apporte un contrôleur comme Catalyst Center ?
- **Vue centralisée et corrélée** : alors que SNMP interroge chaque équipement un par un (polling / traps), Catalyst Center centralise les données de tout le campus via une seule API REST et calcule des **scores de santé globaux** (réseau, clients filaires/Wi-Fi).
- **Données structurées et modernes** : les réponses sont en **JSON** via HTTP/HTTPS, beaucoup plus faciles à exploiter dans un script Python que les MIB/OID SNMP.
- **Diagnostic et priorisation intégrés** : les incidents sont déjà détectés, corrélés et classés par priorité (`P1`, `P2`, `P3`), alors qu'avec SNMP l'équipe doit souvent créer ses propres règles de corrélation à partir de traps bruts.
- **Sécurité et automatisation** : l'accès est sécurisé par authentification à jeton (et HTTPS) et ouvre la voie à l'automatisation (vérifications, remédiation), là où SNMPv1/v2c est limité et peu sécurisé.

### Remarque sur la preuve `SEUIL_SANTE = 100`
En mode réel (`PLAN_B=0`), la sandbox Catalyst Center retourne un score de santé de `100` (aucun client ni incident). Avec `SEUIL_SANTE = 100`, la condition `100 < 100` est fausse et aucune alerte ne se déclenche. Le déclenchement de l'alerte a donc été prouvé :
- en mode réel (`PLAN_B=0`) avec `SEUIL_SANTE = 101` (`captures/niveau2_seuil_101_reel.png`),
- et en mode secours (`PLAN_B=1`) avec `SEUIL_SANTE = 100` (`captures/niveau2_seuil_100_planb.png`), où le score réseau est de `75`, un équipement est injoignable (`atlas-acc-02`) et deux incidents `P1`/`P2` sont actifs.


## Niveau 3 . Configurer un routeur IOS XE par API

## 1. Lancez `creer` deux fois. Quels codes HTTP obtenez-vous, et pourquoi sont-ils différents ?

* **Observation réelle (mode Plan B – capture `captures/niveau3_creer_verifier_supprimer.png` / test double exécution) :**
  En mode `PLAN_B=1` (utilisé car RESTCONF renvoie `404 Not Found` sur la sandbox), les deux exécutions de `python routeur.py creer` renvoient toutes les deux :
  `Loopback174 : créée (HTTP 201) [MODE PLAN B]`
  Cela est normal car le script en mode simulation ne conserve pas d'état entre deux exécutions.

* **Comportement attendu en mode réel (RESTCONF `PUT` sur IOS XE) :**
  * **1re exécution : `201 Created`** — l'interface `Loopback174` n'existait pas encore sur le routeur, elle est donc créée.
  * **2e exécution : `204 No Content`** — l'interface `Loopback174` existe déjà. La méthode `PUT` étant **idempotente**, elle met à jour / remplace la ressource existante sans renvoyer de corps de réponse.

---

## 2. PUT, PATCH ou POST pour créer une interface : quelle différence ?

* **`PUT` (Créer ou remplacer – idempotent) :**
  Cible l'URI exacte de l'interface (`.../ietf-interfaces:interfaces/interface=Loopback174`). Si l'interface n'existe pas, elle est créée (`201 Created`) ; si elle existe déjà, elle est entièrement remplacée (`204 No Content`). Répéter la requête produit toujours le même état final.
* **`PATCH` (Modifier partiellement) :**
  Permet de ne modifier que certains attributs de l'interface (ex. uniquement `description`) sans toucher aux autres paramètres déjà configurés (`ip`, `enabled`, etc.).
* **`POST` (Créer une ressource enfant – non idempotent) :**
  Cible la collection parente (`.../ietf-interfaces:interfaces`). Il sert à créer une nouvelle entrée ; s'il est exécuté une seconde fois avec le même identifiant d'interface, il échoue généralement avec un code de conflit (`409 Conflict`).

Dans le projet Atlas, **`PUT`** est choisi afin de cibler explicitement `Loopback174` et de garantir l'idempotence du script.

---

## 3. Comparez la Loopback lue en RESTCONF (JSON) et en NETCONF (XML) : est-ce le même modèle YANG ?

**Oui, il s'agit exactement du même modèle YANG** (`ietf-interfaces` combiné à `ietf-ip`).

En comparant la réponse RESTCONF (`JSON`, lue via `python routeur.py lire` / `planb/restconf_interfaces.json`) et la réponse NETCONF (`XML`, lue via `python routeur.py netconf`), on retrouve exactement les mêmes champs et la même hiérarchie de données :
* `name`
* `description`
* `type` (`iana-if-type:softwareLoopback`)
* `enabled`
* `ietf-ip:ipv4` (`address` -> `ip`, `netmask`)

La seule différence réside dans **l'encodage** et **le protocole de transport** :
* **RESTCONF** : format **JSON** sur **HTTPS** (port `443`).
* **NETCONF** : format **XML** sur **SSH** (port `830`).

---

## 4. Connectez-vous en SSH au routeur et tapez `show running-config interface Loopback174` : que voyez-vous ?

* **Observation réelle (capture `captures/niveau3_ssh.png`) :**
  La connexion SSH vers `devnetsandboxiosxec8k.cisco.com` (port `22`) atteint bien le routeur Catalyst 8000v, mais l'authentification échoue systématiquement avec `AuthenticationException: Authentication failed` malgré les identifiants exacts affichés dans `Access Details` de la sandbox DevNet (`elhachmi` / mot de passe fourni). Le test a été effectué avec `ssh` natif (CMD et terminal VS Code) ainsi qu'avec Python `paramiko` (`getpass`).

* **Résultat attendu sur le routeur réel :**
  * Comme l'action `creer` a été exécutée en mode `PLAN_B=1` (aucune modification envoyée au routeur réel), l'interface `Loopback174` n'existe pas dans la configuration active : la commande `show running-config interface Loopback174` renverrait `% Invalid input detected at '^' marker.` (ou une sortie vide).
  * Si `creer` avait pu s'exécuter en mode réel (`PLAN_B=0`), le routeur afficherait :
    ```text
    interface Loopback174
     description Projet Atlas - etudiant E74
     ip address 10.10.174.1 255.255.255.0
    ```


    ## Niveau 4 — Datacenter SDN avec ACI

1. **Lancer `deployer` deux fois :**
   Les deux exécutions retournent `Atlas-E74 : déployé (HTTP 200)` sans erreur ni doublon. C'est une qualité appelée **idempotence** : on décrit un état souhaité (déclaratif), et si les objets existent déjà avec les mêmes paramètres, l'APIC ne crée rien de nouveau.

2. **EPG fournisseur/consommateur et flux HTTP :**
   - L'EPG **`db`** fournit (`fvRsProv`) le contrat `web-vers-db`.
   - L'EPG **`web`** consomme (`fvRsCons`) le contrat `web-vers-db`.
   - Un flux **HTTP** (TCP 80 ou 443) de `web` vers `db` est **bloqué**, car le contrat n'autorise que le filtre `postgresql` (TCP port `5432`) et ACI bloque tout le reste par défaut.

3. **Lien entre l'interface web de l'APIC et le JSON :**
   Chaque dossier/objet visible dans l'interface graphique (`Tenant`, `Application Profiles`, `Bridge Domains`, `VRFs`, `Contracts`) correspond directement à une classe et un objet de notre modèle JSON (`fvTenant`, `fvAp`, `fvAEPg`, `fvBD`, `fvCtx`, `vzBrCP`, etc.). L'interface web n'est qu'une vue graphique de l'arbre d'objets (DIT) de l'APIC.

4. **Comparaison avec le Niveau 3 :**
   Au Niveau 3 (IOS XE), on configure un équipement précis (approche impérative/unitaire). Ici (ACI), on décrit une **intention** réseau globale (application, EPGs, contrat autorisé) au contrôleur APIC, qui se charge ensuite de traduire et pousser la configuration sur l'ensemble du datacenter.