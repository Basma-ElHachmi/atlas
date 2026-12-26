import argparse
import os

import commun
import inventaire
import sante
import routeur
import datacenter

ETUDIANT = os.getenv("ETUDIANT", "E74")
TENANT = f"Atlas-{ETUDIANT}"


def cmd_inventaire(args):
    """Lance l'inventaire du niveau 1."""
    inventaire.principal()


def cmd_sante(args):
    """Génère le rapport de santé du niveau 2."""
    sante.principal()


def cmd_deployer(args):
    """Crée la Loopback du routeur et le tenant ACI, puis vérifie les deux."""
    print(f"Déploiement de l'application de l'étudiant {ETUDIANT}")

    # 1/3 Routeur (Loopback)
    lb = routeur.nom_loopback()
    try:
        routeur.creer()
        print(f"1/3 Routeur      : {lb} créée")
    except Exception as e:
        print(f"1/3 Routeur      : erreur ({e})")

    # 2/3 Datacenter (Tenant ACI) — vérification avant création
    session = None
    try:
        session = datacenter.connexion()
        tenants_existants = datacenter.lister_tenants(session)
        deja_la = TENANT in tenants_existants
        datacenter.deployer(session)
        statut_aci = "déjà là" if deja_la else "créé"
        print(f"2/3 Datacenter   : {TENANT} {statut_aci}")
    except Exception as e:
        print(f"2/3 Datacenter   : erreur ({e})")

    # 3/3 Vérification
    print("3/3 Vérification :")
    try:
        routeur.verifier()
    except Exception as e:
        print(f"  - Routeur : erreur ({e})")

    if session is not None:
        try:
            datacenter.verifier(session)
        except Exception as e:
            print(f"  - Datacenter : erreur ({e})")


def cmd_etat(args):
    """Indique si la Loopback et le tenant ACI sont présents."""
    lb = routeur.nom_loopback()
    print(f"=== État de l'infrastructure ({ETUDIANT}) ===")

    print(f"--- Routeur ({lb}) ---")
    try:
        routeur.verifier()
    except Exception as e:
        print(f"Non vérifié / absent : {e}")

    print(f"--- Datacenter ({TENANT}) ---")
    try:
        s = datacenter.connexion()
        datacenter.verifier(s)
    except Exception as e:
        print(f"Non vérifié / absent : {e}")


def cmd_nettoyer(args):
    """Supprime la Loopback et le tenant ACI (idempotent)."""
    lb = routeur.nom_loopback()
    print(f"=== Nettoyage de l'infrastructure ({ETUDIANT}) ===")

    try:
        routeur.supprimer()
        print(f"1/2 Routeur    : {lb} supprimée (ou déjà absente)")
    except Exception as e:
        print(f"1/2 Routeur    : erreur ({e})")

    try:
        s = datacenter.connexion()
        datacenter.supprimer(s)
        print(f"2/2 Datacenter : {TENANT} supprimé (ou déjà absent)")
    except Exception as e:
        print(f"2/2 Datacenter : erreur ({e})")


def main():
    parser = argparse.ArgumentParser(
        description="Outil unique d'orchestration du Projet Atlas (Niveaux 1 à 5)."
    )
    subparsers = parser.add_subparsers(
        dest="commande", required=True, help="Commandes disponibles"
    )

    p_inv = subparsers.add_parser("inventaire", help="Afficher l'inventaire du niveau 1")
    p_inv.set_defaults(func=cmd_inventaire)

    p_san = subparsers.add_parser("sante", help="Générer le rapport de santé du niveau 2")
    p_san.set_defaults(func=cmd_sante)

    p_dep = subparsers.add_parser(
        "deployer", help="Créer la Loopback et le tenant ACI, puis vérifier"
    )
    p_dep.set_defaults(func=cmd_deployer)

    p_eta = subparsers.add_parser(
        "etat", help="Indiquer si la Loopback et le tenant ACI sont présents"
    )
    p_eta.set_defaults(func=cmd_etat)

    p_net = subparsers.add_parser(
        "nettoyer", help="Supprimer la Loopback et le tenant ACI"
    )
    p_net.set_defaults(func=cmd_nettoyer)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()