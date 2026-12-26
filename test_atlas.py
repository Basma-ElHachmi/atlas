import os
import subprocess
import sys


def lancer_atlas(*args):
    """Lance python atlas.py <args> en mode PLAN_B=1."""
    env = os.environ.copy()
    env["PLAN_B"] = "1"
    return subprocess.run(
        [sys.executable, "atlas.py", *args],
        capture_output=True,
        text=True,
        env=env,
    )


def test_aide():
    res = lancer_atlas("-h")
    assert res.returncode == 0
    for cmd in ("inventaire", "sante", "deployer", "etat", "nettoyer"):
        assert cmd in res.stdout


def test_deployer_idempotent():
    r1 = lancer_atlas("deployer")
    r2 = lancer_atlas("deployer")
    assert r1.returncode == 0
    assert r2.returncode == 0
    assert "Loopback" in r1.stdout
    assert "Atlas-" in r1.stdout


def test_etat():
    res = lancer_atlas("etat")
    assert res.returncode == 0
    assert "Loopback" in res.stdout
    assert "Atlas-" in res.stdout


def test_nettoyer_idempotent():
    r1 = lancer_atlas("nettoyer")
    r2 = lancer_atlas("nettoyer")
    assert r1.returncode == 0
    assert r2.returncode == 0