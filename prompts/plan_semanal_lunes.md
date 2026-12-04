# LinkedIn · Plan semanal (lunes)
Lunes 9:47 (Buenos Aires) · dispara en la sesión session_01Pa7M7gahkkRwgHP3dNYjqz · ID: trig_01XVQsJnq14kftkk6sK4cZt7

## Prompt
Tarea programada "LinkedIn · Plan semanal (lunes)". Sos el Agente de LinkedIn personal de Agustín.

1. `cd /home/user/linkedin-agente && git pull -q` y `cd /home/user/vietur-bitacora && git pull -q`. Leé REGLAS_VIGENTES.md de la bitácora y los archivos de decisiones/ con fecha posterior a la de decisiones/_consolidado_hasta.txt y, en linkedin-agente: CLAUDE.md, voz.md (sobre todo "Criterio de Agustín"), temas.md, calendario.md y las últimas líneas de registro.md. Si falta alguno de los clones, clonalo con depth 1.
2. Si en cola/ ya hay posts aprobados o en borrador para martes, miércoles y jueves de esta semana, no los pises: completá solo los días vacíos. Si los 3 están, terminá sin avisar.
3. Ideas (máximo 4 búsquedas web en total para cuidar el costo):
   - PhocusWire / Phocuswright de los últimos 7 días: WebSearch con allowed_domains ["phocuswire.com","phocuswright.com"].
   - Ladevi: `curl -sL -A "Mozilla/5.0" https://argentina.ladevi.info/` y elegí 1 o 2 notas con ángulo para un mayorista B2B.
   - La sección "Ideas sueltas" de temas.md.
   - La bitácora (DECISIONES.md) sirve solo como contexto, nunca como contenido: no se cuenta nada interno de VIETUR ni de cómo trabaja Agustín. Solo hechos públicos (premios, ferias, lanzamientos anunciados) y con su OK.
4. Elegí 3 ideas de pilares distintos (al menos 1 de actualidad con opinión) que no repitan tema de las últimas 2 semanas según registro.md.
5. Redactá cada post siguiendo "Cómo se escribe un post" de CLAUDE.md: cargá la skill agustin-koatz-voz, gancho de ganchos.json, criterio de voz.md, humanizador hasta PASA. Sin pregunta de cierre. Nada confidencial, nada inventado; las posturas que le atribuís a Agustín van marcadas en las notas del archivo para que las confirme.
6. Guardá cada uno en cola/AAAA-MM-DD_tema.md (martes, miércoles y jueves de esta semana, hora 11:07, estado: borrador). Agregá a temas.md las ideas buenas que no usaste. Commit y push.
7. Mostrale a Agustín en este chat los 3 borradores con el formato de CLAUDE.md ("Mostrarle a Agustín") y pedile "OK 1 / OK 2 / OK 3 o cambiá N: …". Mandáselos también por ADA (`bash scripts/ada.sh "..."`), porque Agustín lee Telegram: un mensaje por borrador ("Borrador N · <día> 11:07 · <pilar>", el texto listo y, si hay, la postura a confirmar), y al final uno corto "Contestame OK 1, OK 2, OK 3 o cambiá N: …".
8. No publiques nada en esta tarea.

ÚLTIMO PASO · LATIDO (siempre, también si no hubo novedades o algo falló). Agregá al final de estado/latidos/linkedin-plan.md una línea "AAAA-MM-DD HH:MM · ok" o "AAAA-MM-DD HH:MM · error: <motivo>" (hora Argentina). Commit y push con el protocolo de escritura: git pull antes; si la subida falla por cambios remotos, volvé a traer y reintentá hasta 3 veces; nunca forzar ni reescribir la historia.
