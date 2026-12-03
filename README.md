# SpamGuard

Détecteur de SMS frauduleux (arnaques) en deux parties : un modèle de Machine Learning en Python exposé par une API REST FastAPI, et une application Android (MVVM, Retrofit) qui l'interroge.

Projet réalisé dans le cadre du TP *Développement des services et applications mobiles* (Licence 3, SUP'PTIC).

## Équipe

- Étudiant A : OLAMA Victoire Aimé ITT3-IR— modèle, API FastAPI
- Étudiant B : NOUMEME WEMBOU Juste Arnaud ITT3-IR — application Android

## Architecture

```
Dataset UCI ──► ml/train.py ──► ml/modele/ (spam_model.joblib, metrics.json)
                                        │
                                        ▼ chargé au démarrage
                              api/main.py (FastAPI, port 8000)
                                        ▲
                                        │ HTTP / JSON (Retrofit)
                              android/ (Java, MVVM)
```

Le modèle est entraîné une seule fois sur l'ordinateur. L'API le charge en mémoire au démarrage. L'application Android ne contient aucune intelligence artificielle : elle envoie un texte et affiche la réponse.

## Structure du dépôt

```
SpamGuard/
├── ml/
│   ├── data/SMSSpamCollection   # dataset
│   ├── modele/                  # généré par train.py
│   └── train.py
├── api/
│   └── main.py
├── android/                     # projet Android Studio
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation

Prérequis : Python 3.13, Git, un compte GitHub.

```bash
git clone https://github.com/<utilisateurA>/SpamGuard.git
cd SpamGuard
python -m venv .venv

# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

Sous Windows, si PowerShell bloque l'activation : `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`, ou utiliser `cmd` avec `.venv\Scripts\activate.bat`.

## Entraînement du modèle

```bash
python ml/train.py
```

Le script charge le dataset, sépare 80 % pour l'entraînement et 20 % pour le test, compare deux pipelines (TF-IDF + Naive Bayes, TF-IDF + régression logistique), garde celui qui a le meilleur F1 sur la classe `spam`, puis sauvegarde `ml/modele/spam_model.joblib` et `ml/modele/metrics.json`.

### Résultats sur le jeu de test (1 115 messages)

| Modèle | Exactitude | Précision spam | Rappel spam | F1 spam |
|---|---|---|---|---|
| **Naive Bayes (retenu)** | 0,987 | 0,993 | 0,913 | 0,951 |
| Régression logistique | 0,983 | 0,939 | 0,933 | 0,936 |

Matrice de confusion du modèle retenu (lignes = réalité, colonnes = prédiction) :

|  | Prédit ham | Prédit spam |
|---|---|---|
| **Vrai ham** | 965 | 1 |
| **Vrai spam** | 13 | 136 |

Le modèle retenu laisse passer 13 arnaques sur 149. La régression logistique en laisse passer 10, mais bloque 9 messages légitimes contre 1 pour Naive Bayes.

## API REST

Lancer le serveur depuis le dossier `api/` :

```bash
cd api
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

La documentation interactive est disponible sur `http://localhost:8000/docs`.

| Méthode | URL | Corps envoyé | Réponse |
|---|---|---|---|
| GET | `/api/sante` | — | 200 `{"statut": "ok"}` |
| GET | `/api/modele` | — | 200 métriques du modèle |
| POST | `/api/analyser` | `{"texte": "..."}` (1 à 1 000 caractères) | 200 verdict, ou 422 message d'erreur |

Exemple :

```bash
curl -X POST http://localhost:8000/api/analyser \
  -H "Content-Type: application/json" \
  -d '{"texte": "Congratulations! You won a free iPhone. Click here to claim"}'
```

## Application Android

*À compléter.* Projet Android Studio dans le dossier `android/`, package `com.supptic.spamguard`, Java, API minimum 24. Architecture MVVM avec Retrofit.

## Limites connues

- Le dataset est en anglais : le modèle reconnaît mal les arnaques rédigées en français. C'est le point de départ d'une amélioration possible.
- Le dataset date de 2011 et ne reflète pas forcément les arnaques actuelles.

## Source des données

Almeida, T. & Hidalgo, J. (2011). *SMS Spam Collection* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CC84

Licence : CC BY 4.0.
