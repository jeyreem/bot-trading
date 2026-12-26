"""Le test des 63 figures : que valent-elles vraiment ? Écrit donnees/bilan-figures.json, que la page de lecture affiche.

À part du bot, qui n'en a pas besoin. Demande numpy et pandas, et les prix à la minute du bitcoin (public) :
    git clone --depth 1 https://github.com/ff137/bitstamp-btcusd-minute-data
    python recherche/bilan_des_figures.py bitstamp-btcusd-minute-data
À relancer dès qu'une règle change dans moteur/figures.py. Le protocole est dans recherche/protocole-figures.md.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ICI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ICI))
from moteur import donnees, figures as F                    # noqa: E402

DUREES = {"1d": 86400, "4h": 14400, "1h": 3600}
DEBUT, COUPURE, FIN = "2013-01-01", "2022-01-01", "2026-12-25"
FRAIS, GLISSEMENT, RECUL = 0.0025, 0.0005, 10
hasard = np.random.default_rng(5)


def charger(dossier):
    """Les bougies de chaque durée, à partir des prix à la minute."""
    d = Path(dossier) / "data"
    fichiers = sorted((d / "historical").glob("*.csv.gz")) + sorted((d / "updates").glob("*.csv"))
    m = pd.concat([pd.read_csv(f) for f in fichiers]).drop_duplicates("timestamp").sort_values("timestamp")
    m.index = pd.to_datetime(m.timestamp, unit="s", utc=True)
    m = m[(m.index >= DEBUT) & (m.index < FIN)]
    sortie = {}
    for nom, pas in DUREES.items():
        b = m.resample(f"{pas}s").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
        sortie[nom] = [[int(t.timestamp()) // pas, *map(float, r)] for t, r in zip(b.index, b.values)], b.index
    return sortie


def rang(dates, jour):
    return int(dates.searchsorted(pd.Timestamp(jour, tz="UTC")))


def epreuve(signaux, cours, dates, periode):
    """Le mouvement sur 10 bougies, dans le sens annoncé, comparé à tous les décalages possibles des mêmes signaux."""
    c = np.log(np.array(cours))
    a, z = rang(dates, periode[0]), min(rang(dates, periode[1]), len(c) - RECUL)
    r = c[a + RECUL:z + RECUL] - c[a:z]
    lot = {}
    for cle, dates_du_signal in signaux.items():
        s, i = F.FIGURES[cle][1], np.array([k - a for k in dates_du_signal if a <= k < z], dtype=int)
        if not len(i):
            lot[cle] = {"n": 0}
            continue
        marques = np.zeros(len(r))
        np.add.at(marques, i, 1.0)
        tirages = s * (np.fft.irfft(np.fft.rfft(r) * np.conj(np.fft.rfft(marques)), len(r))[1:] / len(i) - r.mean())
        avantage = (s * r[i]).mean() - s * r.mean()
        lot[cle] = {"n": len(i), "juste": float((s * r[i] > 0).mean()), "base": float((s * r > 0).mean()), "avantage": float(avantage),
                    "p": float((1 + (tirages >= avantage - 1e-12).sum()) / len(r))}
    return lot


def holm(p):
    """Le p corrigé quand on regarde beaucoup de figures à la fois."""
    ordre, sortie, c = sorted(p, key=p.get), {}, 0.0
    for k, cle in enumerate(ordre):
        c = max(c, min(1.0, (len(ordre) - k) * p[cle]))
        sortie[cle] = c
    return sortie


def signal_affiche(trouvees, n):
    """Le signal de la page : somme des figures des 10 dernières bougies. Rend ses changements et la position tenue."""
    s = np.zeros(n)
    for f in trouvees:
        s[f["i"]] += f["sens"]
    total = np.convolve(s, np.ones(RECUL))[:n]
    changements, etat, tenu = [], 0, np.zeros(n)
    for i in range(60, n):
        v = int(np.sign(round(total[i])))
        if v and v != etat:
            changements.append((i, v))
            etat = v
        tenu[i] = 1.0 if etat > 0 else 0.0
    return changements, tenu


def argent(tenu, prix, a, z, frais=FRAIS, glissement=GLISSEMENT):
    """1 000 € qui entrent et sortent du bitcoin : arrivée, pire chute en %, nombre d'ordres."""
    euros, btc, haut, pire, ordres, v = 1000.0, 0.0, 0.0, 0.0, 0, 0.0
    for i in range(a - 1, z):
        if tenu[i] and not btc:
            btc, euros, ordres = euros * (1 - frais) / (prix[i] * (1 + glissement)), 0.0, ordres + 1
        elif not tenu[i] and btc:
            euros, btc, ordres = btc * prix[i] * (1 - glissement) * (1 - frais), 0.0, ordres + 1
        v = euros + btc * prix[i]
        haut = max(haut, v)
        pire = min(pire, v / haut - 1)
    return round(v), round(100 * pire), ordres


def trades(g, entrees, stop=2.0, objectif=4.0, duree=20):
    """Coupure à 2 amplitudes, objectif à 4, 20 bougies au plus. Si les deux tombent dans la même bougie, on compte la coupure."""
    sortie, cout = [], 2 * FRAIS + 2 * GLISSEMENT
    for i, s in entrees:
        a, e = g.A[i], g.C[i]
        if not a or i + duree >= len(g.C):
            continue
        for k in range(i + 1, i + duree + 1):
            if (g.B[k] <= e - stop * a) if s > 0 else (g.H[k] >= e + stop * a):
                sortie.append((-stop * a / e - cout, 0))
                break
            if (g.H[k] >= e + objectif * a) if s > 0 else (g.B[k] <= e - objectif * a):
                sortie.append((objectif * a / e - cout, 1))
                break
        else:
            sortie.append((s * (g.C[i + duree] / e - 1) - cout, 0))
    return np.array(sortie)


def exemple(duree, bougies, f):
    """Un vrai cas, réduit à des hauteurs de 0 à 999, avec les 10 bougies d'après."""
    i, lignes = f["i"], f.get("lignes", [])
    gauche = min([x for x, _ in f["points"]] + [x for l in lignes for x, _ in l])
    debut = max(0, min(gauche - 6, i - (14 if f["cle"] in F.BOUGIES else 45)))
    if i - debut > 130:
        return None
    b = bougies[debut:i + RECUL + 1]
    ys = [v for x in b for v in x[2:4]] + [y for _, y in f["points"]] + [y for l in lignes for _, y in l]
    bas, haut = min(ys), max(ys)
    y = lambda v: round((v - bas) / (haut - bas) * 999)
    return {"ut": duree, "t": bougies[i][0], "i": i - debut, "b": [[y(v) for v in x[1:5]] for x in b],
            "p": [[x - debut, y(v)] for x, v in f["points"]], "l": [[[x - debut, y(v)] for x, v in l] for l in lignes],
            "suite": round(100 * (b[-1][4] / bougies[i][4] - 1), 1)}


def main(dossier):
    lots, eur = charger(dossier), donnees.lire()
    jours = [(b[0], eur[b[0]] / b[4]) for b in lots["1d"][0] if b[0] in eur]        # combien d'euros pour un dollar, chaque jour
    bilan = {"source": "Bitstamp BTC/USD, 01/01/2013 au 24/12/2026 ; règles de moteur/figures.py ; protocole dans recherche/protocole-figures.md",
             "figures": {}, "verdict": {}, "argent": {"depart": 1000}, "exemples": {}}
    for duree, (bougies, dates) in lots.items():
        g, trouvees = F.lire(bougies)
        n, c = len(bougies), np.array(g.C)
        signaux = {cle: [] for cle in F.FIGURES}
        for f in trouvees:
            signaux[f["cle"]].append(f["i"])
        a22 = rang(dates, COUPURE)

        # les deux contrôles : appris sur 2013-2021, vérifié sur 2022-2026
        appris, verifie = epreuve(signaux, g.C, dates, (DEBUT, COUPURE)), epreuve(signaux, g.C, dates, (COUPURE, FIN))
        corrige = holm({cle: v["p"] for cle, v in appris.items() if v["n"] >= 20})
        premier = [cle for cle, p in corrige.items() if p < 0.05]
        print(f"{duree} : {n} bougies, {len(trouvees)} figures. Premier contrôle : {premier or 'aucune'}. "
              f"Les deux : {[cle for cle in premier if verifie[cle]['n'] and verifie[cle]['p'] < 0.05] or 'aucune'}")

        ensemble = epreuve(signaux, g.C, dates, (DEBUT, FIN))
        bilan["figures"][duree] = {cle: [v["n"], round(100 * v["juste"]), round(100 * v["base"])] if v["n"] else [0, 0, 0] for cle, v in ensemble.items()}

        # le signal affiché par la page
        prix = c * np.interp((np.array([b[0] for b in bougies]) + 1) * DUREES[duree] / 86400 - 1, *zip(*jours))
        changements, tenu = signal_affiche(trouvees, n)
        verdict = {}
        for sens, mot in ((1, "achat"), (-1, "vente")):
            i = np.array([k for k, s in changements if s == sens and k < n - RECUL])
            tous = np.arange(60, n - RECUL)
            t = trades(g, [(k, s) for k, s in changements if s == sens])
            au_hasard = trades(g, [(int(k), sens) for k in hasard.choice(np.arange(60, n - 21), size=20000)])
            verdict[mot] = {"n": len(i), "juste": round(100 * float((sens * (c[i + RECUL] - c[i]) > 0).mean()), 1),
                            "hasard": round(100 * float((sens * (c[tous + RECUL] - c[tous]) > 0).mean()), 1), "objectif": round(100 * float(t[:, 1].mean())),
                            "gain": round(100 * float(t[:, 0].mean()), 2), "gain_hasard": round(100 * float(au_hasard[:, 0].mean()), 2)}
        verdict["argent"], verdict["chute"], verdict["ordres"] = argent(tenu, prix, a22, n)
        verdict["sans_frais"] = argent(tenu, prix, a22, n, 0.0, 0.0)[0]
        bilan["verdict"][duree] = verdict
        print("   signal affiché :", json.dumps(verdict, ensure_ascii=False))

        if duree == "1d":                   # obéir à chaque figure : la dernière gagne
            s = np.zeros(n)
            for f in trouvees:
                s[f["i"]] += f["sens"]
            etat, dernier = 0.0, np.zeros(n)
            for i in range(n):
                etat = 1.0 if s[i] > 0 else 0.0 if s[i] < 0 else etat
                dernier[i] = etat
            bilan["argent"]["toutes"] = argent(dernier, prix, a22, n)[0]

        for cle in F.FIGURES:               # le dernier cas en date, pas le plus beau
            if cle not in bilan["exemples"]:
                for f in reversed([f for f in trouvees if f["cle"] == cle and f["i"] + RECUL < n]):
                    if e := exemple(duree, bougies, f):
                        bilan["exemples"][cle] = e
                        break
    (ICI / "donnees" / "bilan-figures.json").write_text(json.dumps(bilan, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("bilan écrit :", len(bilan["exemples"]), "exemples ; obéir à chaque figure :", bilan["argent"]["toutes"], "€")


if __name__ == "__main__":
    main(sys.argv[1])
