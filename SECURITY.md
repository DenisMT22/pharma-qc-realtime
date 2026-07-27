# Politique de sécurité

## Périmètre et posture

`pharma-qc-realtime` est un **projet de démonstration** (portfolio data/ML)
destiné à une exécution **locale / on-prem**. L'API ne dispose ni
d'authentification ni de TLS et **n'est pas prévue pour être exposée** sur un
réseau : les ports sont volontairement liés à `127.0.0.1`.

Le dépôt ne contient **aucune donnée sensible** : le jeu SECOM est public (UCI
Machine Learning Repository) et le corpus de déviations / CAPA est entièrement
synthétique.

## Versions supportées

Le projet ne publie pas encore de version taguée. Seul l'état courant de la
branche `main` reçoit des correctifs.

| Version | Supportée |
| --- | --- |
| `main` (0.1.x) | ✅ |
| Toute révision antérieure | ❌ |

## Signaler une vulnérabilité

Merci de **ne pas ouvrir d'issue publique** pour un problème de sécurité.

Utilisez le **Private vulnerability reporting** de GitHub :

1. Aller sur l'onglet **Security** du dépôt ;
2. **Report a vulnerability** ;
3. Décrire le problème, les versions concernées et, si possible, une
   reproduction minimale ainsi que l'impact envisagé.

Ce canal est privé : l'échange reste confidentiel jusqu'à publication d'un
correctif.

### Délais indicatifs

Projet maintenu sur du temps personnel, sans engagement contractuel :

- **accusé de réception** : sous 7 jours ;
- **premier retour d'analyse** : sous 30 jours.

## Vulnérabilités connues des dépendances

Les versions des dépendances sont **épinglées** pour garantir la
reproductibilité, ce qui a une contrepartie assumée : `pip-audit` remonte des
vulnérabilités connues sur plusieurs paquets (notamment `mlflow`, `langchain`,
`starlette`, `transformers`).

```bash
pip-audit -r requirements.txt
```

Leur exploitabilité dans ce contexte est faible — aucun serveur MLflow exposé,
aucun téléversement de fichiers, pas de `StaticFiles`, service non exposé au
réseau — mais elle n'est pas nulle. La montée de version est suivie comme un
chantier distinct : les correctifs impliquent des sauts majeurs qui cassent des
API et exigent un cycle de tests complet. Voir la gestion des changements dans
[`docs/validation.md`](docs/validation.md) (§9).

Inutile donc de signaler ces CVE déjà connues : elles sont documentées ici et
dans la section « Sécurité » du [README](README.md).
