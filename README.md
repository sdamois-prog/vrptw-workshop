# VRPTW Workshop

Atelier de planification d'itinéraires (Vehicle Routing Problem with Time Windows) et notebook de détection d'anomalies (Session 5).

## Contenu

- `code/` — Algorithmes VRPTW (brute force, greedy, améliorations, MST, etc.)
- `data/` — Instances de test (fichiers `.TXT`)
- `Session5_Anomaly_Detection_Notebook.ipynb` — Détection d'anomalies (maintenance prédictive, dataset AI4I 2020)
- `environment.yml` — Environnement Conda

## Prérequis

```bash
conda env create -f environment.yml
conda activate vrptw_workshop
```

## Utilisation

Exécuter les scripts Python depuis le dossier `code/` (voir `ReadMe.txt` pour les guides détaillés).

Pour le notebook Session 5 : ouvrir le fichier `.ipynb` et exécuter les cellules dans l'ordre (téléchargement du dataset UCI à la première exécution).
