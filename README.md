# 📡 Network KPI Analytics — Dashboard d'analyse de performance réseau

[![Streamlit](https://img.shields.io/badge/Streamlit-app-FF4B4B)](https://streamlit.io/)
![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Données](https://img.shields.io/badge/données-synthétiques-lightgrey)

Tableau de bord interactif d'**analyse de la performance d'un réseau mobile** (2G→5G) : suivi des KPI, **détection des cellules en saturation**, repérage des **anomalies** et des **pires cellules**, carte de couverture. Un projet qui combine **Business Intelligence + télécom**.

> 💡 Inspiré d'un vrai métier d'analyste réseau (suivi KPI, drive test, reporting). Les données sont **synthétiques mais réalistes** — les données opérateur réelles étant confidentielles.

## ✨ Fonctionnalités

- **Vue d'ensemble** : cartes KPI (CSSR, DCR, disponibilité, PRB, HOSR) avec seuils cibles ✅/⚠️
- **📈 Tendances** : évolution journalière de chaque KPI + profil horaire (détection des heures de pointe)
- **🗺️ Carte** : cellules géolocalisées, colorées par leur charge PRB
- **🔴 Saturation** : cellules dont le PRB dépasse 80 % aux heures de pointe
- **🏆 Pires cellules** : classement par DCR ou disponibilité
- **🚨 Anomalies** : lignes hors seuils (CSSR < 95, DCR > 2, dispo < 99, PRB > 90)
- **Filtres** : période, région, technologie, heures de pointe

## 🗂️ Données

Le jeu de données (`data/network_kpi.csv`) est généré par `generate_data.py` : **60 cellules**, 4 régions du Sénégal, 4 technologies, **KPI horaires sur 30 jours** (~43 000 lignes), avec des cellules « à problème » (saturation, fort DCR, panne ponctuelle).

Régénérer les données :
```bash
python generate_data.py
```

## ▶️ Lancer en local

```bash
pip install -r requirements.txt
streamlit run app.py
```

## ☁️ Déployer gratuitement (Streamlit Community Cloud)

1. Pousser ce dépôt sur GitHub (fait).
2. Aller sur [share.streamlit.io](https://share.streamlit.io), connecter GitHub.
3. « New app » → choisir ce dépôt, branche `main`, fichier `app.py` → Deploy.

## 🛠️ Stack

Python · Streamlit · pandas · Plotly

---

Réalisé par **Cheikh Sall** — [Portfolio](https://kheuch1492.github.io/) · [Guide d'analyse réseau télécom](https://kheuch1492.github.io/reseau-telecom/)
