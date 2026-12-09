"""Plantillas de contrato que trae Nomira. Son MODELOS: el abogado las revisa y adapta a cada asunto.

Los campos se escriben como {{clave}}. Nomira llena solos los que conoce (despacho, abogado, cliente, fecha) y el
abogado escribe el resto. Cualquier {{campo}} nuevo que el abogado escriba en el texto aparece también en el formulario.
"""
from __future__ import annotations

REVISADO = "2026-12-09"

ETIQUETAS = {
    "despacho_nombre": "Nombre del despacho o del abogado prestador",
    "abogado_nombre": "Abogado(a) que firma por el despacho",
    "abogado_cedula": "Cédula profesional del abogado(a)",
    "despacho_domicilio": "Domicilio del despacho",
    "cliente_nombre": "Nombre completo o razón social del cliente",
    "cliente_rfc": "RFC del cliente",
    "cliente_domicilio": "Domicilio del cliente",
    "cliente_email": "Correo del cliente",
    "cliente_representante": "Representante legal del cliente (solo personas morales)",
    "asunto_descripcion": "Asunto que se encomienda (qué, contra quién, ante qué autoridad)",
    "honorarios": "Honorarios (monto y forma, p. ej. «$30,000.00 más IVA en tres pagos de $10,000.00»)",
    "anticipo": "Anticipo a la firma",
    "iguala_mensual": "Iguala mensual (monto más IVA)",
    "dia_pago": "Día del mes en que se paga",
    "servicios_incluidos": "Servicios incluidos en la iguala",
    "porcentaje_resultado": "Porcentaje sobre lo obtenido",
    "gastos": "Quién paga gastos y derechos (copias, peritos, edictos, traslados)",
    "vigencia": "Vigencia (p. ej. «12 meses»)",
    "ciudad": "Ciudad donde se firma y cuyos tribunales serán competentes",
    "fecha": "Fecha de firma",
    "proposito": "Para qué se comparte la información confidencial",
    "anios_confidencialidad": "Años que dura la obligación de confidencialidad",
}

_INICIO = """En {{ciudad}}, el {{fecha}}, celebran el presente contrato, por una parte {{despacho_nombre}}, representado en este acto por {{abogado_nombre}}, con cédula profesional {{abogado_cedula}}, a quien en lo sucesivo se le denominará «EL PRESTADOR», y por la otra {{cliente_nombre}}, con RFC {{cliente_rfc}}, a quien en lo sucesivo se le denominará «EL CLIENTE», al tenor de las siguientes declaraciones y cláusulas:"""

_DECLARACIONES = """DECLARACIONES

I. Declara EL PRESTADOR que cuenta con título y cédula profesional de licenciado en Derecho, y que tiene su domicilio en {{despacho_domicilio}}.

II. Declara EL CLIENTE que tiene capacidad para obligarse en los términos de este contrato, que su domicilio es {{cliente_domicilio}} y que su correo para recibir avisos es {{cliente_email}}.

III. Declaran ambas partes que conocen el alcance de este contrato y que lo firman de manera libre, y que aceptan firmarlo por medios electrónicos en términos de los artículos 1803 y 1834 bis del Código Civil Federal y sus correlativos locales."""

_DOMICILIOS = """DOMICILIOS Y AVISOS. Las partes señalan como domicilios los indicados en las declaraciones. Los avisos podrán darse por correo electrónico a las direcciones señaladas."""

_JURISDICCION = """JURISDICCIÓN. Para la interpretación y cumplimiento de este contrato las partes se someten a las leyes aplicables y a los tribunales competentes de {{ciudad}}, y renuncian a cualquier otro fuero que pudiera corresponderles por razón de su domicilio presente o futuro."""

_LEIDO = """Leído que fue el presente contrato y enteradas las partes de su contenido y alcance, lo firman electrónicamente en la fecha indicada en la constancia de firma."""

_CONFIDENCIALIDAD_CLAUSULA = """CONFIDENCIALIDAD Y DATOS PERSONALES. EL PRESTADOR guardará el secreto profesional sobre la información que reciba y tratará los datos personales de EL CLIENTE solo para prestar los servicios contratados, conforme a su aviso de privacidad y a la legislación aplicable en materia de protección de datos personales."""

PLANTILLAS: list[dict] = [
    {
        "clave": "servicios_profesionales", "nombre": "Prestación de servicios profesionales (honorarios fijos)",
        "materia": "general", "descripcion": "Para un asunto concreto con honorarios fijos o por etapas. El más usado.",
        "titulo": "Contrato de prestación de servicios profesionales",
        "cuerpo": f"""{_INICIO}

{_DECLARACIONES}

CLÁUSULAS

PRIMERA. OBJETO. EL CLIENTE encomienda a EL PRESTADOR, y este acepta, la atención del siguiente asunto: {{{{asunto_descripcion}}}}. Este contrato se rige por las disposiciones sobre prestación de servicios profesionales del Código Civil aplicable.

SEGUNDA. ALCANCE. Los servicios comprenden el estudio del asunto, la elaboración y presentación de escritos, la asistencia a audiencias y diligencias, y el seguimiento hasta la conclusión de la instancia contratada. No incluyen recursos, juicios de amparo ni instancias distintas, que se cotizarán por separado.

TERCERA. HONORARIOS. EL CLIENTE pagará a EL PRESTADOR por concepto de honorarios {{{{honorarios}}}}, con un anticipo de {{{{anticipo}}}} a la firma de este contrato. EL PRESTADOR entregará el comprobante fiscal (CFDI) de cada pago.

CUARTA. GASTOS. {{{{gastos}}}}. Los gastos no forman parte de los honorarios y se comprobarán a EL CLIENTE.

QUINTA. OBLIGACIONES DE EL CLIENTE. Entregar oportunamente la información y los documentos que le sean solicitados, informar cualquier cambio relevante y abstenerse de gestionar el asunto por su cuenta sin avisar a EL PRESTADOR.

SEXTA. INFORMACIÓN DEL ASUNTO. EL PRESTADOR informará a EL CLIENTE del avance del asunto cuando haya actuaciones relevantes o cuando este lo solicite. EL PRESTADOR no garantiza un resultado determinado, pues este depende de la autoridad que resuelve.

SÉPTIMA. {_CONFIDENCIALIDAD_CLAUSULA}

OCTAVA. TERMINACIÓN. Cualquiera de las partes puede dar por terminado este contrato mediante aviso por escrito. En ese caso EL CLIENTE pagará los honorarios correspondientes a los trabajos realizados hasta la fecha del aviso, y EL PRESTADOR entregará los documentos que le pertenezcan a EL CLIENTE.

NOVENA. {_DOMICILIOS}

DÉCIMA. {_JURISDICCION}

{_LEIDO}""",
    },
    {
        "clave": "iguala", "nombre": "Iguala mensual (asesoría permanente)", "materia": "general",
        "descripcion": "Para empresas o personas que pagan una cuota fija al mes por asesoría continua.",
        "titulo": "Contrato de prestación de servicios profesionales por iguala",
        "cuerpo": f"""{_INICIO}

{_DECLARACIONES}

CLÁUSULAS

PRIMERA. OBJETO. EL PRESTADOR prestará a EL CLIENTE servicios de asesoría jurídica permanente que comprenden: {{{{servicios_incluidos}}}}.

SEGUNDA. SERVICIOS NO INCLUIDOS. Los juicios, procedimientos ante autoridades y asuntos no enumerados en la cláusula anterior se cotizarán y contratarán por separado.

TERCERA. IGUALA. EL CLIENTE pagará a EL PRESTADOR una iguala mensual de {{{{iguala_mensual}}}}, a más tardar el día {{{{dia_pago}}}} de cada mes. EL PRESTADOR entregará el comprobante fiscal (CFDI) de cada pago. La falta de pago de dos mensualidades permite a EL PRESTADOR suspender los servicios previo aviso.

CUARTA. GASTOS. {{{{gastos}}}}.

QUINTA. VIGENCIA. Este contrato tendrá una vigencia de {{{{vigencia}}}} a partir de su firma y se renovará por periodos iguales salvo aviso en contrario de cualquiera de las partes con treinta días naturales de anticipación.

SEXTA. {_CONFIDENCIALIDAD_CLAUSULA}

SÉPTIMA. TERMINACIÓN ANTICIPADA. Cualquiera de las partes puede dar por terminado este contrato mediante aviso por escrito con treinta días naturales de anticipación, sin más obligación que pagar los servicios prestados hasta la fecha de terminación.

OCTAVA. {_DOMICILIOS}

NOVENA. {_JURISDICCION}

{_LEIDO}""",
    },
    {
        "clave": "cuota_litis", "nombre": "Honorarios por resultado (cuota litis)", "materia": "laboral / civil",
        "descripcion": "Honorarios como porcentaje de lo que se obtenga. Revise los límites que aplican a su materia y entidad.",
        "titulo": "Contrato de prestación de servicios profesionales con honorarios por resultado",
        "cuerpo": f"""{_INICIO}

{_DECLARACIONES}

CLÁUSULAS

PRIMERA. OBJETO. EL CLIENTE encomienda a EL PRESTADOR la atención del siguiente asunto: {{{{asunto_descripcion}}}}, hasta su conclusión en la instancia contratada.

SEGUNDA. HONORARIOS POR RESULTADO. EL CLIENTE pagará a EL PRESTADOR el {{{{porcentaje_resultado}}}} de las cantidades que efectivamente obtenga con motivo del asunto, ya sea por sentencia, laudo, convenio o cualquier otra forma de terminación. Los honorarios se pagarán en la misma fecha y proporción en que EL CLIENTE reciba dichas cantidades. Si no se obtiene cantidad alguna, EL CLIENTE no pagará honorarios por este concepto.

TERCERA. CONVENIOS. EL CLIENTE decide si acepta o no cualquier propuesta de convenio. EL PRESTADOR le informará de toda propuesta que reciba. Si EL CLIENTE celebra un convenio por su cuenta, pagará los honorarios pactados sobre lo convenido.

CUARTA. GASTOS. {{{{gastos}}}}.

QUINTA. INFORMACIÓN DEL ASUNTO. EL PRESTADOR informará a EL CLIENTE del avance del asunto cuando haya actuaciones relevantes o cuando este lo solicite. EL PRESTADOR no garantiza un resultado determinado.

SEXTA. {_CONFIDENCIALIDAD_CLAUSULA}

SÉPTIMA. REVOCACIÓN. Si EL CLIENTE revoca el mandato sin causa imputable a EL PRESTADOR, pagará los honorarios que correspondan al trabajo realizado, sin perjuicio de lo que resuelva la autoridad competente.

OCTAVA. {_DOMICILIOS}

NOVENA. {_JURISDICCION}

{_LEIDO}""",
    },
    {
        "clave": "confidencialidad", "nombre": "Convenio de confidencialidad", "materia": "mercantil / general",
        "descripcion": "Para compartir información antes de una operación o de contratar servicios.",
        "titulo": "Convenio de confidencialidad",
        "cuerpo": """En {{ciudad}}, el {{fecha}}, celebran el presente convenio {{despacho_nombre}}, representado por {{abogado_nombre}} («EL PRESTADOR»), y {{cliente_nombre}}, con RFC {{cliente_rfc}} («EL CLIENTE»), conforme a las siguientes cláusulas:

PRIMERA. PROPÓSITO. Las partes intercambiarán información con el único fin de {{proposito}}.

SEGUNDA. INFORMACIÓN CONFIDENCIAL. Es confidencial toda información, documento o dato que una parte entregue a la otra con motivo de este convenio, por cualquier medio, salvo la que sea del dominio público, la que la parte receptora ya conociera legítimamente o la que deba revelarse por mandato de autoridad competente, en cuyo caso se avisará a la otra parte.

TERCERA. OBLIGACIONES. La parte que reciba información confidencial la usará solo para el propósito señalado, la compartirá solo con el personal que necesite conocerla y que esté obligado a guardar la misma confidencialidad, y la devolverá o destruirá cuando la otra parte lo solicite.

CUARTA. VIGENCIA. Las obligaciones de este convenio durarán {{anios_confidencialidad}} años contados a partir de su firma.

QUINTA. INCUMPLIMIENTO. La parte que incumpla responderá de los daños y perjuicios que cause, sin perjuicio de las demás acciones que procedan.

SEXTA. JURISDICCIÓN. Para la interpretación y cumplimiento de este convenio las partes se someten a los tribunales competentes de {{ciudad}}.

Las partes aceptan firmar este convenio por medios electrónicos en términos de los artículos 1803 y 1834 bis del Código Civil Federal y sus correlativos locales.""",
    },
    {
        "clave": "en_blanco", "nombre": "Mi propio texto", "materia": "cualquiera",
        "descripcion": "Pegue su contrato. Si escribe {{campos}} entre llaves dobles, aparecen para llenarlos.",
        "titulo": "Contrato", "cuerpo": "",
    },
]

POR_CLAVE = {p["clave"]: p for p in PLANTILLAS}
