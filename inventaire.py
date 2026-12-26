import csv
import requests
from commun import DELAI, PLAN_B, VERIFIER_TLS, executer, param, planb


def jeton():
  """Demande un jeton d'authentification à Catalyst Center."""
  if PLAN_B:
    return "token-plan-b"
  r = requests.post(
      f"{param('DNAC_URL')}/dna/system/api/v1/auth/token",
      auth=(param("DNAC_USER"), param("DNAC_PASSWORD")),
      verify=VERIFIER_TLS,
      timeout=DELAI,
  )
  r.raise_for_status()
  return r.json()["Token"]


def lire(chemin, token, fichier_planb=None):
  """Envoie un GET avec X-Auth-Token et renvoie la liste dans 'response'."""
  if PLAN_B and fichier_planb:
    return planb(fichier_planb).get("response", [])
  r = requests.get(
      f"{param('DNAC_URL')}{chemin}",
      headers={"X-Auth-Token": token},
      verify=VERIFIER_TLS,
      timeout=DELAI,
  )
  r.raise_for_status()
  return r.json().get("response", [])


def equipements(token):
  """Récupère la liste des équipements du campus."""
  return lire("/dna/intent/api/v1/network-device", token, "dnac_network_device.json")


def principal():
  token = jeton()
  liste = equipements(token)

  print(f"{'Nom':<20} {'Adresse IP':<16} {'Modèle':<18} {'Version':<14} {'Etat'}")
  with open("inventaire.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f, delimiter=";")
    writer.writerow(["Nom", "Adresse IP", "Modèle", "Version", "Etat"])

    for eq in liste:
      nom = eq.get("hostname") or ""
      ip = eq.get("managementIpAddress") or ""
      modele = eq.get("platformId") or ""
      version = eq.get("softwareVersion") or ""
      etat = eq.get("reachabilityStatus") or ""

      print(f"{nom:<20} {ip:<16} {modele:<18} {version:<14} {etat}")
      writer.writerow([nom, ip, modele, version, etat])

  print(f"\n{len(liste)} équipements · fichier : inventaire.csv")


if __name__ == "__main__":
  executer(principal)