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