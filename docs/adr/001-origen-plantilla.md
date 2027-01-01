# 001. Proyecto creado desde una plantilla de Atlas

El ADR 013 sustituye la CI, el automerge y las reglas de la organización.

## Contexto

El proyecto se creó desde Atlas con la plantilla `blank` de
deangellabs/plantillas (versión `f90691d`), el 2027-01-01.

## Decisión

Partimos del estándar de la organización: CI de ci-templates (`v20.12.0`),
supply-chain, automerge de Dependabot, change-type, review-gate y el ruleset
`require-ci`. Las dependencias salen del lockfile probado de la plantilla.

## Consecuencias

- Las desviaciones del estándar se documentan con un ADR nuevo en esta carpeta.
- Atlas compara el repo con la plantilla para detectar deriva (fase 4).
