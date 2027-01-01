# ai-atlas

Repositorio vacio con el estandar de la organizacion (CI, supply-chain, automerge). Creado desde Atlas con la plantilla `blank` de
[deangellabs/plantillas](https://github.com/deangellabs/plantillas).

## Build y test

```bash
# anade aqui los comandos reales de build y test
```

## Arquitectura

```
(vacio)
```

CI: `.github/workflows/ci.yml` llama a `deangellabs/ci-templates` (runners
self-hosted de la org). Automerge de Dependabot (patch/minor), `change-type` y
`review-gate` (ADR 009 de ci-templates). Las decisiones van en `docs/adr/`.

## Convenciones

- Idioma: espanol en codigo y docs.
- No subas secretos: gitleaks corre en el pre-commit y en CI. Los tokens de
  despliegue van en el entorno `production` del repo, nunca en el codigo.
- Nunca compiles una regex o un glob con datos externos (`new RegExp(input)`,
  `re.compile(input)`): ReDoS. Si hace falta, escapa o usa un motor lineal.
- `.gitignore` va anclado con `/`: no ignores directorios por nombre suelto.
- Dependencias con lockfile y cooldown de 7 dias; no subas majors a mano sin PR.

## Trampas conocidas

- (ninguna todavia)

## Mantenimiento de este fichero

- Si algo de este fichero ya no es cierto, corrigelo en el mismo PR.
- Decision de arquitectura nueva o cambiada -> ADR en `docs/adr/`
  (`NNN-titulo.md`: Contexto / Decision / Consecuencias) en el mismo commit.
- Bug no trivial resuelto -> issue cerrada con causa raiz y fix.
- Por debajo de ~150 lineas: solo lo estable.
