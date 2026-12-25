import sys
import xml.dom.minidom
import requests
from commun import PLAN_B, executer, numero_etudiant, param, planb

# Récupération des identifiants du routeur depuis le fichier .env
ROUTEUR = param("XE_HOST")
ROUTEUR_USER = param("XE_USER")
ROUTEUR_PASS = param("XE_PASSWORD")

# En-têtes obligatoires RESTCONF
HEADERS = {
    "Accept": "application/yang-data+json",
    "Content-Type": "application/yang-data+json",
}

requests.packages.urllib3.disable_warnings()


def nom_loopback():
    """Retourne le nom de la Loopback selon le numéro étudiant (ex: Loopback107)."""
    num = int(numero_etudiant())
    return f"Loopback{100 + num}"


def adresse_loopback():
    """Retourne l'adresse IP de la Loopback selon le numéro étudiant (ex: 10.100.7.1)."""
    num = int(numero_etudiant())
    return f"10.100.{num}.1"


def description_loopback():
    """Retourne la description réglementaire de la Loopback."""
    num = int(numero_etudiant())
    return f"Projet Atlas - etudiant E{num:02d}"


def url_restconf(chemin):
    return f"https://{ROUTEUR}/restconf/data/{chemin}"


def get_restconf(chemin):
    resp = requests.get(
        url_restconf(chemin),
        auth=(ROUTEUR_USER, ROUTEUR_PASS),
        headers=HEADERS,
        verify=False,
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()


def lire():
    """Affiche le nom du routeur et le tableau de ses interfaces."""
    if PLAN_B:
        hostname = planb("restconf_hostname.json").get("Cisco-IOS-XE-native:hostname") or planb("restconf_hostname.json").get("hostname", "Cat8000V")
        data_if = planb("restconf_interfaces.json")
    else:
        data_host = get_restconf("Cisco-IOS-XE-native:native/hostname")
        hostname = data_host.get("Cisco-IOS-XE-native:hostname", "Inconnu")
        data_if = get_restconf("ietf-interfaces:interfaces")

    print(f"Routeur : {hostname}")
    print(f"{'Interface':<20} {'Adresse':<28} {'Active':<8} Description")

    interfaces = data_if.get("ietf-interfaces:interfaces", {}).get("interface", [])
    if isinstance(interfaces, dict):
        interfaces = [interfaces]

    for iface in interfaces:
        nom = iface.get("name", "?")
        desc = iface.get("description", "")
        active = str(iface.get("enabled", False))
        ipv4 = iface.get("ietf-ip:ipv4", {}).get("address", [])
        if ipv4:
            ip = ipv4[0].get("ip", "")
            mask = ipv4[0].get("netmask", "")
            adresse = f"{ip}/{mask}"
        else:
            adresse = "Aucune"
        print(f"{nom:<20} {adresse:<28} {active:<8} {desc}")


def creer():
    """Crée la Loopback de l'étudiant via RESTCONF PUT."""
    nom = nom_loopback()
    ip = adresse_loopback()
    desc = description_loopback()

    if PLAN_B:
        print(f"{nom} : créée (HTTP 201) [MODE PLAN B]")
        return

    corps = {
        "ietf-interfaces:interface": {
            "name": nom,
            "description": desc,
            "type": "iana-if-type:softwareLoopback",
            "enabled": True,
            "ietf-ip:ipv4": {
                "address": [
                    {
                        "ip": ip,
                        "netmask": "255.255.255.255",
                    }
                ]
            },
        }
    }

    url = url_restconf(f"ietf-interfaces:interfaces/interface={nom}")
    resp = requests.put(
        url,
        auth=(ROUTEUR_USER, ROUTEUR_PASS),
        headers=HEADERS,
        json=corps,
        verify=False,
        timeout=15,
    )

    if resp.status_code in (200, 201, 204):
        print(f"{nom} : créée/mise à jour (HTTP {resp.status_code})")
    else:
        print(f"Erreur lors de la création de {nom} : HTTP {resp.status_code}")
        print(resp.text)


def verifier():
    """Relit les interfaces et confirme que la Loopback existe avec la bonne adresse."""
    nom = nom_loopback()
    ip_attendue = adresse_loopback()

    if PLAN_B:
        print(f"Vérification : {nom} {ip_attendue}/255.255.255.255 « {description_loopback()} » [MODE PLAN B]")
        return

    data_if = get_restconf("ietf-interfaces:interfaces")
    interfaces = data_if.get("ietf-interfaces:interfaces", {}).get("interface", [])
    if isinstance(interfaces, dict):
        interfaces = [interfaces]

    for iface in interfaces:
        if iface.get("name") == nom:
            desc = iface.get("description", "")
            ipv4 = iface.get("ietf-ip:ipv4", {}).get("address", [])
            ip_trouvee = ipv4[0].get("ip", "") if ipv4 else ""
            mask_trouve = ipv4[0].get("netmask", "") if ipv4 else ""
            if ip_trouvee == ip_attendue:
                print(f"Vérification : {nom} {ip_trouvee}/{mask_trouve} « {desc} »")
            else:
                print(f"Vérification ÉCHEC : {nom} trouvée avec l'IP {ip_trouvee} (attendue : {ip_attendue})")
            return

    print(f"Vérification ÉCHEC : {nom} introuvable.")


def netconf():
    """Lit la configuration de la Loopback en XML via NETCONF (SSH port 830)."""
    nom = nom_loopback()

    if PLAN_B:
        print(f"NETCONF ({nom}) [MODE PLAN B] :")
        print(planb("netconf_loopback.xml"))
        return

    try:
        from ncclient import manager
    except ImportError:
        print("Le module 'ncclient' n'est pas installé. Lancez : pip install ncclient")
        return

    filtre = f"""
    <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
        <interface>
            <name>{nom}</name>
        </interface>
    </interfaces>
    """

    try:
        with manager.connect(
            host=ROUTEUR,
            port=830,
            username=ROUTEUR_USER,
            password=ROUTEUR_PASS,
            hostkey_verify=False,
            device_params={"name": "iosxe"},
            timeout=15,
        ) as m:
            reponse = m.get_config(source="running", filter=("subtree", filtre))
            xml_brut = xml.dom.minidom.parseString(reponse.xml)
            print(f"Configuration NETCONF ({nom}) :")
            print(xml_brut.toprettyxml(indent="  "))
    except Exception as e:
        print(f"Erreur NETCONF (port 830 peut-être bloqué) : {e}")


def supprimer():
    """Supprime la Loopback via RESTCONF DELETE, sans erreur si elle est absente."""
    nom = nom_loopback()

    if PLAN_B:
        print(f"{nom} : supprimée [MODE PLAN B]")
        return

    url = url_restconf(f"ietf-interfaces:interfaces/interface={nom}")
    resp = requests.delete(
        url,
        auth=(ROUTEUR_USER, ROUTEUR_PASS),
        headers=HEADERS,
        verify=False,
        timeout=15,
    )

    if resp.status_code in (200, 204):
        print(f"{nom} : supprimée (HTTP {resp.status_code})")
    elif resp.status_code == 404:
        print(f"{nom} : déjà absente (HTTP 404)")
    else:
        print(f"Erreur lors de la suppression de {nom} : HTTP {resp.status_code}")
        print(resp.text)


def principal():
    if len(sys.argv) < 2:
        lire()
        print()
        creer()
        verifier()
        print()
        netconf()
        return

    action = sys.argv[1].lower()
    actions = {
        "lire": lire,
        "creer": creer,
        "verifier": verifier,
        "netconf": netconf,
        "supprimer": supprimer,
    }
    if action not in actions:
        print(f"Action inconnue : {action}. Actions valides : {', '.join(actions.keys())}")
        return

    actions[action]()


if __name__ == "__main__":
    executer(principal)