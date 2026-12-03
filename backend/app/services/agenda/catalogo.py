"""Catálogo de plazos legales frecuentes por materia (federales y de aplicación nacional).

Es una AYUDA para llenar el cálculo asistido: propone días, tipo de días, cuándo surte efectos la notificación y el
fundamento. El abogado siempre puede cambiarlo y el plazo queda «sin validar» hasta que lo revisa. Solo incluye
leyes federales o nacionales; los códigos locales (civil, familiar, penal anterior) varían por estado y se capturan
como «plazos frecuentes del despacho». Revisado contra los textos vigentes publicados por la Cámara de Diputados.
"""
from __future__ import annotations

REVISADO = "2026-12-03"

# tipo_dias: habiles | naturales | horas (corridas, de momento a momento). En «horas», `dias` son horas.
# surte_efectos: mismo_dia = el plazo corre desde el día hábil siguiente a la notificación;
#                dia_habil_siguiente = la notificación surte efectos al día hábil siguiente y desde el siguiente corre.
PLAZOS: list[dict] = [
    # ---------------------------------------------------------------- amparo (Ley de Amparo)
    {"clave": "amparo_demanda", "materia": "amparo", "nombre": "Demanda de amparo (regla general)", "dias": 15, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Arts. 17, 18 y 19 de la Ley de Amparo",
     "nota": "Hay excepciones: 30 días contra normas autoaplicativas y otros plazos en materia agraria, penal o por privación de libertad (art. 17)."},
    {"clave": "amparo_autoaplicativa", "materia": "amparo", "nombre": "Amparo contra norma general autoaplicativa", "dias": 30, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Art. 17, fr. I de la Ley de Amparo"},
    {"clave": "amparo_revision", "materia": "amparo", "nombre": "Recurso de revisión en amparo", "dias": 10, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Art. 86 de la Ley de Amparo"},
    {"clave": "amparo_queja", "materia": "amparo", "nombre": "Recurso de queja en amparo (regla general)", "dias": 5, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Art. 98 de la Ley de Amparo",
     "nota": "Contra la concesión o negativa de la suspensión de plano o provisional el plazo es de dos días hábiles (art. 98, fr. I)."},
    {"clave": "amparo_reclamacion", "materia": "amparo", "nombre": "Recurso de reclamación en amparo", "dias": 3, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Art. 104 de la Ley de Amparo"},
    # ---------------------------------------------------------------- laboral (Ley Federal del Trabajo)
    {"clave": "lft_contestacion", "materia": "laboral", "nombre": "Contestación de demanda laboral", "dias": 15, "tipo_dias": "habiles",
     "surte_efectos": "mismo_dia", "fundamento": "Arts. 747 y 873-A de la Ley Federal del Trabajo",
     "nota": "Cuenta desde el emplazamiento; las notificaciones personales surten efectos el día en que se practican (art. 747)."},
    {"clave": "lft_replica", "materia": "laboral", "nombre": "Réplica (procedimiento ordinario laboral)", "dias": 8, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Art. 873-B de la Ley Federal del Trabajo"},
    {"clave": "lft_contrarreplica", "materia": "laboral", "nombre": "Contrarréplica (procedimiento ordinario laboral)", "dias": 5, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Art. 873-B de la Ley Federal del Trabajo"},
    {"clave": "lft_amparo_directo", "materia": "laboral", "nombre": "Amparo directo contra sentencia laboral", "dias": 15, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Arts. 17 y 18 de la Ley de Amparo"},
    # ---------------------------------------------------------------- penal (CNPP y Constitución)
    {"clave": "cnpp_retencion", "materia": "penal", "nombre": "Retención ante el Ministerio Público", "dias": 48, "tipo_dias": "horas",
     "surte_efectos": "mismo_dia", "fundamento": "Art. 16, párrafo décimo de la Constitución",
     "nota": "Desde que la persona queda a disposición del MP. Plazo de 96 horas en delincuencia organizada."},
    {"clave": "cnpp_retencion_do", "materia": "penal", "nombre": "Retención en delincuencia organizada", "dias": 96, "tipo_dias": "horas",
     "surte_efectos": "mismo_dia", "fundamento": "Art. 16, párrafo décimo de la Constitución"},
    {"clave": "cnpp_vinculacion", "materia": "penal", "nombre": "Término constitucional para resolver la vinculación a proceso", "dias": 72, "tipo_dias": "horas",
     "surte_efectos": "mismo_dia", "fundamento": "Art. 19 de la Constitución y arts. 313 y 314 del CNPP",
     "nota": "Desde que la persona imputada fue puesta a disposición del juez de control."},
    {"clave": "cnpp_ampliacion", "materia": "penal", "nombre": "Término constitucional ampliado (a solicitud de la defensa)", "dias": 144, "tipo_dias": "horas",
     "surte_efectos": "mismo_dia", "fundamento": "Art. 19 de la Constitución y art. 313 del CNPP"},
    {"clave": "cnpp_apelacion_auto", "materia": "penal", "nombre": "Apelación contra auto del juez de control", "dias": 3, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Arts. 94 y 471 del CNPP",
     "nota": "Si hay persona privada de libertad, todos los días y horas son hábiles (art. 94). Ajuste el tipo de días si aplica."},
    {"clave": "cnpp_apelacion_sentencia_control", "materia": "penal", "nombre": "Apelación contra sentencia definitiva del juez de control", "dias": 5, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Art. 471 del CNPP"},
    {"clave": "cnpp_apelacion_enjuiciamiento", "materia": "penal", "nombre": "Apelación contra sentencia del tribunal de enjuiciamiento", "dias": 10, "tipo_dias": "habiles",
     "surte_efectos": "mismo_dia", "fundamento": "Art. 471 del CNPP"},
    {"clave": "cnpp_revocacion", "materia": "penal", "nombre": "Recurso de revocación (resolución dictada fuera de audiencia)", "dias": 2, "tipo_dias": "habiles",
     "surte_efectos": "mismo_dia", "fundamento": "Art. 465 del CNPP"},
    # ---------------------------------------------------------------- civil federal (CFPC)
    {"clave": "cfpc_contestacion", "materia": "civil", "nombre": "Contestación de demanda (Código Federal de Procedimientos Civiles)", "dias": 9, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Art. 327 del CFPC",
     "nota": "Solo juicios civiles federales. En los estados aplica su código local o, donde ya rige, el Código Nacional de Procedimientos Civiles y Familiares."},
    {"clave": "cfpc_apelacion_sentencia", "materia": "civil", "nombre": "Apelación contra sentencia definitiva (CFPC)", "dias": 5, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Art. 241 del CFPC"},
    {"clave": "cfpc_apelacion_auto", "materia": "civil", "nombre": "Apelación contra auto o interlocutoria (CFPC)", "dias": 3, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Art. 241 del CFPC"},
    # ---------------------------------------------------------------- mercantil (Código de Comercio)
    {"clave": "ccom_ejecutivo", "materia": "mercantil", "nombre": "Pagar u oponerse en juicio ejecutivo mercantil", "dias": 8, "tipo_dias": "habiles",
     "surte_efectos": "mismo_dia", "fundamento": "Arts. 1075 y 1396 del Código de Comercio",
     "nota": "Cuenta desde el requerimiento de pago, embargo y emplazamiento."},
    {"clave": "ccom_ordinario", "materia": "mercantil", "nombre": "Contestación en juicio ordinario mercantil", "dias": 15, "tipo_dias": "habiles",
     "surte_efectos": "mismo_dia", "fundamento": "Arts. 1075 y 1378 del Código de Comercio"},
    {"clave": "ccom_apelacion_sentencia", "materia": "mercantil", "nombre": "Apelación contra sentencia definitiva mercantil", "dias": 9, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Art. 1079, fr. I del Código de Comercio",
     "nota": "Verifique si el juicio es de cuantía apelable (art. 1339)."},
    {"clave": "ccom_apelacion_auto", "materia": "mercantil", "nombre": "Apelación contra auto o interlocutoria mercantil", "dias": 6, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Art. 1079, fr. II del Código de Comercio"},
    # ---------------------------------------------------------------- administrativo y fiscal (LFPCA y CFF)
    {"clave": "lfpca_demanda", "materia": "administrativo", "nombre": "Demanda de nulidad ante el TFJA (vía ordinaria)", "dias": 30, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Arts. 13, fr. I y 70 de la Ley Federal de Procedimiento Contencioso Administrativo"},
    {"clave": "lfpca_contestacion", "materia": "administrativo", "nombre": "Contestación de demanda ante el TFJA", "dias": 30, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Art. 19 de la Ley Federal de Procedimiento Contencioso Administrativo"},
    {"clave": "cff_revocacion", "materia": "fiscal", "nombre": "Recurso de revocación ante el SAT", "dias": 30, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Arts. 12, 121 y 135 del Código Fiscal de la Federación"},
    {"clave": "fiscal_nulidad", "materia": "fiscal", "nombre": "Demanda de nulidad contra resolución fiscal (TFJA)", "dias": 30, "tipo_dias": "habiles",
     "surte_efectos": "dia_habil_siguiente", "fundamento": "Art. 13, fr. I de la Ley Federal de Procedimiento Contencioso Administrativo"},
    # ---------------------------------------------------------------- agrario (Ley Agraria)
    {"clave": "agraria_revision", "materia": "agrario", "nombre": "Recurso de revisión ante el Tribunal Superior Agrario", "dias": 10, "tipo_dias": "habiles",
     "surte_efectos": "mismo_dia", "fundamento": "Art. 199 de la Ley Agraria"},
]

POR_CLAVE = {p["clave"]: p for p in PLAZOS}


def para_materia(materia: str | None) -> list[dict]:
    """Los de la materia primero; amparo se ofrece en todas porque cualquier asunto puede terminar en amparo."""
    if not materia:
        return PLAZOS
    propios = [p for p in PLAZOS if p["materia"] == materia]
    return propios + [p for p in PLAZOS if p["materia"] == "amparo" and materia != "amparo"]
