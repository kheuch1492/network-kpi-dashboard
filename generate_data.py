"""
Générateur de données KPI réseau (synthétiques mais réalistes).
Pur Python (aucune dépendance) — produit data/network_kpi.csv.

Schéma : une ligne par cellule et par heure, sur ~30 jours.
Colonnes : datetime, date, hour, region, site, cell_id, techno,
           lat, lon, users, prb_util, cssr, dcr, availability,
           hosr, rrc_setup_sr, throughput_dl_mbps
"""
import csv
import math
import random
from datetime import datetime, timedelta

random.seed(42)

# --- Géographie : régions du Sénégal (coordonnées approximatives) ---
REGIONS = {
    "Dakar":       (14.716, -17.467, 1.30),   # (lat, lon, facteur de charge)
    "Thiès":       (14.790, -16.930, 1.00),
    "Mbour":       (14.420, -16.960, 0.95),
    "Saint-Louis": (16.020, -16.490, 0.85),
}
TECHNOS = ["2G", "3G", "4G", "5G"]
# Débit DL "nominal" indicatif par techno (Mbps) en conditions normales
TECHNO_DL = {"2G": 0.2, "3G": 8.0, "4G": 60.0, "5G": 220.0}

DAYS = 30
START = datetime(2025, 5, 1, 0, 0, 0)


def daily_load_factor(hour):
    """Profil de charge sur 24h : creux la nuit, pic 19h-23h."""
    # courbe douce + pic de soirée
    base = 0.35 + 0.45 * math.sin(math.pi * (hour - 6) / 16) if 6 <= hour <= 22 else 0.20
    if 19 <= hour <= 23:
        base += 0.30
    return max(0.10, min(1.0, base))


def build_cells():
    """Construit la liste des cellules (avec quelques cellules 'à problème')."""
    cells = []
    cid = 0
    for region, (lat, lon, load) in REGIONS.items():
        n_sites = 3
        for s in range(1, n_sites + 1):
            site = f"{region[:3].upper()}_{s:02d}"
            slat = lat + random.uniform(-0.05, 0.05)
            slon = lon + random.uniform(-0.05, 0.05)
            for techno in ["2G", "3G", "4G", "4G", "5G"]:  # 4G surreprésentée (réaliste)
                cid += 1
                cells.append({
                    "cell_id": f"CELL_{cid:04d}",
                    "region": region,
                    "site": site,
                    "techno": techno,
                    "lat": round(slat + random.uniform(-0.01, 0.01), 5),
                    "lon": round(slon + random.uniform(-0.01, 0.01), 5),
                    "load": load,
                    # profils "à problème" pour rendre l'analyse intéressante
                    "saturated": random.random() < 0.12,   # chronique : PRB élevé
                    "high_dcr": random.random() < 0.08,     # interférences : DCR élevé
                    "outage_day": random.randint(5, 25) if random.random() < 0.10 else None,
                })
    return cells


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def main():
    cells = build_cells()
    rows = []
    for d in range(DAYS):
        for h in range(24):
            ts = START + timedelta(days=d, hours=h)
            lf = daily_load_factor(h)
            for c in cells:
                load = lf * c["load"]
                # --- Charge / PRB ---
                prb = load * 70 + random.gauss(0, 6)
                if c["saturated"]:
                    prb += 22
                prb = clamp(prb, 2, 100)
                users = int(clamp(load * 180 * c["load"] + random.gauss(0, 15), 0, 600))

                # --- Disponibilité (panne ponctuelle pour certaines cellules) ---
                availability = 100.0
                in_outage = (c["outage_day"] == d and 2 <= h <= 6)
                if in_outage:
                    availability = 0.0
                elif random.random() < 0.01:
                    availability = round(random.uniform(90, 99), 2)

                # --- KPI de service ---
                if availability == 0.0:
                    cssr = dcr = hosr = rrc = thr = 0.0
                else:
                    # CSSR baisse si saturation
                    cssr = clamp(99.4 - max(0, prb - 80) * 0.15 + random.gauss(0, 0.3), 90, 99.9)
                    dcr = clamp(0.6 + max(0, prb - 80) * 0.05 + random.gauss(0, 0.2), 0.1, 8)
                    if c["high_dcr"]:
                        dcr += 3.5
                        dcr = clamp(dcr, 0.1, 12)
                    hosr = clamp(98.5 - max(0, prb - 85) * 0.1 + random.gauss(0, 0.4), 85, 99.9)
                    rrc = clamp(99.5 - max(0, prb - 80) * 0.08 + random.gauss(0, 0.2), 92, 99.99)
                    # Débit : chute quand PRB sature
                    nominal = TECHNO_DL[c["techno"]]
                    thr = nominal * (1 - clamp((prb - 50) / 60, 0, 0.85)) * random.uniform(0.85, 1.1)
                    thr = round(max(0.05, thr), 2)

                rows.append([
                    ts.strftime("%Y-%m-%d %H:%M"), ts.strftime("%Y-%m-%d"), h,
                    c["region"], c["site"], c["cell_id"], c["techno"],
                    c["lat"], c["lon"], users,
                    round(prb, 1), round(cssr, 2), round(dcr, 2),
                    round(availability, 2), round(hosr, 2), round(rrc, 2), thr,
                ])

    header = ["datetime", "date", "hour", "region", "site", "cell_id", "techno",
              "lat", "lon", "users", "prb_util", "cssr", "dcr",
              "availability", "hosr", "rrc_setup_sr", "throughput_dl_mbps"]

    with open("data/network_kpi.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

    print(f"OK : {len(rows)} lignes, {len(cells)} cellules, {DAYS} jours -> data/network_kpi.csv")


if __name__ == "__main__":
    main()
