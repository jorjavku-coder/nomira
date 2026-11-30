"""Antilavado para notarías (LFPIORPI art. 17 fr. XII, apartado A; reforma DOF 16/07/2025 y Reglamento DOF 27/03/2026).

Qué hace: con el acto y el valor de la operación dice si el acto es actividad vulnerable, si toca identificar al
cliente, si el monto rebasa el umbral de aviso, hasta cuándo se presenta el aviso, por qué sistema y si aplica la
restricción de efectivo. Usa la UMA vigente en la fecha de firma (o de hoy).

Qué NO hace: no presenta avisos ni consulta listas; no sustituye el criterio del notario ni las reglas de carácter
general de la SHCP. Los umbrales se toman del folleto de la Fracción XII del SAT y de la reforma de 2025.
"""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from ..liquidacion.motor import uma

# inciso → (descripción, umbral de aviso en UMA; 0 = siempre)
INCISOS = {
    "a": ("Transmisión o constitución de derechos reales sobre inmuebles", 8000),
    "b": ("Otorgamiento de poderes irrevocables para actos de administración o dominio", 0),
    "c": ("Constitución de personas morales, cambios en su capital y compraventa de acciones o partes sociales", 0),
    "d": ("Constitución o modificación de fideicomisos traslativos de dominio o de garantía", 4000),
    "e": ("Mutuo o crédito con o sin garantía cuando el acreedor no es del sistema financiero", 0),
}
ACTO_INCISO = {
    "compraventa": "a", "compraventa_credito": "a", "donacion": "a", "adjudicacion": "a", "cesion_derechos": "a",
    "poder_irrevocable": "b", "sociedad": "c", "asamblea": "c", "compraventa_acciones": "c", "fideicomiso": "d", "mutuo": "e",
}
UMBRAL_EFECTIVO_INMUEBLES = 8025  # art. 32 fr. I: no se puede pagar en efectivo desde este monto


def _dia17(f: date) -> date:
    a, mes = (f.year + 1, 1) if f.month == 12 else (f.year, f.month + 1)
    return date(a, mes, 17)


def evaluar(acto: str, valor: Decimal | None, fecha_acto: date) -> dict:
    inciso = ACTO_INCISO.get(acto)
    if not inciso:
        return {"aplica": False, "texto": "Este acto no está en la fracción XII, apartado A, del art. 17 de la LFPIORPI.",
                "fundamento": "Art. 17 fr. XII-A LFPIORPI"}
    descripcion, umbral = INCISOS[inciso]
    u = uma(fecha_acto) or uma(date(2026, 2, 1))
    puntos: list[str] = ["Identificar al cliente siempre: expediente único antes o durante el acto (art. 18 fr. I).",
                         "Recabar información del beneficiario controlador; si es persona física, su declaración firmada de si lo conoce.",
                         "Consultar las listas que publica la UIF y la lista del Consejo de Seguridad de la ONU.",
                         "Conservar el expediente 10 años en el domicilio registrado ante la SHCP.",
                         "Si hay indicios de recursos ilícitos o la contraparte aparece en una lista: aviso dentro de 24 horas."]
    umbral_pesos = (u * umbral).quantize(Decimal("0.01")) if umbral else None
    if umbral == 0:
        aviso, motivo = True, "Este acto se avisa siempre, sin importar el monto."
    elif valor is None:
        aviso, motivo = None, f"Capture el valor para saber si rebasa {umbral:,} UMA (${umbral_pesos:,.2f})."
    else:
        aviso = valor >= umbral_pesos
        motivo = (f"El valor capturado (${valor:,.2f}) {'iguala o rebasa' if aviso else 'no llega a'} {umbral:,} UMA (${umbral_pesos:,.2f}).")
    efectivo = None
    if inciso == "a":
        tope = (u * UMBRAL_EFECTIVO_INMUEBLES).quantize(Decimal("0.01"))
        puntos.append("Para el umbral se toma el MAYOR entre precio pactado, valor catastral, valor comercial y monto garantizado; "
                      "capture ese monto como valor de la operación.")
        if valor is not None and valor >= tope:
            efectivo = (f"Prohibido pagar en efectivo o con metales preciosos: el monto iguala o rebasa {UMBRAL_EFECTIVO_INMUEBLES:,} UMA "
                        f"(${tope:,.2f}). Identifique y documente la forma de pago (art. 32).")
        else:
            efectivo = f"Desde {UMBRAL_EFECTIVO_INMUEBLES:,} UMA (${tope:,.2f}) no se puede pagar en efectivo (art. 32)."
    limite = _dia17(fecha_acto)
    canal = "DECLARANOT (avisos de inmuebles de notarios)" if inciso == "a" else "Sistema del Portal de Prevención de Lavado de Dinero (SPPLD), con e.firma"
    return {
        "aplica": True, "inciso": inciso, "actividad": descripcion, "fundamento": f"Art. 17 fr. XII, apartado A, inciso {inciso}) LFPIORPI",
        "uma": str(u), "umbral_uma": umbral or None, "umbral_pesos": str(umbral_pesos) if umbral_pesos else None,
        "aviso": aviso, "motivo": motivo,
        "plazo": limite.isoformat() if aviso else None,
        "plazo_texto": (f"A más tardar el {limite:%d/%m/%Y} (día 17 del mes siguiente al acto). Si no hubo actos avisables en el mes, "
                        "se presenta el informe en cero en la misma fecha.") if aviso is not False else
                       "Sin aviso por monto; revise la acumulación de operaciones del mismo cliente en 6 meses.",
        "canal": canal, "efectivo": efectivo, "puntos": puntos,
        "nota": "Herramienta de apoyo con base en la LFPIORPI y el folleto del SAT; verifique las reglas de carácter general vigentes.",
    }
