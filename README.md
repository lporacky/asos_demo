# ASOS demo: od pull requestu po Docker image

Malá Flask aplikácia bez databázy. Cieľom je vysvetliť CI/CD, nie aplikačnú logiku.

## Lokálne spustenie (Git Bash na Windows)

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements-dev.txt
python -m pytest
python -m flask --app app:create_app run --port 8080
```

- http://localhost:8080/ — správa z premennej MESSAGE.
- http://localhost:8080/health — stav OK.
- http://localhost:8080/add?a=2&b=3 — výsledok 5.

## Pipeline

Tests → Docker image

PR do main spustí osem testovacích prípadov a následne Docker build.
Ak testy zlyhajú, Docker job sa preskočí. Po merge sa kontroly zopakujú
a hotový image sa publikuje do ghcr.io/lporacky/asos_demo:<hash-commitu>.
Presná adresa bude v Summary daného behu. Nepoužívame samostatný lint,
coverage reporty, prenos image medzi jobmi ani smoke test.

## Krátky scenár naživo

1. Z funkčného main vytvor vetvu demo/broken-add.
2. V app.py zmeň return a + b na return a - b.
3. Commit, push a otvor PR do main.
4. Ukáž zlyhaný test a preskočený Docker job.
5. Vráť return a + b, commitni a pushni opravu do tej istej vetvy.
6. Po zelenom behu mergni PR a ukáž publikovaný image v GHCR.

Červený test blokuje Docker job. Zablokovanie samotného merge vyžaduje
pravidlo vetvy s povinnými kontrolami v nastaveniach GitHubu.

## Docker a nadväzujúce IaC

```bash
docker build -t asos-demo .
docker run --rm -p 8080:8080 -e MESSAGE="Hello from Docker" asos-demo
```

Pri IaC ukážke môže Terraform použiť publikovaný image a nastaviť MESSAGE
a port. Aplikácia je bezstavová, takže nepotrebuje databázu ani volume.
Terraform konfigurácia ešte nie je súčasťou tohto projektu.
