# REPONSES.md — TP SpamGuard
## Partie finale individuelle : intégration de l’API distante

**API utilisée :** `https://spamguard.sikapal.org`  
**Application cliente :** SpamGuard Android (Java)  
**Architecture Android :** MVVM, Repository, Retrofit et LiveData.

---

## A. Routes de l’API utilisées par l’application

L’application Android communique avec le backend distant en HTTPS. Les appels HTTP sont centralisés dans la couche Repository ; l’Activity ne doit pas exécuter directement les requêtes réseau.

| Méthode | Route | Rôle dans l’application |
|---|---|---|
| `POST` | `/analyser` | Transmettre le texte du SMS à l’API et recevoir le résultat de classification (`ham` ou `spam`) ainsi que les informations de prédiction renvoyées par le serveur. |
| `GET` | `/infos` | Récupérer les informations disponibles sur le modèle de détection. |
| `GET` | `/health` | Vérifier la disponibilité du serveur, **si cette route est effectivement exposée par le backend**. |

> **Vérification nécessaire avant remise :** les chemins ci-dessus doivent être comparés aux annotations de routes du backend et à la documentation OpenAPI de l’API. Si le backend utilise un préfixe (par exemple `/api` ou `/api/v1`), il faut le conserver dans le tableau. Ne pas présenter `/health` comme une route disponible si elle n’existe pas sur le serveur.

L’URL de base configurée dans le client Retrofit est :

```text
https://spamguard.sikapal.org/
```

---

## B. Pourquoi l’application Android utilise-t-elle une URL HTTPS distante ?

L’application doit joindre le serveur hébergé, et non une adresse locale propre à l’environnement de développement. L’URL HTTPS permet au téléphone de communiquer avec le backend à travers Internet, même lorsque le téléphone et le serveur ne sont pas sur le même réseau local.

HTTPS chiffre les échanges entre l’application et l’API et protège notamment le contenu des SMS transmis ainsi que les réponses reçues contre l’écoute et la modification pendant le transport.

---

## C. Questions de compréhension

### 1. Pourquoi une seule ligne Java a-t-elle changé pour connecter l’application à l’API distante ?

Parce que l’architecture sépare le code métier de la configuration réseau. Retrofit utilise une URL de base centralisée dans la configuration du client HTTP. Lorsque les interfaces Retrofit et les contrats JSON restent identiques, remplacer l’adresse locale par l’adresse HTTPS du serveur suffit pour diriger les requêtes vers l’API distante.

Cette modification ne signifie pas que toute l’application a été réécrite : les ViewModels, les Repositories, les modèles de données et les écrans continuent d’utiliser les mêmes interfaces.

### 2. Pourquoi `10.0.2.2` ne fonctionne-t-il pas sur un véritable téléphone Android ?

`10.0.2.2` est une adresse spéciale fournie par l’émulateur Android pour accéder à la machine hôte, c’est-à-dire l’ordinateur sur lequel l’émulateur fonctionne.

Un téléphone physique ne possède pas cette passerelle spéciale. Il doit utiliser une adresse réellement accessible depuis son réseau : l’adresse IP LAN de l’ordinateur si le serveur tourne sur celui-ci et si le réseau l’autorise, ou, dans notre cas, l’adresse publique HTTPS du serveur :

```text
https://spamguard.sikapal.org/
```

### 3. Quelle est la différence entre `onFailure` et une réponse HTTP 404 ou 422 dans `onResponse` ?

`onFailure` est appelé lorsqu’aucune réponse HTTP exploitable n’a pu être reçue. Cela peut arriver en cas de perte de connexion, de délai d’attente dépassé, d’échec DNS, de problème TLS ou d’interruption de la connexion.

`onResponse` est appelé dès que le serveur renvoie une réponse HTTP, même si le code indique une erreur.

- **404 Not Found :** le serveur a répondu, mais la route demandée n’existe pas à cette adresse.
- **422 Unprocessable Entity :** le serveur a reçu la requête, mais les données envoyées ne respectent pas le schéma ou les règles de validation attendues (par exemple un champ obligatoire absent ou un type incorrect).

Il faut donc traiter séparément les erreurs de transport (`onFailure`) et les réponses HTTP en erreur (`onResponse` avec `!response.isSuccessful()`).

### 4. Pourquoi `network_security_config.xml` n’est-il plus nécessaire ?

La configuration de sécurité réseau personnalisée était utile dans le contexte précédent lorsqu’il fallait autoriser une communication non chiffrée en HTTP, par exemple vers une adresse locale de développement.

L’API utilisée par l’application est désormais accessible en HTTPS avec un certificat TLS reconnu par Android. Il n’est donc pas nécessaire d’ajouter une exception autorisant le trafic HTTP en clair. Conserver HTTPS uniquement réduit la surface d’exposition et évite d’affaiblir la sécurité réseau de l’application.

---

## D. Cinq situations d’erreur à gérer

| Situation | Origine possible | Traitement attendu dans l’application |
|---|---|---|
| 1. Absence de connexion / erreur réseau | Le téléphone n’a pas accès à Internet, le DNS échoue ou la connexion est interrompue. | Traiter `onFailure`, afficher un message indiquant que le serveur est injoignable et permettre une nouvelle tentative. |
| 2. Délai d’attente dépassé | Le serveur met trop longtemps à répondre ou le réseau est trop lent. | Afficher un message de délai dépassé, éviter de bloquer l’interface et autoriser une nouvelle tentative. |
| 3. HTTP 404 — Not Found | L’URL ou le chemin de la route est incorrect, ou la route n’existe pas sur le serveur. | Traiter la réponse dans `onResponse`, vérifier l’URL de base et le chemin Retrofit, puis afficher une erreur compréhensible. |
| 4. HTTP 422 — Validation Error | Le corps JSON est absent, incomplet ou ne respecte pas le modèle attendu par l’API. | Vérifier les champs envoyés, leur nom, leur type et les contraintes Pydantic du backend ; informer l’utilisateur que le texte n’a pas pu être traité. |
| 5. HTTP 500 — Internal Server Error | Une exception non gérée s’est produite dans le backend, par exemple pendant le chargement du modèle ou la prédiction. | Afficher un message générique d’erreur serveur, journaliser les détails techniques sans exposer de données sensibles et réessayer ultérieurement. |

**Règle de traitement :** les erreurs de connexion passent par `onFailure`. Les erreurs HTTP (404, 422, 500, etc.) passent par `onResponse` et doivent être identifiées à partir du code de statut.

---

## E. Respect de l’architecture MVVM

La communication réseau est réalisée dans le Repository à l’aide de Retrofit. Le ViewModel appelle le Repository et expose le résultat sous forme de `LiveData<Resultat<T>>`. L’Activity observe ces données et met à jour l’interface.

Ce découpage présente plusieurs avantages :

- l’Activity reste concentrée sur l’affichage et les interactions ;
- le Repository centralise l’accès aux données distantes ;
- le ViewModel conserve l’état nécessaire à l’interface ;
- les états de chargement, de succès et d’erreur peuvent être affichés proprement ;
- la logique réseau est plus facile à tester et à maintenir.

---
### 1. Serveur actif
![Capture du serveur actif](captures/serveur-actif.jpg)

### 2. Serveur non connecté
![Capture du serveur non connecté](captures/serveur-non-connecte.jpg)

## Conclusion

L’intégration de l’API distante permet à SpamGuard Android d’utiliser le service de détection hébergé sans embarquer le modèle de machine learning dans l’application mobile. Android transmet le SMS à l’API, reçoit la prédiction et présente le résultat à l’utilisateur. La séparation MVVM et l’utilisation de HTTPS contribuent à maintenir une architecture claire et des échanges sécurisés.
