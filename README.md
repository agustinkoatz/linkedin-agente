# linkedin-agente

Agente de Claude Code que maneja los posts del LinkedIn personal de Agustín Koatz: ideas, redacción con su voz, humanizador en español, calendario y publicación por la API oficial con aprobación previa. Las instrucciones del agente están en `CLAUDE.md`.

| Archivo | Para qué |
|---|---|
| `CLAUDE.md` | Reglas y flujo del agente |
| `voz.md` | Voz de Agustín en LinkedIn (complementa la skill `agustin-koatz-voz`) |
| `temas.md` | Pilares, fuentes e ideas |
| `ganchos.json` | 14 fórmulas de primera línea |
| `humanizador/` | `humanizador.py limpiar|puntuar` + `lexico.json` |
| `scripts/linkedin.py` | Verificar token, listar pendientes y publicar |
| `cola/` | Un archivo por post con su estado |
| `calendario.md` | Ritmo semanal y vencimiento del token |
| `registro.md` | Lo publicado |
| `prompts/` | Copia de los prompts de las tareas programadas |

Referencia de diseño: github.com/Jakeschincariol/linkedin-agent-skill (MIT). Sin credenciales en este repo: el token vive como network secret del environment de Claude Code.
