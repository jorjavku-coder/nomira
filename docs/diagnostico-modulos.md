# Diagnóstico de módulos (dic 2026)

Inventario para el Administrador de módulos. Ningún módulo se eliminó; todos están en el catálogo central
(`backend/app/services/catalogo.py`, tabla `pl_modulos`).

## Qué ya existía y se reutilizó
- `organizacion_modulos`: módulos contratados y activos por despacho (ahora también `beta` y `vence`).
- `requiere_modulo`: protección de rutas en el backend por módulo contratado.
- `cm_paquetes` y `cm_precios`: planes y precios en base de datos (Parte 2 los conectará con el catálogo).
- Materias (`services/materias.py`): base para las especialidades (Parte 4).
- `auditoria`: historial de activaciones y cambios del catálogo.

## Inventario
| Clave | Funcionalidad | Tipo | Oferta inicial |
|---|---|---|---|
| afore | Pensiones y AFORE | contratable | principal |
| agenda | Expedientes, agenda y vencimientos | contratable (núcleo) | principal |
| evidencia | Evidencias | contratable | principal |
| connect | Nomira Connect | contratable (núcleo) | principal |
| contratos | Contratos y firma electrónica | contratable | complemento |
| leads | Prospectos y consultas | contratable (núcleo) | complemento |
| nomina | Finiquitos, liquidaciones y nómina | contratable | oculto |
| rh | Recursos humanos y portal del empleado | contratable | oculto |
| escrituracion | Escrituración y notarías | contratable | oculto |
| academia | Academia | contratable (núcleo) | oculto |
| psicometria | Pruebas psicométricas | contratable | oculto (ya no se vendía) |
| asistente | Asistente jurídico IA | incluido | principal |
| clientes | Clientes y cobranza | incluido | principal (no se puede apagar) |
| tesis | Jurisprudencia | incluido | principal |
| novedades | Novedades legales | incluido | principal |
| tiempo | Registro de horas | incluido | complemento |
| reportes | Reportes del despacho | incluido | complemento |
| bolsa | Bolsa de trabajo | incluido | oculto |
| club | Club Nomira | incluido | oculto |
| premios | Premios, referidos y red de casos | incluido | oculto |
| conector_claude | Conector con Claude | público | principal |
| calculadoras | Calculadoras jurídicas gratis | público | complemento |
| mi_pension | Mi Pensión ISSEMyM | público (B2C) | línea independiente |

## Observaciones
- «Expedientes» y «Agenda y vencimientos» son el mismo módulo (asuntos con plazos y audiencias): no se duplicó.
- «Clientes y cobranza» lo usan Connect, AFORE y Contratos: no se puede apagar, solo ocultar comercialmente.
- Amparo, Civil, Familiar y Mercantil no son módulos sino materias (especialidades): se configuran en la Parte 4.
- La «Oferta inicial» solo llena las casillas de visibilidad; el sitio las usará en la Parte 3. Al desplegar no cambia
  nada para los despachos: todo sigue activo y «Se puede contratar» respeta lo que ya se vendía.

## Pendiente (siguientes partes)
- Exportar o consultar datos históricos de un módulo deshabilitado: hoy los datos se conservan intactos y vuelven al
  reactivarlo. El panel de Nomira no puede leer contenido de despachos, así que la exportación debe hacerla el propio
  despacho; falta la pantalla.
- Límites de consumo por despacho y especialidad principal (Partes 2 y 4).
- Planes compatibles y precio adicional en el catálogo (Parte 2, con `cm_paquetes`).
- Funciones apagadas: el menú y la API las respetan; las páginas internas muestran el error 403 si se abren por enlace directo.

## Parte 4: especialidades (dic 2026)
- Las especialidades son las materias de `services/materias.py` (17). El panel las edita en `pl_especialidades`:
  habilitada, principal, orden, nombre, descripción, módulos compatibles, tipos de expediente, documentos, checklist,
  fuentes y calculadoras. Procedimientos, etapas y plazos siguen siendo los de referencia (solo lectura).
- «pensiones» quedó unificada con «seguridad_social» (migración 0062; se acepta como sinónimo).
- Cada despacho puede tener una especialidad principal (`organizaciones.especialidad_principal`): sus módulos suben a
  un grupo propio en el menú y la materia aparece primero en «Mis materias».
- Pendiente: integrar documentos, evidencias, análisis IA, cronología y cálculos dentro de cada expediente, y el
  diagnóstico inteligente de expedientes de pensiones (requiere diseño propio).
