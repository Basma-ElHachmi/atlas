# Projet Atlas — Outil unique (`atlas.py`)

Outil en ligne de commande réunissant les scripts des niveaux 1 à 4 du projet Atlas.

## Installation

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
## Configuration (.env)
Copiez .env.exemple en .env et renseignez vos identifiants :

ETUDIANT : votre identifiant étudiant (ex: E74)

DNAC_URL, DNAC_USER, DNAC_PASSWORD : Catalyst Center Always-On

XE_HOST, XE_USER, XE_PASSWORD : Catalyst 8000 Always-On

APIC_URL, APIC_USER, APIC_PASSWORD : ACI Simulator Always-On

PLAN_B : 0 pour les sandboxes réelles, 1 pour utiliser les réponses enregistrées du dossier planb/

Important : Ne jamais publier le fichier .env ni les fichiers générés dans Git.

## Exemples de commandes
PowerShell
python atlas.py -h           # Afficher l'aide
python atlas.py inventaire   # Afficher l'inventaire (niveau 1)
python atlas.py sante        # Générer le rapport de santé (niveau 2)
python atlas.py deployer     # Créer la Loopback et le tenant ACI, puis vérifier
python atlas.py etat         # Indiquer si la Loopback et le tenant sont présents
python atlas.py nettoyer     # Supprimer la Loopback et le tenant ACI

## Mode Plan B
Si les sandboxes Cisco ne sont pas disponibles (ou en mode hors-ligne), mettez PLAN_B=1 dans le fichier .env. L'outil utilisera automatiquement les réponses enregistrées dans le dossier planb/.

## Panne de la sandbox constatée (Mode Plan B utilisé)
Équipement concerné : Catalyst 8000 Always-On (devnetsandboxiosxec8k.cisco.com).

Niveaux concernés :

Niveau 3 (routeur.py) : effectué en mode PLAN_B=1 suite à l'indisponibilité de RESTCONF.

Niveau 5 (atlas.py) : la partie Datacenter ACI (datacenter.py) a été testée en réel (PLAN_B=0), et la validation complète de bout en bout (incluant Loopback174) a été effectuée en PLAN_B=1.

Date : 26/12/2026

Message d'erreur : HTTP 404 Not Found (404 Client Error: Not Found for url: https://devnetsandboxiosxec8k.cisco.com/restconf/data/ietf-interfaces:interfaces).

Preuves : voir les captures dans captures/niveau5_aide_et_deployer_live.png (mode réel ACI) et captures/niveau5_tests_planb.png (tests complets PLAN_B=1).

Note sur l'idempotence (Mode Plan B) : L'idempotence réelle (« déjà là ») a bien été validée sur la sandbox ACI réelle (voir `captures/niveau5_aide_et_deployer_live.png`, qui affiche `2/3 Datacenter : Atlas-E74 déjà là`). En `PLAN_B=1`, le script lit des réponses statiques du dossier `planb/` et ne conserve pas d'état, c'est pourquoi il affiche « créé » même à la deuxième exécution de `deployer`.


Mise à jour du 30/12/2026 (Validation LIVE) : La sandbox Catalyst 8000 est redevenue opérationnelle. L'ensemble des tests du Niveau 3 (creer HTTP 201, vérification SSH show running-config interface Loopback174, verifier RESTCONF et netconf sur le port 830) a été validé en mode réel (PLAN_B=0). Preuve : captures/niveau3_réel_complet.png.


## Démonstration vidéo (Mode réel — `PLAN_B=0`)

* **Lien de la vidéo (Google Drive) :** [Voir la démonstration complète](https://drive.google.com/file/d/1pPEL6VOCI84hwY2p36nZbto5eBaDxNCw/view?usp=sharing)
* **Date d'enregistrement :** 30/12/2026
* **Environnement :** Exécution réelle (`PLAN_B=0`) simultanément sur Cisco Catalyst 8000v Always on (RESTCONF) et Cisco ACI Simulator Always-On (APIC).
* **Séquence démontrée :**
  1. Présentation du dépôt GitHub (`README.md`, `reponses.md`, `captures/`)
  2. `python atlas.py etat` (état initial avant déploiement)
  3. `python atlas.py deployer` (déploiement complet de `Loopback174` et du tenant `Atlas-E74`)
  4. `python atlas.py deployer` (vérification de l'idempotence : `Atlas-E74 déjà là`)
  5. `python atlas.py etat` (vérification post-déploiement)
  6. `python atlas.py nettoyer` (nettoyage complet : HTTP 204 / HTTP 200)