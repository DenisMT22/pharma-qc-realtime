"""Génère un corpus synthétique de fiches déviation / CAPA en markdown.

Ces fiches alimentent le RAG (`/ask`). Le contenu est fictif et à but
pédagogique — il ne reflète aucun produit ni incident réel.

Usage :
    python -m ingestion.generate_capa_corpus
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, timedelta

from ingestion.config import CAPA_DIR, RANDOM_SEED

# --- Trames métier (réalistes mais fictives) -------------------------------

_PRODUCTS = [
    ("Amoxicilline 500 mg gélule", "AMX-500"),
    ("Paracétamol 1 g comprimé", "PCM-1000"),
    ("Ibuprofène 400 mg comprimé pelliculé", "IBU-400"),
    ("Metformine 850 mg comprimé", "MET-850"),
    ("Solution injectable NaCl 0,9 %", "NACL-09"),
    ("Oméprazole 20 mg gélule gastro-résistante", "OME-20"),
]

_STEPS = [
    "compression",
    "pelliculage",
    "mélange",
    "remplissage aseptique",
    "granulation humide",
    "mirage / inspection visuelle",
    "conditionnement primaire",
]

# (titre déviation, description, cause racine, actions correctives, actions préventives)
_SCENARIOS = [
    (
        "Dérive de température au pelliculage",
        "Un capteur de la turbine de pelliculage a enregistré une température "
        "d'air entrant de 68 °C, au-delà de la limite haute validée de 60 °C, "
        "pendant 12 minutes sur le lot concerné.",
        "Défaillance du régulateur PID de la sonde d'air entrant, dérivé depuis "
        "la dernière calibration.",
        "Isolement du lot et mise en quarantaine ; recalibration immédiate du "
        "régulateur PID ; contrôle renforcé de l'aspect des comprimés.",
        "Réduction de l'intervalle de calibration de 12 à 6 mois ; ajout d'une "
        "alarme de tendance à 58 °C pour anticiper la dérive.",
    ),
    (
        "Poids moyen hors tendance en compression",
        "La carte de contrôle du poids moyen des comprimés a franchi la règle "
        "des 7 points consécutifs du même côté de la cible, sans dépasser les "
        "limites de spécification.",
        "Usure progressive d'un poinçon inférieur entraînant un remplissage "
        "irrégulier de la matrice.",
        "Arrêt de la presse et remplacement du jeu de poinçons ; re-vérification "
        "de l'uniformité de masse sur 20 comprimés.",
        "Intégration d'un suivi SPC en temps réel avec alerte de tendance ; plan "
        "de remplacement préventif des poinçons basé sur le nombre de cycles.",
    ),
    (
        "Écart d'humidité résiduelle après granulation",
        "L'humidité résiduelle mesurée en fin de séchage était de 3,8 %, "
        "au-dessus de la cible interne de 3,0 % (± 0,5 %).",
        "Colmatage partiel du filtre du lit d'air fluidisé réduisant le débit " "d'air de séchage.",
        "Prolongation contrôlée du séchage jusqu'à conformité ; nettoyage du "
        "filtre ; re-contrôle de l'humidité (LOD).",
        "Ajout d'une inspection du différentiel de pression du filtre au "
        "démarrage de chaque lot ; formation opérateurs sur les signes de "
        "colmatage.",
    ),
    (
        "Particule visible en mirage sur solution injectable",
        "Lors du mirage automatique, un taux de rejet particulaire de 1,2 % a "
        "été observé, supérieur au seuil d'alerte interne de 0,8 %.",
        "Contamination particulaire liée à un joint dégradé sur la ligne de "
        "remplissage aseptique.",
        "Blocage de la ligne ; remplacement du joint ; ré-inspection à 100 % du "
        "lot ; investigation microbiologique complémentaire.",
        "Passage du joint concerné en liste de pièces critiques à changement "
        "périodique ; renforcement du contrôle d'intégrité à chaque changement "
        "de format.",
    ),
    (
        "Défaut d'uniformité de teneur",
        "L'uniformité de teneur d'un principe actif a présenté un RSD de 6,5 %, "
        "au-dessus de la limite de 5,0 % de la pharmacopée pour l'essai.",
        "Ségrégation du mélange lors du transfert vers la trémie d'alimentation " "de la presse.",
        "Rejet du lot ; révision du mode de transfert ; ré-échantillonnage et "
        "analyse selon plan renforcé.",
        "Modification de la géométrie de la trémie ; ajout d'une étape de "
        "ré-homogénéisation validée avant compression.",
    ),
    (
        "Alarme capteur de vide au remplissage aseptique",
        "Le capteur de vide de la station de remplissage a déclenché trois "
        "alarmes successives, provoquant des micro-arrêts de la ligne.",
        "Micro-fuite sur un raccord pneumatique en amont du capteur de vide.",
        "Reprise du raccord ; purge et test d'étanchéité ; vérification de "
        "l'absence d'impact sur le volume de remplissage.",
        "Ajout du raccord à la gamme de maintenance préventive trimestrielle ; "
        "instrumentation d'un suivi continu du niveau de vide.",
    ),
    (
        "Non-conformité d'aspect au conditionnement",
        "Des comprimés présentant un léger clivage ont été détectés par la "
        "caméra d'inspection au conditionnement primaire (taux 0,9 %).",
        "Force de compression trop élevée combinée à une humidité de granulé "
        "basse, fragilisant les comprimés.",
        "Ajustement des paramètres de compression ; tri des comprimés non "
        "conformes ; contrôle de friabilité renforcé.",
        "Mise en place d'un couplage humidité-force de compression dans les "
        "consignes ; suivi de la friabilité en cours de lot.",
    ),
    (
        "Écart de pH sur solution injectable",
        "Le pH mesuré en cours de fabrication était de 5,4 contre une cible de "
        "6,0 (± 0,3), en dehors de la fourchette validée.",
        "Erreur de pesée d'un agent tampon lors de la préparation.",
        "Correction du pH sous supervision ; re-contrôle analytique complet ; "
        "revue de l'enregistrement de pesée.",
        "Mise en place d'une double vérification (contrôle croisé) des pesées "
        "critiques ; alerte balance connectée au MES.",
    ),
]


@dataclass
class Deviation:
    dev_id: str
    capa_id: str
    product: str
    product_code: str
    batch: str
    step: str
    opened: date
    severity: str
    title: str
    description: str
    root_cause: str
    corrective: str
    preventive: str

    def to_markdown(self) -> str:
        eff_check = self.opened + timedelta(days=90)
        return f"""---
deviation_id: {self.dev_id}
capa_id: {self.capa_id}
product: {self.product}
product_code: {self.product_code}
batch: {self.batch}
process_step: {self.step}
severity: {self.severity}
date_opened: {self.opened.isoformat()}
---

# {self.dev_id} — {self.title}

## Produit et lot concernés
- **Produit** : {self.product} (`{self.product_code}`)
- **Lot** : {self.batch}
- **Étape procédé** : {self.step}
- **Criticité** : {self.severity}

## Description de la déviation
{self.description}

## Analyse de cause racine
{self.root_cause}

## Actions correctives (CAPA {self.capa_id})
{self.corrective}

## Actions préventives
{self.preventive}

## Vérification d'efficacité
Revue d'efficacité planifiée au {eff_check.isoformat()} : contrôle de
l'absence de récurrence sur les trois lots suivants et revue des données de
tendance associées.

## Références
- Procédure qualité SOP-QA-014 « Gestion des déviations »
- Procédure SOP-QA-021 « Actions correctives et préventives (CAPA) »
"""


def _build_deviations(n: int, seed: int) -> list[Deviation]:
    rng = random.Random(seed)
    severities = ["mineure", "majeure", "critique"]
    base_day = date(2025, 1, 6)
    deviations: list[Deviation] = []
    for i in range(n):
        title, desc, cause, corr, prev = _SCENARIOS[i % len(_SCENARIOS)]
        product, code = rng.choice(_PRODUCTS)
        dev_num = 1001 + i
        deviations.append(
            Deviation(
                dev_id=f"DEV-2025-{dev_num}",
                capa_id=f"CAPA-2025-{dev_num}",
                product=product,
                product_code=code,
                batch=f"{code}-{rng.randint(240, 259)}",
                step=rng.choice(_STEPS),
                opened=base_day + timedelta(days=rng.randint(0, 300)),
                severity=rng.choice(severities),
                title=title,
                description=desc,
                root_cause=cause,
                corrective=corr,
                preventive=prev,
            )
        )
    return deviations


def generate_capa_corpus(n: int = 18, seed: int = RANDOM_SEED, out_dir=CAPA_DIR) -> list[str]:
    """Génère `n` fiches CAPA markdown dans `out_dir`. Retourne les chemins."""
    from pathlib import Path

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    deviations = _build_deviations(n, seed)
    written: list[str] = []
    for dev in deviations:
        path = out_dir / f"{dev.dev_id}.md"
        path.write_text(dev.to_markdown(), encoding="utf-8")
        written.append(str(path))
    print(f"{len(written)} fiches CAPA générées dans {out_dir}")
    return written


if __name__ == "__main__":
    generate_capa_corpus()
