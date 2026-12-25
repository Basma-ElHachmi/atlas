import sys
import requests
from commun import DELAI, ETUDIANT, PLAN_B, VERIFIER_TLS, executer, numero_etudiant, param, planb

NUM = numero_etudiant()
TENANT = f"Atlas-{ETUDIANT}"


def apic_url():
    return param("APIC_URL").rstrip("/")


def connexion():
    s = requests.Session()
    s.verify = VERIFIER_TLS
    if PLAN_B:
        return s
    url = f"{apic_url()}/api/aaaLogin.json"
    payload = {
        "aaaUser": {
            "attributes": {
                "name": param("APIC_USER"),
                "pwd": param("APIC_PASSWORD"),
            }
        }
    }
    r = s.post(url, json=payload, timeout=DELAI)
    r.raise_for_status()
    return s


def lister_tenants(s):
    if PLAN_B:
        data = planb("aci_tenants.json")
    else:
        r = s.get(f"{apic_url()}/api/class/fvTenant.json", timeout=DELAI)
        r.raise_for_status()
        data = r.json()
    return [item["fvTenant"]["attributes"]["name"] for item in data.get("imdata", [])]


def modele_tenant():
    return {
        "fvTenant": {
            "attributes": {
                "name": TENANT,
                "descr": f"Projet NetOps, etudiant {ETUDIANT}",
            },
            "children": [
                {"fvCtx": {"attributes": {"name": "vrf-prod"}}},
                {
                    "fvBD": {
                        "attributes": {"name": "bd-boutique"},
                        "children": [
                            {"fvSubnet": {"attributes": {"ip": f"10.1{NUM:02d}.1.1/24"}}},
                            {"fvRsCtx": {"attributes": {"tnFvCtxName": "vrf-prod"}}},
                        ],
                    }
                },
                {
                    "vzFilter": {
                        "attributes": {"name": "postgresql"},
                        "children": [
                            {
                                "vzEntry": {
                                    "attributes": {
                                        "name": "tcp-5432",
                                        "etherT": "ip",
                                        "prot": "tcp",
                                        "dFromPort": "5432",
                                        "dToPort": "5432",
                                    }
                                }
                            }
                        ],
                    }
                },
                {
                    "vzBrCP": {
                        "attributes": {"name": "web-vers-db"},
                        "children": [
                            {
                                "vzSubj": {
                                    "attributes": {"name": "acces-db"},
                                    "children": [
                                        {
                                            "vzRsSubjFiltAtt": {
                                                "attributes": {"tnVzFilterName": "postgresql"}
                                            }
                                        }
                                    ],
                                }
                            }
                        ],
                    }
                },
                {
                    "fvAp": {
                        "attributes": {"name": "boutique"},
                        "children": [
                            {
                                "fvAEPg": {
                                    "attributes": {"name": "web"},
                                    "children": [
                                        {"fvRsBd": {"attributes": {"tnFvBDName": "bd-boutique"}}},
                                        {"fvRsCons": {"attributes": {"tnVzBrCPName": "web-vers-db"}}},
                                    ],
                                }
                            },
                            {
                                "fvAEPg": {
                                    "attributes": {"name": "db"},
                                    "children": [
                                        {"fvRsBd": {"attributes": {"tnFvBDName": "bd-boutique"}}},
                                        {"fvRsProv": {"attributes": {"tnVzBrCPName": "web-vers-db"}}},
                                    ],
                                }
                            },
                        ],
                    }
                },
            ],
        }
    }


def deployer(s):
    if PLAN_B:
        print(f"{TENANT} : déployé (HTTP 200) [MODE PLAN B]")
        return
    r = s.post(f"{apic_url()}/api/mo/uni.json", json=modele_tenant(), timeout=DELAI)
    r.raise_for_status()
    print(f"{TENANT} : déployé (HTTP {r.status_code})")


def verifier(s):
    if PLAN_B:
        data = planb("aci_tenant_contenu.json")
    else:
        url = (
            f"{apic_url()}/api/mo/uni/tn-{TENANT}.json"
            "?query-target=subtree&target-subtree-class=fvCtx,fvBD,fvAEPg,vzBrCP"
        )
        r = s.get(url, timeout=DELAI)
        r.raise_for_status()
        data = r.json()

    labels = {
        "fvAEPg": "EPG",
        "fvBD": "Bridge domain",
        "fvCtx": "VRF",
        "vzBrCP": "Contrat",
    }
    for item in data.get("imdata", []):
        for cls, body in item.items():
            nom = body["attributes"].get("name", "")
            print(f"  {labels.get(cls, cls):<13} {nom}")


def supprimer(s):
    if PLAN_B:
        print(f"{TENANT} : supprimé [MODE PLAN B]")
        return
    r = s.delete(f"{apic_url()}/api/mo/uni/tn-{TENANT}.json", timeout=DELAI)
    r.raise_for_status()
    print(f"{TENANT} : supprimé (HTTP {r.status_code})")


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else "tout"
    s = executer(connexion)

    if action == "lister":
        noms = executer(lister_tenants, s)
        print(f"{len(noms)} tenants sur l'APIC : {', '.join(noms[:5])}{'...' if len(noms) > 5 else ''}")
    elif action == "deployer":
        executer(deployer, s)
    elif action == "verifier":
        executer(verifier, s)
    elif action == "supprimer":
        executer(supprimer, s)
    elif action == "tout":
        noms = executer(lister_tenants, s)
        print(f"{len(noms)} tenants sur l'APIC : {', '.join(noms[:5])}{'...' if len(noms) > 5 else ''}")
        executer(deployer, s)
        executer(verifier, s)
    else:
        print("Usage : python datacenter.py [lister|deployer|verifier|supprimer]")


if __name__ == "__main__":
    main()