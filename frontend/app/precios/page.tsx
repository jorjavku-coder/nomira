"use client";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { BotonTema } from "@/components/Tema";
import Logo from "@/components/Logo";
import { mxn } from "@/lib/api";
import { FUNDADOR, PRUEBA, textoPrueba } from "@/lib/cta";

/** Usos del asistente IA incluidos al mes según los usuarios del plan (backend: services/asistente/base.py). */
const usosIA = (usuarios: number) => (usuarios <= 1 ? 30 : usuarios <= 5 ? 100 : usuarios <= 12 ? 250 : 600);

const entero = (v: string) => mxn(v).replace(/\.00$/, "");
async function pedir(ruta: string, cuerpo?: unknown) {
  const r = await fetch(`/api/precios${ruta}`, cuerpo === undefined ? undefined : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(typeof j.detail === "string" ? j.detail : "No se pudo calcular. Revise su selección."), { status: r.status });
  return j;
}

/** Precios públicos con carrito: la persona arma su plan, ve el total (lo calcula el servidor) y recibe su cotización formal. */
export default function Precios() {
  const [cat, setCat] = useState<any>(null);
  const [oculto, setOculto] = useState(false);
  const [paq, setPaq] = useState<number | null>(null);
  const [mods, setMods] = useState<string[]>([]);
  const [per, setPer] = useState("mensual");
  const [usuarios, setUsuarios] = useState(0);
  const [cupon, setCupon] = useState("");
  const [cuponAplicado, setCuponAplicado] = useState("");
  const [calc, setCalc] = useState<any>(null);
  const [error, setError] = useState("");
  const [errorCupon, setErrorCupon] = useState("");
  const [pagar, setPagar] = useState<string | null>(null);
  const [prueba, setPrueba] = useState<string | null>(null);
  const [para, setPara] = useState<"despacho" | "empresa">("despacho");  // ?para=empresa abre la pestaña de empresas
  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    const deEmpresa = q.get("para") === "empresa";
    const planPedido = q.get("plan");  // /precios?para=empresa&plan=empresa_basica abre ese plan ya elegido
    if (deEmpresa) setPara("empresa");
    fetch("/api/publico").then((r) => r.json()).then((p) => setPrueba(textoPrueba(p))).catch(() => {});
    pedir("").then((c) => {
      c.paquetes.sort((a: any, b: any) => (a.segmento === b.segmento ? 0 : a.segmento === "independiente" ? -1 : 1));  // primero los independientes, en el orden del catálogo
      setCat(c);
      const empresas = c.paquetes.filter((p: any) => p.segmento === "empresa");
      const inicial = (deEmpresa && (empresas.find((p: any) => p.clave === planPedido) || empresas.find((p: any) => p.destacado) || empresas[0]))
        || c.paquetes.find((p: any) => p.clave === "independiente_pensiones") || c.paquetes.find((p: any) => p.segmento !== "empresa") || c.paquetes[0];
      setPaq(inicial?.id ?? null); setMods(inicial?.modulos_fijos || []); setPer(c.periodicidades[0]?.clave || "mensual"); })
      .catch((e) => { if (e.status === 404) setOculto(true); else setError(e.message); });
  }, []);
  const paquete = cat?.paquetes.find((p: any) => p.id === paq);
  const fijos: string[] = paquete?.modulos_fijos || [];
  const independiente = paquete?.segmento === "independiente";
  const pctAnual = Number(cat?.descuento_anual_pct || 0);
  const factor = per === "anual" && pctAnual > 0 ? 1 - pctAnual / 100 : 1;
  const entrada = useMemo(() => ({ paquete_id: paq, modulos: mods, periodicidad: per, usuarios_extra: usuarios, cupon: cuponAplicado || null }), [paq, mods, per, usuarios, cuponAplicado]);
  useEffect(() => {
    if (!paq) { setCalc(null); return; }
    const t = setTimeout(() => pedir("/calcular", entrada).then((r) => { setCalc(r); setError(""); }).catch((e) => {
      if (cuponAplicado) { setErrorCupon(e.message); setCuponAplicado(""); } else { setCalc(null); setError(e.message); }
    }), 250);
    return () => clearTimeout(t);
  }, [entrada, paq, cuponAplicado]);
  const elegirPaquete = (p: any) => {
    const antes: string[] = paquete?.modulos_fijos || [];
    setPaq(p.id);
    setMods([...new Set([...(p.modulos_fijos || []), ...mods.filter((x) => !antes.includes(x))])]);
  };
  const cambiarPara = (k: "despacho" | "empresa") => {
    setPara(k);
    const lista = (cat?.paquetes || []).filter((p: any) => (k === "empresa") === (p.segmento === "empresa"));
    const p = (k === "empresa" ? lista.find((x: any) => x.destacado) : lista.find((x: any) => x.clave === "independiente_pensiones")) || lista[0];
    if (p) { setPaq(p.id); setMods(p.modulos_fijos || []); }
    try { window.history.replaceState(null, "", k === "empresa" ? "/precios?para=empresa" : "/precios"); } catch { /* nada */ }
  };
  const alternar = (k: string) => { if (!fijos.includes(k)) setMods(mods.includes(k) ? mods.filter((x) => x !== k) : [...mods, k]); };
  const aElegir = paquete ? Math.max(paquete.modulos_incluidos - fijos.length, 0) : 0;
  const elegibles = mods.filter((x) => !fijos.includes(x) && !(independiente && cat?.modulos.find((m: any) => m.clave === x)?.no_incluible_independiente));
  const incluidos = [...fijos, ...elegibles.slice(0, aElegir)];
  const especialidades = (cat?.modulos || []).filter((x: any) => !x.nucleo && x.precio_adicional);
  // Enfoque: las especialidades de las 5 materias principales van al frente; RH (empresas cliente) y Escrituración
  // (notarías) siguen a la venta, en «Más módulos».
  const SECUNDARIAS = ["rh", "escrituracion"];
  const principales = especialidades.filter((x: any) => !SECUNDARIAS.includes(x.clave));
  const secundarias = especialidades.filter((x: any) => SECUNDARIAS.includes(x.clave));
  const nucleo = (cat?.modulos || []).filter((x: any) => x.nucleo);
  const precioAdicional = (x: any) => (!independiente && !x.precio_fijo && cat?.especialidad_despacho ? cat.especialidad_despacho : x.precio_adicional);
  const textoEspecialidades = (p: any) => (p.modulos_fijos?.length
    ? `Incluye ${p.modulos_fijos.map((k: string) => cat.modulos.find((m: any) => m.clave === k)?.nombre?.split(/[,(]/)[0].trim()).join(", ")}`
    : p.segmento !== "independiente" && p.modulos_incluidos >= especialidades.length ? "Todas las especialidades"
    : `${p.modulos_incluidos} ${p.modulos_incluidos === 1 ? "especialidad" : "especialidades"} a elegir${p.segmento === "independiente" ? " (no escrituración)" : ""}`);
  // En planes de despacho se muestra cuánto sale cada usuario: debe bajar conforme el plan crece.
  const porUsuario = (p: any) => Math.round((Number(p.precio_mensual) * factor) / p.usuarios);
  const tarjeta = (p: any) => {
    // «Recomendado» lo decide el panel (plan destacado); si ninguno está destacado, Independiente Pensiones.
    const recomendado = cat?.paquetes.some((x: any) => x.destacado) ? !!p.destacado : p.clave === "independiente_pensiones";
    return (
      <button key={p.id} onClick={() => elegirPaquete(p)} aria-pressed={paq === p.id}
        className={`tarjeta relative p-5 text-left transition ${paq === p.id ? "ring-2 ring-turquesa" : "hover:-translate-y-0.5"} ${recomendado ? "border-turquesa" : ""}`}>
        {recomendado && <span className="absolute -top-2.5 left-4 rounded-full bg-turquesa px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide text-white">Recomendado</span>}
        <p className="font-bold text-marino">{p.nombre}</p>
        <p className="mt-1">{factor < 1 && <span className="mr-1.5 text-base text-slate-400 line-through">{entero(p.precio_mensual)}</span>}
          <span className="font-marca text-3xl font-extrabold text-marino">{mxn((Number(p.precio_mensual) * factor).toFixed(2)).replace(/\.00$/, "")}</span><span className="text-sm text-slate-500"> /mes + IVA</span></p>
        {factor < 1 && <p className="text-xs font-semibold text-emerald-700">pagando anual</p>}
        <ul className="mt-3 space-y-1 text-sm text-slate-600">
          <li>✓ {textoEspecialidades(p)}</li>
          <li>✓ {p.usuarios} {p.usuarios === 1 ? "usuario" : "usuarios"} · {p.almacenamiento_gb} GB</li>
          <li>✓ Agenda de plazos, portal del cliente y cobranza</li>
          <li>✓ {p.ia_usos ?? usosIA(p.usuarios)} usos de IA al mes incluidos</li></ul>
        {p.usuarios > 1 && <p className="mt-2 text-xs font-semibold text-turquesa-700">Equivale a ${porUsuario(p).toLocaleString("es-MX")} por usuario al mes</p>}
        {p.descripcion && <p className="mt-2 text-xs text-slate-500">{p.descripcion}</p>}
      </button>);
  };

  const tarjetaEmpresa = (p: any) => (
    <button key={p.id} onClick={() => elegirPaquete(p)} aria-pressed={paq === p.id}
      className={`tarjeta relative p-5 text-left transition ${paq === p.id ? "ring-2 ring-turquesa" : "hover:-translate-y-0.5"} ${p.destacado ? "border-turquesa" : ""}`}>
      {p.destacado && <span className="absolute -top-2.5 left-4 rounded-full bg-turquesa px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide text-white">Recomendado</span>}
      <p className="font-bold text-marino">{p.nombre}</p>
      <p className="text-sm font-semibold text-turquesa-700">Hasta {p.max_trabajadores} trabajadores</p>
      <p className="mt-1">{factor < 1 && <span className="mr-1.5 text-base text-slate-400 line-through">{entero(p.precio_mensual)}</span>}
        <span className="font-marca text-3xl font-extrabold text-marino">{mxn((Number(p.precio_mensual) * factor).toFixed(2)).replace(/\.00$/, "")}</span><span className="text-sm text-slate-500"> /mes + IVA</span></p>
      {factor < 1 && <p className="text-xs font-semibold text-emerald-700">pagando anual</p>}
      <ul className="mt-3 space-y-1 text-sm text-slate-600">
        <li>✓ Todo lo de Nomira Empresas</li>
        <li>✓ {p.usuarios} {p.usuarios === 1 ? "persona" : "personas"} administrando · {p.almacenamiento_gb} GB</li>
        <li>✓ Cada trabajador con su portal y checador en el celular</li></ul>
      {p.max_trabajadores && <p className="mt-2 text-xs font-semibold text-turquesa-700">Equivale a ${Math.round((Number(p.precio_mensual) * factor) / p.max_trabajadores).toLocaleString("es-MX")} por trabajador al mes</p>}
    </button>);

  if (oculto) return <Marco><div className="tarjeta mx-auto max-w-xl p-10 text-center"><h1 className="font-marca text-3xl font-extrabold text-marino">Cotice su plan</h1>
    <p className="mt-2 text-slate-600">Por ahora preparamos cada cotización a la medida.</p><Link href="/#informes" className="btn-turquesa mt-5 inline-block">Pedir información</Link></div></Marco>;
  const indep = cat?.paquetes.filter((p: any) => p.segmento === "independiente") || [];
  const desp = cat?.paquetes.filter((p: any) => p.segmento === "despacho") || [];
  const emp = cat?.paquetes.filter((p: any) => p.segmento === "empresa") || [];
  const esEmpresa = para === "empresa" && emp.length > 0;
  const casilla = (x: any) => {
    const sel = mods.includes(x.clave), inc = incluidos.includes(x.clave), fija = fijos.includes(x.clave);
    return <label key={x.clave} className={`tarjeta flex items-start gap-3 p-4 transition ${fija ? "cursor-default" : "cursor-pointer"} ${sel ? "ring-2 ring-turquesa" : ""}`}>
      <input type="checkbox" className="mt-1 h-4 w-4 accent-turquesa" checked={sel} disabled={fija} onChange={() => alternar(x.clave)} aria-label={x.nombre} />
      <span className="min-w-0 flex-1"><span className="flex items-center justify-between gap-2"><b className="text-marino">{x.nombre}</b>
        <span className={`shrink-0 text-xs font-bold ${inc ? "text-emerald-700" : "text-slate-500"}`}>{fija ? "En su plan" : inc ? "Incluida" : `+${mxn((Number(precioAdicional(x)) * factor).toFixed(2)).replace(/\.00$/, "")}/mes`}</span></span>
        {x.descripcion && <span className="mt-0.5 block text-xs text-slate-500">{x.descripcion}</span>}</span></label>;
  };
  return (
    <Marco>
      {prueba && <p role="status" className="mb-5 flex flex-wrap items-center gap-3 rounded-xl border border-turquesa/30 bg-turquesa-50 px-4 py-3 text-sm text-marino">
        <span>¿Quiere probar antes de pagar? Cree su cuenta, sin tarjeta.</span>
        <Link href={esEmpresa ? `${PRUEBA}&tipo=empresa` : PRUEBA} className="btn-turquesa px-4 py-1.5 text-sm">{prueba}</Link></p>}
      <p className="text-xs font-bold uppercase tracking-wider text-turquesa-700">Precios en pesos mexicanos, más IVA</p>
      <h1 className="mt-2 font-marca text-3xl font-extrabold text-marino sm:text-4xl">{esEmpresa ? "Nomira para tu empresa: un precio según tus trabajadores" : "Arme su plan y reciba su cotización al instante"}</h1>
      <p className="mt-2 max-w-3xl text-slate-600">{esEmpresa
        ? "Checador en el celular, calendario de cumplimiento, recursos humanos, contratos, finiquitos y juicios en un solo lugar. Ves el total con IVA y te llega tu cotización formal para aceptarla y pagarla en línea."
        : "Todos los planes incluyen agenda de plazos, portal del cliente, prospectos y asistente IA. Sume solo las especialidades que use. Verá el total con IVA y le llega su cotización formal para aceptarla y pagarla en línea."}</p>
      {emp.length > 0 && <div className="mt-5 flex w-fit flex-wrap rounded-2xl bg-white p-1 ring-1 ring-crema-300" role="tablist" aria-label="¿Para quién es?">
        {([["despacho", "⚖️ Soy despacho o notaría"], ["empresa", "🏢 Soy empresa o negocio"]] as const).map(([k, t]) => (
          <button key={k} role="tab" aria-selected={para === k} onClick={() => cambiarPara(k)}
            className={`rounded-xl px-5 py-2.5 text-sm font-bold ${para === k ? "bg-marino text-white" : "text-marino hover:bg-crema"}`}>{t}</button>))}</div>}
      <div className="mt-4 flex flex-wrap gap-3 text-sm">
        {cat?.fundador?.vigente !== false && <p className="rounded-xl bg-turquesa-50 px-4 py-2 font-semibold text-marino">🚀 {FUNDADOR}</p>}
        <p className="rounded-xl bg-white px-4 py-2 font-semibold text-marino ring-1 ring-crema-300">{esEmpresa ? "Pagas por tamaño de empresa, no por módulo" : "Se paga por despacho, no por abogado"}</p>
      </div>
      {!cat && !error && <p className="mt-8 text-sm text-slate-500">Cargando precios…</p>}
      {cat && <div className="mt-8 grid gap-6 lg:grid-cols-[minmax(0,1fr)_380px]">
        <div className="space-y-6">
          {cat.periodicidades.length > 1 && <div className="flex w-fit rounded-xl bg-white p-1 ring-1 ring-crema-300" role="radiogroup" aria-label="Forma de pago">
            {cat.periodicidades.map((p: any) => <button key={p.clave} role="radio" aria-checked={per === p.clave} onClick={() => setPer(p.clave)}
              className={`rounded-lg px-4 py-2 text-sm font-semibold ${per === p.clave ? "bg-marino text-white" : "text-slate-600"}`}>Pago {p.nombre.toLowerCase()}
              {p.clave === "anual" && pctAnual > 0 && <span className={`ml-1.5 rounded-full px-1.5 py-0.5 text-[11px] font-bold ${per === p.clave ? "bg-turquesa text-white" : "bg-emerald-100 text-emerald-800"}`}>−{pctAnual}%</span>}</button>)}</div>}
          {per === "anual" && pctAnual > 0 && <p className="-mt-3 text-sm font-semibold text-emerald-700">Pagando el año por adelantado ahorra {pctAnual}% en su suscripción.</p>}

          {esEmpresa ? <>
          <section aria-labelledby="t-paq-e"><h2 id="t-paq-e" className="text-lg font-bold text-marino">1. ¿Cuántos trabajadores tienes?</h2>
            <div className="mt-3 grid gap-3 sm:grid-cols-3">{emp.map(tarjetaEmpresa)}</div>
            <p className="mt-3 text-sm text-slate-600">¿Más de {Math.max(...emp.map((p: any) => p.max_trabajadores || 0))} trabajadores o varias razones sociales? <Link href="/empresas#informes" className="font-semibold text-turquesa-700 underline">Te preparamos una cotización</Link>.</p></section>
          <section aria-labelledby="t-inc-e" className="tarjeta p-5">
            <h2 id="t-inc-e" className="font-bold text-marino">Incluido en todos los planes de empresa</h2>
            <ul className="mt-2 grid gap-1.5 text-sm text-slate-700 sm:grid-cols-2">
              <li>✓ Asistencias: checador en el celular y Excel para la STPS</li><li>✓ Calendario de cumplimiento (46 horas, NOM-035, REPSE, IMSS, PTU)</li>
              <li>✓ Recursos humanos y portal de cada trabajador</li><li>✓ Contratos con firma electrónica</li>
              <li>✓ Finiquitos y liquidaciones con la LFT</li><li>✓ Juicios de la empresa con plazos y avisos</li>
              <li>✓ Asistente con IA y novedades del DOF</li><li>✓ Avisos en el celular</li></ul>
            <p className="mt-3 rounded-xl bg-crema px-3 py-2 text-xs text-slate-600">Si tienes un despacho que te asesora, también puede usar Nomira y trabajar contigo en el mismo lugar.</p></section>
          </> : <>
          <section aria-labelledby="t-paq"><h2 id="t-paq" className="text-lg font-bold text-marino">1. Elija su plan</h2>
            {indep.length > 0 && <><p className="mt-3 text-sm font-semibold text-slate-600">Para el abogado independiente (1 usuario)</p>
              <div className="mt-2 grid gap-3 sm:grid-cols-2">{indep.map(tarjeta)}</div></>}
            {desp.length > 0 && <><p className="mt-5 text-sm font-semibold text-slate-600">Para despachos</p>
              <div className={`mt-2 grid gap-3 sm:grid-cols-2 ${desp.length === 3 ? "xl:grid-cols-3" : ""}`}>{desp.map(tarjeta)}</div></>}</section>

          {nucleo.length > 0 && <section aria-labelledby="t-nucleo" className="tarjeta p-5">
            <h2 id="t-nucleo" className="font-bold text-marino">Incluido en todos los planes</h2>
            <ul className="mt-2 grid gap-1.5 text-sm text-slate-700 sm:grid-cols-2">
              {nucleo.map((x: any) => <li key={x.clave}>✓ {x.nombre}</li>)}
              <li>✓ Clientes y cobranza</li><li>✓ Registro de horas y reportes del despacho</li>
              <li>✓ Tesis, asistente IA y Club Nomira</li></ul>
            <p className="mt-3 rounded-xl bg-crema px-3 py-2 text-xs text-slate-600"><b className="text-marino">¿Ya paga ChatGPT o Claude?</b> La IA de Nomira no se cobra aparte
              y no los sustituye: conoce sus asuntos y cita solo tesis reales. Si usa Claude, conéctelo gratis a Nomira con el{" "}
              <Link href="/conector-claude" className="font-semibold text-turquesa-700 underline">conector para Claude</Link>.</p></section>}

          <section aria-labelledby="t-mods"><h2 id="t-mods" className="text-lg font-bold text-marino">2. Sus especialidades</h2>
            {paquete && <p className="text-sm text-slate-500">{fijos.length ? `Su plan ya trae ${fijos.length === 1 ? "esta especialidad" : "estas especialidades"}; puede sumar otras.`
              : `Las primeras ${aElegir} que marque van incluidas${independiente ? " (escrituración se cobra aparte)" : ""}; las demás se suman a su mensualidad.`}</p>}
            <div className="mt-3 grid gap-2 sm:grid-cols-2">{principales.map((x: any) => casilla(x))}</div>
            {secundarias.length > 0 && <details className="mt-3" open={secundarias.some((x: any) => mods.includes(x.clave))}>
              <summary className="cursor-pointer text-sm font-semibold text-turquesa-700">Más módulos: Recursos humanos y Escrituración</summary>
              <p className="mt-1 text-xs text-slate-500">Recursos humanos es para despachos que asesoran empresas; Escrituración, para notarías.</p>
              <div className="mt-2 grid gap-2 sm:grid-cols-2">{secundarias.map((x: any) => casilla(x))}</div></details>}
            {!independiente && cat.especialidad_despacho && <p className="mt-2 text-xs text-slate-500">En los planes de despacho, cada especialidad adicional cuesta {entero(cat.especialidad_despacho)} al mes (escrituración, {entero(especialidades.find((x: any) => x.precio_fijo)?.precio_adicional || "490")}).</p>}</section>
          </>}

          {cat.usuario_extra && <section aria-labelledby="t-us" className="tarjeta flex flex-wrap items-center justify-between gap-3 p-5">
            <div><h2 id="t-us" className="font-bold text-marino">{esEmpresa ? "2. ¿Más personas administrando?" : "3. ¿Necesita más usuarios?"}</h2>
              <p className="text-sm text-slate-500">{esEmpresa ? `${paquete ? `Tu plan incluye ${paquete.usuarios} (RH, dueño, contador). ` : ""}Los trabajadores no cuentan: cada uno entra con su portal. Persona adicional: ${entero(cat.usuario_extra)}/mes.`
                : `${paquete ? `Su plan incluye ${paquete.usuarios}. ` : ""}Cada usuario adicional: ${entero(cat.usuario_extra)}/mes.`}</p></div>
            <div className="flex items-center gap-2"><button className="btn-sec h-10 w-10 p-0" aria-label="Quitar un usuario" onClick={() => setUsuarios(Math.max(0, usuarios - 1))}>−</button>
              <span className="w-10 text-center text-lg font-bold tabular-nums" aria-live="polite">{usuarios}</span>
              <button className="btn-sec h-10 w-10 p-0" aria-label="Agregar un usuario" onClick={() => setUsuarios(Math.min(200, usuarios + 1))}>+</button></div>
          </section>}
        </div>

        <aside className="lg:sticky lg:top-4 lg:self-start">
          <div className="tarjeta space-y-4 p-6" aria-live="polite">
            <p className="text-xs font-bold uppercase tracking-wider text-slate-500">🛒 Su plan</p>
            {calc ? <>
              <ul className="space-y-1.5 text-sm">{calc.lineas.map((l: any, k: number) => (
                <li key={k} className={`flex justify-between gap-3 ${Number(l.importe) < 0 ? "font-semibold text-emerald-700" : "text-slate-700"}`}><span>{l.concepto}{l.cantidad > 1 ? ` × ${l.cantidad}` : ""}</span><span className="tabular-nums">{Number(l.importe) < 0 ? `−${mxn((-Number(l.importe)).toFixed(2))}` : mxn(l.importe)}</span></li>))}
                <li className="flex justify-between gap-3 text-emerald-700"><span>Lo incluido en su plan</span><span>Incluido</span></li></ul>
              <dl className="space-y-1 border-t border-crema-300 pt-3 text-sm">
                {calc.cupon && <div className="flex justify-between text-emerald-700"><dt>Cupón {calc.cupon.codigo}</dt><dd className="tabular-nums">−{mxn(calc.cupon.importe)}</dd></div>}
                <div className="flex justify-between"><dt className="text-slate-500">Subtotal</dt><dd className="tabular-nums">{mxn(calc.base_iva)}</dd></div>
                <div className="flex justify-between"><dt className="text-slate-500">IVA {Number(calc.iva_pct)}%</dt><dd className="tabular-nums">{mxn(calc.iva)}</dd></div></dl>
              <div><p className="text-xs text-slate-500">Total {calc.periodicidad.meses === 1 ? "al mes" : `por ${calc.periodicidad.meses} meses`}</p>
                <p className="font-marca text-4xl font-extrabold text-marino" data-prueba="total">{mxn(calc.total)}</p>
                {calc.periodicidad.meses > 1 && <p className="text-xs text-slate-500">Equivale a {mxn(String((Number(calc.total) / calc.periodicidad.meses).toFixed(2)))} al mes con IVA{calc.descuento_anual ? `; ahorra ${mxn((Number(calc.descuento_anual.importe) * (1 + Number(calc.iva_pct) / 100)).toFixed(2))} en el año` : ""}.</p>}</div>
            </> : <p className="text-sm text-slate-500">{paq ? "Calculando…" : "Elija un plan para ver el total."}</p>}
            {error && <p role="alert" className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p>}
            <div className="flex gap-2"><input className="campo" placeholder="Cupón (opcional)" aria-label="Cupón" value={cupon} onChange={(e) => setCupon(e.target.value.toUpperCase())} />
              <button className="btn-sec" disabled={!cupon.trim() || !paq} onClick={() => { setErrorCupon(""); setCuponAplicado(cupon.trim()); }}>Aplicar</button></div>
            {errorCupon && <p role="alert" className="text-sm text-red-700">{errorCupon}</p>}
            <button className="btn-turquesa w-full py-3 text-base" disabled={!calc} onClick={() => setPagar(calc.total)}>Contratar este plan</button>
            <p className="text-xs text-slate-500">Recibirá una cotización formal con folio, válida {cat.vigencia_dias} días.{cat.formas_pago.length ? ` Formas de pago: ${cat.formas_pago.join(", ")}.` : ""}</p>
          </div>
        </aside>
      </div>}
      {!cat && error && <p role="alert" className="mt-6 text-sm text-red-700">{error}</p>}
      {pagar && <Datos entrada={entrada} total={pagar} empresa={esEmpresa} onCerrar={() => setPagar(null)} />}
    </Marco>
  );
}

function Marco({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-crema">
      <header className="border-b border-crema-300 bg-white/70 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-5 py-3">
          <Link href="/" aria-label="Nomira, inicio"><Logo /></Link>
          <div className="flex items-center gap-3 text-sm"><BotonTema />
            <Link href="/login" className="btn-sec">Iniciar sesión</Link></div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-5 py-10">{children}</main>
    </div>
  );
}

function Datos({ entrada, total, empresa, onCerrar }: { entrada: any; total: string; empresa?: boolean; onCerrar: () => void }) {
  const [f, setF] = useState({ contacto: "", despacho: "", email: "", telefono: "", sitio_web: "" });
  const [acepto, setAcepto] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState("");
  const [listo, setListo] = useState<any>(null);
  const pon = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value });
  const enviar = async (e: React.FormEvent) => {
    e.preventDefault(); setError(""); setEnviando(true);
    try { setListo(await pedir("/cotizar", { ...entrada, ...f, telefono: f.telefono || null, acepto })); } catch (err: any) { setError(err.message); } finally { setEnviando(false); }
  };
  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-marino-900/55 p-4 backdrop-blur-sm" role="dialog" aria-modal="true" aria-label="Datos para su cotización">
      <div className="tarjeta mt-8 w-full max-w-lg p-6 shadow-flotante">
        {listo ? <div className="text-center">
          <p className="text-4xl" aria-hidden>🎉</p>
          <h2 className="mt-2 text-2xl font-bold text-marino">Su cotización {listo.folio} está lista</h2>
          <p className="mt-1 text-slate-600">Total: <b className="text-marino">{mxn(listo.total)}</b> con IVA.</p>
          <p className="mt-2 text-sm text-slate-600">{listo.correo_enviado ? "También se la enviamos a su correo con el PDF." : "Guarde este enlace: ahí puede verla, descargarla en PDF y pagarla."}</p>
          <a href={listo.url} className="btn-turquesa mt-5 inline-block w-full py-3 text-base">Ver, aceptar y pagar mi cotización</a>
          <button className="mt-3 text-sm text-slate-500 hover:underline" onClick={onCerrar}>Cerrar</button>
        </div> : <form onSubmit={enviar} className="space-y-3">
          <div className="flex items-start justify-between gap-3"><div><h2 className="text-xl font-bold text-marino">¿A nombre de quién?</h2>
            <p className="text-sm text-slate-500">Total de su plan: <b className="text-marino">{mxn(total)}</b> con IVA.</p></div>
            <button type="button" className="btn-sec" onClick={onCerrar}>Cerrar</button></div>
          <label className="block"><span className="etiqueta">Su nombre</span><input className="campo" required minLength={2} autoComplete="name" value={f.contacto} onChange={pon("contacto")} /></label>
          <label className="block"><span className="etiqueta">{empresa ? "Empresa o negocio" : "Despacho o notaría"}</span><input className="campo" required minLength={2} autoComplete="organization" value={f.despacho} onChange={pon("despacho")} /></label>
          <label className="block"><span className="etiqueta">Correo electrónico</span><input className="campo" type="email" required autoComplete="email" value={f.email} onChange={pon("email")} /></label>
          <label className="block"><span className="etiqueta">Teléfono (opcional)</span><input className="campo" type="tel" autoComplete="tel" value={f.telefono} onChange={pon("telefono")} /></label>
          <input className="hidden" tabIndex={-1} autoComplete="off" aria-hidden value={f.sitio_web} onChange={pon("sitio_web")} name="sitio_web" />
          <label className="flex items-start gap-2 text-sm text-slate-600"><input type="checkbox" className="mt-1" checked={acepto} onChange={(e) => setAcepto(e.target.checked)} required />
            <span>Leí el <Link href="/legal/privacidad" target="_blank" className="font-semibold text-turquesa-700 underline">aviso de privacidad</Link> y acepto que Nomira me envíe esta cotización.</span></label>
          {error && <p role="alert" className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p>}
          <button className="btn-turquesa w-full py-3 text-base" disabled={enviando || !acepto}>{enviando ? "Preparando su cotización…" : "Recibir mi cotización"}</button>
        </form>}
      </div>
    </div>
  );
}
