/** Reformas recientes por materia y qué hace Nomira con cada una. Revisado el 30 de noviembre de 2026.
 *  Solo hechos publicados (DOF o fuentes oficiales); lo que está en trámite se dice así. Actualizar cuando cambie. */
export type Reforma = { materia: string; titulo: string; que: string; nomira: string; modulos: string[]; fuente: string; fecha: string };

export const REVISADO = "30 de noviembre de 2026";

export const REFORMAS: Reforma[] = [
  { materia: "Laboral", titulo: "Jornada de 40 horas, gradual",
    que: "Reforma al art. 123 constitucional (DOF 3/3/2026): la jornada máxima baja de 48 horas en 2026 a 46 en 2027, 44 en 2028, 42 en 2029 y 40 en 2030, sin reducir sueldos ni prestaciones.",
    nomira: "La calculadora de liquidaciones aplica la jornada legal de cada año a las horas extra y muestra el periodo con su fundamento.",
    modulos: ["Finiquitos y liquidaciones", "Novedades legales"], fuente: "https://dof.gob.mx/nota_detalle_popup.php?codigo=5781417", fecha: "2026-03-03" },
  { materia: "Civil y familiar", titulo: "Código Nacional de Procedimientos Civiles y Familiares",
    que: "Su plazo máximo de entrada en vigor es el 1 de abril de 2027 y cada estado lo declara por etapas. El 20 de octubre de 2026 la Cámara de Diputados aprobó moverlo al 1 de abril de 2030; falta el Senado.",
    nomira: "Novedades legales clasifica las declaratorias del DOF y de los periódicos estatales; «Asuntos y plazos» cuenta plazos con el calendario del tribunal.",
    modulos: ["Novedades legales", "Asuntos y plazos"], fuente: "https://www.diputados.gob.mx/LeyesBiblio/ref/cnpcf.htm", fecha: "2026-10-20" },
  { materia: "Amparo", titulo: "Reforma integral a la Ley de Amparo",
    que: "Publicada el 16/10/2025 y vigente desde el 17/10/2025: redefine el interés legítimo y agrega causas por las que no procede la suspensión. Se suma a la adecuación de marzo de 2025 por la reforma judicial.",
    nomira: "El buscador de tesis trae los criterios de la nueva integración de la Suprema Corte y «Asuntos y plazos» controla los plazos del juicio.",
    modulos: ["Tesis y jurisprudencia", "Asuntos y plazos", "Asistente IA"], fuente: "https://dof.gob.mx/nota_detalle.php?codigo=5770217&fecha=16/10/2025", fecha: "2025-10-16" },
  { materia: "Notarial y antilavado", titulo: "Reforma a la Ley Antilavado (LFPIORPI) y su Reglamento",
    que: "DOF 16/7/2025 y Reglamento del 27/3/2026: beneficiario controlador obligatorio, el aviso por inmuebles baja de 16,000 a 8,000 UMA, conservación de 10 años y monitoreo automatizado.",
    nomira: "«Escrituración para notarías» dice en cada expediente si hay aviso, hasta cuándo (día 17 del mes siguiente), por qué sistema y si aplica la restricción de efectivo.",
    modulos: ["Escrituración para notarías"], fuente: "https://dof.gob.mx/nota_detalle.php?codigo=5763161&fecha=16/07/2025", fecha: "2025-07-16" },
  { materia: "Datos personales", titulo: "Nueva Ley Federal de Protección de Datos Personales en Posesión de los Particulares",
    que: "DOF 20/3/2025, vigente desde el 21/3/2025. La autoridad ya no es el INAI sino la Secretaría Anticorrupción y Buen Gobierno; despachos y notarías deben revisar sus avisos de privacidad.",
    nomira: "Los expedientes solo los ve el despacho; Nomira registra el aviso de privacidad que acepta cada cliente en los formularios.",
    modulos: ["Clientes y cobranza", "Portal del cliente"], fuente: "https://www.diputados.gob.mx/LeyesBiblio/pdf/LFPDPPP.pdf", fecha: "2025-03-20" },
  { materia: "Fiscal", titulo: "Paquete económico 2026 y Código Fiscal",
    que: "Reformas al CFF publicadas el 7/11/2025 y vigentes desde 2026, centradas en comprobantes fiscales falsos; el 10/4/2026 se reformó el art. 141 del CFF (garantía del interés fiscal).",
    nomira: "Novedades legales separa lo fiscal del DOF cada día para avisar a tiempo a sus clientes.",
    modulos: ["Novedades legales"], fuente: "https://www.diputados.gob.mx/LeyesBiblio/legis/reflxvi.htm", fecha: "2026-04-10" },
  { materia: "Mercantil", titulo: "Montos del Código de Comercio y beneficiario controlador de sociedades",
    que: "La Secretaría de Economía actualizó los montos del Código de Comercio (DOF 18/2/2026). Con la reforma antilavado, las sociedades deben identificar a su beneficiario controlador y avisar la transmisión de acciones.",
    nomira: "«Escrituración para notarías» incluye compraventa de acciones y protocolización de asambleas con su etapa de aviso a la Secretaría de Economía.",
    modulos: ["Escrituración para notarías", "Novedades legales"], fuente: "https://www.diputados.gob.mx/LeyesBiblio/ref/ccom.htm", fecha: "2026-02-18" },
];
