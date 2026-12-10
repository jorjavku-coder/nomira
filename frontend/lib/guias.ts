/** Guías públicas (SEO y buscadores con IA). Contenido revisado contra la ley vigente; cada dato con su artículo. */

export type Bloque = { h: string; p?: string[]; lista?: string[] };
export type Guia = {
  slug: string; titulo: string; descripcion: string; resumen: string; actualizado: string;
  bloques: Bloque[]; preguntas: [string, string][]; cta: { texto: string; href: string };
};

export const GUIAS: Guia[] = [
  {
    slug: "como-calcular-finiquito-liquidacion",
    titulo: "Cómo calcular un finiquito y una liquidación en México (2026)",
    descripcion: "Qué conceptos lleva un finiquito y cuáles se suman en una liquidación por despido injustificado según la Ley Federal del Trabajo, con artículos y ejemplo.",
    resumen: "Conceptos del finiquito y de la liquidación conforme a la LFT, con sus artículos.",
    actualizado: "2026-11-28",
    bloques: [
      { h: "Finiquito y liquidación no son lo mismo", p: [
        "El finiquito es lo que se le debe a cualquier trabajador al terminar la relación laboral, sin importar la causa: lo que ya ganó y no se le ha pagado.",
        "La liquidación es el finiquito más las indemnizaciones que corresponden cuando el despido es injustificado o la separación es imputable al patrón." ] },
      { h: "Conceptos del finiquito", lista: [
        "Salarios devengados y no pagados: los días trabajados del último periodo.",
        "Aguinaldo proporcional: 15 días de salario por año como mínimo, en proporción a lo trabajado en el año (art. 87 LFT).",
        "Vacaciones no disfrutadas: 12 días el primer año, 2 más por año hasta 20 al quinto, y 2 más cada cinco años después (art. 76 LFT, reforma de 2023), en proporción al año en curso.",
        "Prima vacacional: al menos 25 % del salario de esas vacaciones (art. 80 LFT).",
        "Prima de antigüedad, cuando procede: 12 días de salario por año, con tope de dos salarios mínimos (arts. 162 y 486 LFT). En la renuncia solo se paga con 15 años o más de servicio." ] },
      { h: "Lo que se suma en una liquidación por despido injustificado", lista: [
        "Indemnización constitucional: tres meses de salario (art. 123, apartado A, fr. XXII de la Constitución y arts. 48 y 50 LFT).",
        "Prima de antigüedad: en el despido se paga sin importar los años de servicio (art. 162 LFT).",
        "Veinte días de salario por año: solo en los supuestos del artículo 50 (por ejemplo, cuando el patrón se niega a reinstalar, art. 49, o cuando el trabajador rescinde por causa imputable al patrón, art. 52).",
        "Salarios caídos: hasta 12 meses desde el despido; después, intereses de 2 % mensual sobre 15 meses de salario (art. 48 LFT)." ] },
      { h: "Con qué salario se calcula", p: [
        "Las indemnizaciones se calculan con el salario integrado: el salario diario más las prestaciones que recibe el trabajador (art. 84 LFT). El aguinaldo y las vacaciones se calculan con el salario diario.",
        "Ojo con los plazos: la acción por despido prescribe en dos meses (art. 518 LFT) y antes de demandar hay que pasar por la conciliación prejudicial." ] },
      { h: "Hágalo en segundos", p: [
        "La calculadora gratuita de Nomira hace todas las operaciones, muestra el artículo de cada concepto y considera el salario mínimo vigente para los topes. Es un cálculo asistido: el abogado revisa las constancias del caso." ] },
    ],
    preguntas: [
      ["¿El finiquito se paga aunque el trabajador renuncie?", "Sí. Los salarios pendientes, el aguinaldo proporcional, las vacaciones y la prima vacacional se pagan siempre. La prima de antigüedad por renuncia solo procede con 15 años o más de servicio."],
      ["¿Cuánto es la indemnización por despido injustificado?", "Tres meses de salario integrado, más la prima de antigüedad y, en su caso, los salarios caídos y los 20 días por año en los supuestos del artículo 50 de la LFT."],
      ["¿Cuánto tiempo tengo para demandar por despido?", "Dos meses a partir del día siguiente a la separación (art. 518 LFT), y antes debe agotarse la conciliación prejudicial."],
    ],
    cta: { texto: "Usar la calculadora gratis", href: "/calculadora-finiquito" },
  },
  {
    slug: "plazos-dias-habiles",
    titulo: "Cómo contar plazos procesales en días hábiles",
    descripcion: "Guía práctica para contar plazos: cuándo surte efectos la notificación, desde qué día se cuenta y qué días son inhábiles en materia laboral y de amparo.",
    resumen: "Reglas para contar plazos en días hábiles en materia laboral y de amparo.",
    actualizado: "2026-11-28",
    bloques: [
      { h: "Tres pasos para cualquier plazo", lista: [
        "1. Identifique cuándo surte efectos la notificación (depende de la ley y del tipo de notificación).",
        "2. El plazo empieza a correr al día hábil siguiente a que surte efectos (en amparo, art. 18 de la Ley de Amparo).",
        "3. Cuente solo días hábiles y salte los inhábiles del calendario del órgano: fines de semana, días de descanso obligatorio y suspensiones o vacaciones del tribunal." ] },
      { h: "Días de descanso obligatorio (art. 74 LFT)", lista: [
        "1 de enero; primer lunes de febrero (5 de febrero); tercer lunes de marzo (21 de marzo); 1 de mayo; 16 de septiembre; tercer lunes de noviembre (20 de noviembre); 25 de diciembre.",
        "1 de octubre de cada seis años, cuando hay transmisión del Poder Ejecutivo Federal, y el día de la jornada electoral que determinen las leyes." ] },
      { h: "En amparo", p: [
        "La Ley de Amparo (art. 19) considera hábiles todos los días del año excepto sábados, domingos, 1 de enero, 5 de febrero, 21 de marzo, 1 y 5 de mayo, 14 y 16 de septiembre, 12 de octubre, 20 de noviembre y 25 de diciembre, además de los días en que se suspendan las labores del órgano.",
        "El plazo general para promover amparo es de 15 días (art. 17 de la Ley de Amparo)." ] },
      { h: "El error más común", p: [
        "No consultar el calendario oficial del tribunal: los periodos vacacionales y las suspensiones de labores cambian cada año y por órgano. Ningún contador automático los sustituye: siempre verifique el calendario publicado." ] },
    ],
    preguntas: [
      ["¿El día de la notificación cuenta para el plazo?", "No. El plazo corre a partir del día hábil siguiente a aquel en que surte efectos la notificación."],
      ["¿Los sábados son hábiles?", "Por regla general no, ni en materia laboral ni en amparo; revise siempre la ley aplicable y el calendario del órgano."],
    ],
    cta: { texto: "Contratar Nomira (Asuntos y plazos incluido)", href: "/precios" },
  },
  {
    slug: "software-para-abogados-mexico",
    titulo: "Software para abogados en México: qué debe tener en 2026",
    descripcion: "Lista de lo que debe tener un software jurídico para un despacho mexicano: agenda con días hábiles, cálculos laborales, tesis, cobranza, portal del cliente y privacidad.",
    resumen: "Qué buscar al elegir software para un despacho jurídico en México.",
    actualizado: "2026-11-28",
    bloques: [
      { h: "Lo indispensable", lista: [
        "Agenda de plazos y audiencias que cuente días hábiles y avise con anticipación a cada responsable.",
        "Cálculos laborales con fundamento: finiquitos, liquidaciones, salarios caídos y topes con el salario mínimo vigente.",
        "Búsqueda de tesis y jurisprudencia del Semanario Judicial de la Federación, con registro digital y enlace oficial.",
        "Clientes y cobranza: honorarios, pagos, recordatorios y saldos.",
        "Un portal para que el cliente vea el avance de su asunto sin llamar a cada rato.",
        "Privacidad: que solo su despacho vea sus expedientes, con aviso de privacidad conforme a la ley de datos personales." ] },
      { h: "Cómo comparar precios", p: [
        "Hay dos modelos: cobro por usuario (cada abogado paga) y cobro por módulos (el despacho paga lo que usa). Para un abogado solo suelen parecerse; para despachos de 5 o más personas, cobrar por usuario se encarece rápido.",
        "Revise también si hay demo antes de contratar, descuento por pago anual y si los precios incluyen IVA." ] },
      { h: "Dónde encaja Nomira", p: [
        "Nomira es un software mexicano con un núcleo incluido en todos los planes (Asuntos y plazos, Prospectos, Portal del cliente, Academia, Clientes y cobranza, tesis y asistente con IA) y especialidades que se suman: Finiquitos y nómina, AFORE, Pruebas del juicio, Contratos, Recursos humanos y Escrituración. Desde $249 al mes más IVA para el abogado independiente; precios publicados en nomirasoft.com/precios." ] },
    ],
    preguntas: [
      ["¿Cuánto cuesta un software para abogados en México?", "Depende del modelo: hay opciones desde unos cientos de pesos al mes por usuario. Nomira publica sus precios actualizados en nomirasoft.com/precios."],
      ["¿Necesito instalar algo?", "Con Nomira no: funciona en el navegador y se instala como app en Android y iPhone."],
    ],
    cta: { texto: "Ver precios de Nomira", href: "/precios" },
  },
  {
    slug: "portal-de-clientes-para-abogados",
    titulo: "Portal de clientes para abogados: cómo dejar de contestar «¿cómo va mi asunto?»",
    descripcion: "Por qué un portal de clientes ahorra horas al despacho y mejora la confianza: etapas del asunto, avisos automáticos y mensajes ordenados.",
    resumen: "Cómo un portal del cliente reduce llamadas y mejora la confianza.",
    actualizado: "2026-11-28",
    bloques: [
      { h: "El problema", p: [
        "La pregunta que más recibe un abogado es «¿cómo va mi asunto?». Contestarla por WhatsApp y llamadas consume horas y, si no se contesta, el cliente siente abandono." ] },
      { h: "Qué debe tener un buen portal", lista: [
        "Línea de tiempo con las etapas del asunto en lenguaje claro.",
        "Avisos automáticos cuando cambia una etapa o hay una audiencia próxima.",
        "Mensajes con el despacho en un solo lugar, con historial.",
        "Control del abogado: qué se publica y qué se queda como nota interna.",
        "Acceso desde el celular sin instalar nada." ] },
      { h: "Con Portal del cliente", p: [
        "El despacho publica las etapas de cada asunto y el cliente las ve desde su celular con un enlace seguro. Nomira avisa por correo cuando hay cambios, recuerda audiencias y guarda los mensajes. Las notas internas nunca se muestran." ] },
    ],
    preguntas: [
      ["¿El cliente necesita crear una cuenta?", "No. Entra con un enlace seguro y un código que le llega a su correo."],
      ["¿El cliente ve todo el expediente?", "No. Solo lo que el abogado decide publicar; las notas internas nunca se muestran."],
    ],
    cta: { texto: "Contratar Nomira (Portal del cliente incluido)", href: "/precios" },
  },
];
