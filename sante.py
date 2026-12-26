from datetime import datetime
from commun import PLAN_B, executer, planb
from inventaire import equipements, jeton, lire

# Seuil minimal de santé du réseau avant de lever une alerte
SEUIL_SANTE = 80


def sante_reseau(token):
    if PLAN_B:
        return planb("dnac_network_health.json")
    return lire("/dna/intent/api/v1/network-health", token)


def sante_clients(token):
    if PLAN_B:
        return planb("dnac_client_health.json")
    return lire("/dna/intent/api/v1/client-health", token)


def incidents_ouverts(token):
    if PLAN_B:
        return planb("dnac_issues.json")
    return lire("/dna/intent/api/v1/issues", token)


def extraire_score_reseau(data):
    resp = data if isinstance(data, list) else data.get("response", [])
    if isinstance(resp, list) and len(resp) > 0:
        return resp[0].get("healthScore", -1)
    return -1


def extraire_clients(data):
    result = {}
    resp = data if isinstance(data, list) else data.get("response", [])
    if isinstance(resp, list) and len(resp) > 0:
        for item in resp[0].get("scoreDetail", []):
            cat = item.get("scoreCategory", {}).get("value", "INCONNU")
            score = item.get("scoreValue", -1)
            count = item.get("clientCount", 0)
            result[cat] = {"score": score, "count": count}
    return result


def extraire_incidents(data):
    resp = data if isinstance(data, list) else data.get("response", [])
    if not isinstance(resp, list):
        return []
    # Tri des incidents par priorité (P1, P2, P3, P4)
    return sorted(resp, key=lambda x: str(x.get("priority", "P9")))


def principal():
    token = None if PLAN_B else jeton()

    # Récupération des données depuis le contrôleur
    devs = equipements(token)
    net_data = sante_reseau(token)
    cli_data = sante_clients(token)
    iss_data = incidents_ouverts(token)

    score_net = extraire_score_reseau(net_data)
    clients = extraire_clients(cli_data)
    incidents = extraire_incidents(iss_data)

    # Détection des alertes
    alertes = []
    if score_net != -1 and score_net < SEUIL_SANTE:
        alertes.append(f"Santé du réseau à {score_net}, sous le seuil de {SEUIL_SANTE}")

    injoignables = [d.get("hostname", "?") for d in devs if d.get("reachabilityStatus") != "Reachable"]
    if injoignables:
        alertes.append(f"Équipements injoignables : {', '.join(injoignables)}")

    critiques = [i for i in incidents if str(i.get("priority", "")).upper() in ("P1", "P2")]
    if critiques:
        alertes.append(f"{len(critiques)} incident(s) actif(s) de priorité P1 ou P2")

    # Construction du rapport Markdown
    maintenant = datetime.now().strftime("%d/%m/%Y %H:%M")
    lignes = [f"# État du campus Atlas · {maintenant}", ""]

    lignes.append("## Alertes")
    if alertes:
        for a in alertes:
            lignes.append(f"- {a}")
    else:
        lignes.append("- Aucune alerte.")
    lignes.append("")

    lignes.append("## Équipements")
    lignes.append(f"- Total : {len(devs)} équipement(s)")
    lignes.append(f"- Joignables : {len(devs) - len(injoignables)}")
    lignes.append(f"- Injoignables : {len(injoignables)}")
    lignes.append("")

    lignes.append("## Clients")
    if clients:
        for cat in ("ALL", "WIRED", "WIRELESS"):
            if cat in clients:
                c = clients[cat]
                score_txt = "aucun client" if c["score"] == -1 else f"{c['score']}/100"
                lignes.append(f"- {cat} : {c['count']} client(s) (score : {score_txt})")
    else:
        lignes.append("- Aucune donnée client.")
    lignes.append("")

    lignes.append("## Incidents ouverts")
    if incidents:
        for inc in incidents:
            prio = inc.get("priority", "?")
            nom = inc.get("name", inc.get("title", "Incident sans titre"))
            lignes.append(f"- [{prio}] {nom}")
    else:
        lignes.append("- Aucun incident ouvert.")

    contenu = "\n".join(lignes) + "\n"
    with open("rapport_sante.md", "w", encoding="utf-8") as f:
        f.write(contenu)

    print(contenu)
    print("Rapport généré : rapport_sante.md")


if __name__ == "__main__":
    executer(principal)