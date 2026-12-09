"""Entraîne le détecteur de SMS spam multilingue et sauvegarde le meilleur modèle."""

import csv
import json
from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

from sklearn.model_selection import train_test_split


# ---------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------

DOSSIER = Path(__file__).resolve().parent

FICHIER_DATA = DOSSIER / "data" / "spamguard_multilingual.tsv"

DOSSIER_MODELE = DOSSIER / "modele"


# ---------------------------------------------------------------
# 1. CHARGEMENT ET EXPLORATION DU DATASET
# ---------------------------------------------------------------

if not FICHIER_DATA.exists():
    raise FileNotFoundError(
        f"Dataset introuvable : {FICHIER_DATA}"
    )

df = pd.read_csv(
    FICHIER_DATA,
    sep="\t",
    header=None,
    names=["label", "texte"],
    quoting=csv.QUOTE_NONE,
    encoding="utf-8"
)

# Nettoyage des données
df = df.dropna(subset=["label", "texte"])

df["label"] = df["label"].astype(str).str.strip().str.lower()
df["texte"] = df["texte"].astype(str).str.strip()

# Suppression des messages vides
df = df[df["texte"] != ""]

# Vérification des classes
labels_autorises = {"ham", "spam"}

if not set(df["label"].unique()).issubset(labels_autorises):
    raise ValueError(
        f"Labels inconnus dans le dataset : {df['label'].unique()}"
    )

if len(df["label"].unique()) != 2:
    raise ValueError("Le dataset doit contenir les deux classes ham et spam.")

# Suppression des doublons exacts
df = df.drop_duplicates(subset=["label", "texte"])

print("\n========== DATASET SPAMGUARD ==========")

print(f"Nombre total de messages : {len(df)}")

print("\nRépartition des classes :")
print(df["label"].value_counts())

print("\nProportions :")
print(df["label"].value_counts(normalize=True).round(3))

print("\nQuelques exemples :")
print(df.sample(min(5, len(df)), random_state=1).to_string(index=False))


# ---------------------------------------------------------------
# 2. SÉPARATION ENTRAÎNEMENT / TEST
# ---------------------------------------------------------------

X_train, X_test, y_train, y_test = train_test_split(
    df["texte"],
    df["label"],
    test_size=0.2,
    random_state=42,
    stratify=df["label"]
)

print("\n========== RÉPARTITION ==========")

print(f"Entraînement : {len(X_train)} messages")
print(f"Test         : {len(X_test)} messages")


# ---------------------------------------------------------------
# 3. EXTRACTION DES CARACTÉRISTIQUES
# ---------------------------------------------------------------

def creer_extracteur_tfidf():

    return FeatureUnion([

        # Analyse des mots et expressions
        ("mots", TfidfVectorizer(
            lowercase=True,
            strip_accents="unicode",
            analyzer="word",
            ngram_range=(1, 2),
            min_df=2,
            sublinear_tf=True
        )),

        # Analyse des groupes de caractères
        ("caracteres", TfidfVectorizer(
            lowercase=True,
            strip_accents="unicode",
            analyzer="char",
            ngram_range=(3, 5),
            min_df=2,
            sublinear_tf=True
        ))

    ])


# ---------------------------------------------------------------
# 4. MODÈLES CANDIDATS
# ---------------------------------------------------------------

candidats = {

    "Naive Bayes": Pipeline([

        ("tfidf", creer_extracteur_tfidf()),

        ("clf", MultinomialNB(alpha=0.1))

    ]),

    "Régression logistique": Pipeline([

        ("tfidf", creer_extracteur_tfidf()),

        ("clf", LogisticRegression(
            max_iter=1000,
            class_weight="balanced"
        ))

    ])

}


# ---------------------------------------------------------------
# 5. ENTRAÎNEMENT ET ÉVALUATION
# ---------------------------------------------------------------

resultats = {}

for nom, modele in candidats.items():

    print(f"\n========== {nom} ==========")

    modele.fit(X_train, y_train)

    y_pred = modele.predict(X_test)

    score_f1 = f1_score(
        y_test,
        y_pred,
        pos_label="spam",
        zero_division=0
    )

    resultats[nom] = (
        modele,
        y_pred,
        score_f1
    )

    print("\nRapport de classification :")

    print(classification_report(
        y_test,
        y_pred,
        digits=3,
        zero_division=0
    ))

    print("Matrice de confusion [ham, spam] :")

    print(confusion_matrix(
        y_test,
        y_pred,
        labels=["ham", "spam"]
    ))

    print(f"\nF1-score spam : {score_f1:.4f}")


# ---------------------------------------------------------------
# 6. SÉLECTION DU MEILLEUR MODÈLE
# ---------------------------------------------------------------

meilleur_nom = max(
    resultats,
    key=lambda nom: resultats[nom][2]
)

meilleur, y_pred, meilleur_f1 = resultats[meilleur_nom]

print("\n========== MODÈLE RETENU ==========")

print(f"Algorithme : {meilleur_nom}")
print(f"F1-score   : {meilleur_f1:.4f}")


# ---------------------------------------------------------------
# 7. SAUVEGARDE DU MODÈLE
# ---------------------------------------------------------------

DOSSIER_MODELE.mkdir(parents=True, exist_ok=True)

chemin_modele = DOSSIER_MODELE / "spam_model.joblib"

joblib.dump(meilleur, chemin_modele)

print(f"\nModèle sauvegardé : {chemin_modele}")


# ---------------------------------------------------------------
# 8. SAUVEGARDE DES MÉTRIQUES
# ---------------------------------------------------------------

metriques = {

    "algorithme": meilleur_nom,

    "exactitude": round(
        float(accuracy_score(y_test, y_pred)), 4
    ),

    "precision_spam": round(
        float(precision_score(
            y_test,
            y_pred,
            pos_label="spam",
            zero_division=0
        )), 4
    ),

    "rappel_spam": round(
        float(recall_score(
            y_test,
            y_pred,
            pos_label="spam",
            zero_division=0
        )), 4
    ),

    "f1_spam": round(
        float(f1_score(
            y_test,
            y_pred,
            pos_label="spam",
            zero_division=0
        )), 4
    ),

    "nb_total": len(df),

    "nb_entrainement": len(X_train),

    "nb_test": len(X_test),

    "repartition": {
        "ham": int((df["label"] == "ham").sum()),
        "spam": int((df["label"] == "spam").sum())
    },

    "dataset": FICHIER_DATA.name,

    "date_entrainement": datetime.now().strftime(
        "%Y-%m-%d %H:%M"
    )

}

chemin_metriques = DOSSIER_MODELE / "metrics.json"

chemin_metriques.write_text(
    json.dumps(metriques, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("\n========== MÉTRIQUES FINALES ==========")

print(json.dumps(
    metriques,
    ensure_ascii=False,
    indent=2
))


# ---------------------------------------------------------------
# 9. TESTS SUR DES MESSAGES INÉDITS
# ---------------------------------------------------------------

index_spam = list(meilleur.classes_).index("spam")

exemples = [

    # Messages anglais
    "WINNER!! You have won a 1000 cash prize. Call now to claim.",

    "Hey, are we still meeting at the library at 5pm?",

    "URGENT: your account is blocked. Send your PIN to unlock it.",

    # Messages français
    "Félicitations ! Vous avez gagné un million de francs CFA. Cliquez ici.",

    "Bonjour, tu es déjà arrivé à la maison ?",

    "Votre compte Mobile Money est bloqué. Envoyez votre code PIN pour le débloquer.",

    # Contexte camerounais
    "Vous avez reçu 15000 FCFA sur votre compte MTN MoMo.",

    "Payez 2000 FCFA de frais pour recevoir votre récompense.",

    "Orange Money : votre transfert a été effectué avec succès.",

]

print("\n========== TESTS SUR DES MESSAGES INÉDITS ==========")

print(f"\n{'PROBABILITÉ SPAM':<20} MESSAGE")

for texte in exemples:

    probabilite = meilleur.predict_proba([texte])[0][index_spam]

    prediction = meilleur.predict([texte])[0]

    print(
        f"{probabilite:6.1%} | {prediction.upper():<5} | {texte}"
    )

print("\n========== ENTRAÎNEMENT TERMINÉ ==========")