"""
Trueketea — Clean Architecture (Épicas 1, 2 y 3 Completas)
Estilo alineado con VentasCleanArch.py y el DAS v1.5 (Python 3.11+):
  1. NÚCLEO: Entidades Puras + Servicio de Dominio (MotorMatching)
  2. NÚCLEO: Interfaces / Puertos (Protocol)
  3. NÚCLEO: Casos de Uso (Épica 1, Épica 2 y Épica 3)
  4. INFRAESTRUCTURA: Adaptador Local JSON Cifrado (Fernet + SHA-256)
  5. CONTROLADOR: Puente por Contratos JSON e Idempotencia (claveOp)
  6. VISTA: Interfaz de Terminal (CLI) organizada por Épicas
"""

from abc import ABC
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from enum import Enum
import hashlib
import json
import os
from typing import Any, Dict, List, Optional, Protocol, Set, Tuple
import uuid

from cryptography.fernet import Fernet


# ==============================================================================
# NÚCLEO: 1. ENTIDADES Y SERVICIO DE DOMINIO (Cero archivos, cero frameworks)
# ==============================================================================

class TipoMovimiento(str, Enum):
    CREDITO = "CREDITO"
    DEBITO = "DEBITO"
    CREDITO_INICIAL = "CREDITO_INICIAL"


class EstadoReserva(str, Enum):
    ACTIVA = "ACTIVA"
    APLICADA = "APLICADA"
    LIBERADA = "LIBERADA"
    EXPIRADA = "EXPIRADA"


class EstadoCiclo(str, Enum):
    PROPUESTO = "PROPUESTO"
    CONFIRMADO_PARCIAL = "CONFIRMADO_PARCIAL"
    CONFIRMADO = "CONFIRMADO"
    CANCELADO = "CANCELADO"


# --- ÉPICA 1: Perfiles de Talento, Avales, Comunidad y Billetera Base ---

@dataclass
class ParametrosComunidad:
    idComunidad: str = "COM-001"
    nombreComunidad: str = "Comunidad Trueketea"
    saldoInicial: Decimal = Decimal("10.00")
    limiteCreditoNegativo: Decimal = Decimal("-20.00")
    limiteCreditoPositivo: Decimal = Decimal("100.00")
    maxPasosCiclo: int = 4
    avalesMinimos: int = 1

    def getSaldoInicial(self) -> Decimal:
        return self.saldoInicial

    def getLimiteNegativo(self) -> Decimal:
        return self.limiteCreditoNegativo


@dataclass
class Zona:
    idZona: str
    nombre: str
    sector: str = ""


@dataclass
class Habilidad:
    nombre: str
    nivel: str = "INTERMEDIO"  # BASICO | INTERMEDIO | EXPERTO
    categoria: str = "General"
    idHabilidad: str = field(default_factory=lambda: f"HAB-{uuid.uuid4().hex[:8].upper()}")

    def actualizarNivel(self, nuevo_nivel: str) -> None:
        nivel_norm = nuevo_nivel.upper().strip()
        if nivel_norm not in {"BASICO", "INTERMEDIO", "EXPERTO"}:
            raise ValueError("El nivel debe ser BASICO, INTERMEDIO o EXPERTO.")
        self.nivel = nivel_norm


@dataclass
class Aval:
    idAvalador: str
    idAvalado: str
    comentario: str = "Aval comunitario vigente"
    estado: str = "VIGENTE"  # VIGENTE | REVOCADO
    fecha: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    idAval: str = field(default_factory=lambda: f"AVL-{uuid.uuid4().hex[:8].upper()}")

    def validarAval(self) -> bool:
        return self.estado == "VIGENTE" and self.idAvalador != self.idAvalado

    def revocar(self, motivo: str) -> None:
        self.estado = "REVOCADO"
        self.comentario = motivo


@dataclass
class Miembro:
    idMiembro: str
    nombre: str
    telefono: str
    zona: Zona
    habilidades: List[Habilidad] = field(default_factory=list)
    avales: List[Aval] = field(default_factory=list)
    reputacion: Decimal = Decimal("5.00")
    totalEvaluaciones: int = 0
    estadoCuenta: str = "ACTIVA"
    rol: str = "MIEMBRO"

    def agregarHabilidad(self, habilidad: Habilidad) -> None:
        for h in self.habilidades:
            if h.nombre.lower() == habilidad.nombre.lower():
                h.actualizarNivel(habilidad.nivel)
                h.categoria = habilidad.categoria
                return
        self.habilidades.append(habilidad)

    def registrarAval(self, aval: Aval) -> None:
        if not aval.validarAval():
            raise ValueError("Aval inválido.")
        self.avales.append(aval)


@dataclass(frozen=True)
class Movimiento:
    billeteraId: str
    monto: Decimal
    tipo: TipoMovimiento
    referenciaId: str
    claveOp: str
    idMovimiento: str = field(default_factory=lambda: f"MOV-{uuid.uuid4().hex[:8].upper()}")
    fechaHora: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class Reserva:
    idBilletera: str
    monto: Decimal
    claveOp: str
    idReferencia: str = ""  # idTransaccion o idCiclo
    estado: EstadoReserva = EstadoReserva.ACTIVA
    motivoCierre: str = ""
    idReserva: str = field(default_factory=lambda: f"RES-{uuid.uuid4().hex[:8].upper()}")

    def crearReserva(self, monto: Decimal, claveOp: str) -> bool:
        if monto <= Decimal("0.00"):
            return False
        self.monto = monto
        self.claveOp = claveOp
        self.estado = EstadoReserva.ACTIVA
        return True

    def liberarReserva(self, reservaId: str, motivo: str, claveOp: str) -> bool:
        if self.idReserva != reservaId or self.estado != EstadoReserva.ACTIVA:
            return False
        self.motivoCierre = motivo
        self.claveOp = claveOp
        self.estado = EstadoReserva.APLICADA if motivo == "LIQUIDACION_EXITOSA" else EstadoReserva.LIBERADA
        return True


@dataclass
class Billetera:
    idBilletera: str
    idMiembro: str
    movimientos: List[Movimiento] = field(default_factory=list)
    reservas: List[Reserva] = field(default_factory=list)

    def calcularSaldo(self) -> Decimal:
        return sum((m.monto for m in self.movimientos), Decimal("0.00"))

    def calcularSaldoReservado(self) -> Decimal:
        return sum(
            (r.monto for r in self.reservas if r.estado == EstadoReserva.ACTIVA),
            Decimal("0.00"),
        )

    def calcularSaldoDisponible(self) -> Decimal:
        return self.calcularSaldo() - self.calcularSaldoReservado()

    def registrarMovimiento(
        self,
        billeteraId: str,
        monto: Decimal,
        tipo: TipoMovimiento,
        referenciaId: str,
        claveOp: str,
    ) -> Movimiento:
        if billeteraId != self.idBilletera:
            raise ValueError(f"La billetera {billeteraId} no coincide con {self.idBilletera}.")
        if not isinstance(monto, Decimal):
            raise TypeError("El monto debe ser decimal.Decimal.")

        for mov_existente in self.movimientos:
            if mov_existente.claveOp == claveOp:
                return mov_existente

        mov = Movimiento(
            billeteraId=billeteraId,
            monto=monto,
            tipo=tipo,
            referenciaId=referenciaId,
            claveOp=claveOp,
        )
        self.movimientos.append(mov)
        return mov

    def agregarReserva(self, monto: Decimal, claveOp: str, idReferencia: str = "") -> Reserva:
        for res_existente in self.reservas:
            if res_existente.claveOp == claveOp:
                return res_existente
        reserva = Reserva(
            idBilletera=self.idBilletera,
            monto=monto,
            claveOp=claveOp,
            idReferencia=idReferencia,
        )
        if not reserva.crearReserva(monto, claveOp):
            raise ValueError("El monto de la reserva debe ser positivo.")
        self.reservas.append(reserva)
        return reserva

    def obtenerReservaPorReferencia(self, idReferencia: str) -> Optional[Reserva]:
        return next(
            (r for r in self.reservas if r.idReferencia == idReferencia and r.estado == EstadoReserva.ACTIVA),
            None,
        )


# --- ÉPICA 2: Publicación y Búsqueda de Ofertas y Necesidades ---

@dataclass
class Publicacion(ABC):
    idMiembro: str
    titulo: str
    descripcion: str
    creditosEstimados: Decimal
    categoria: str = "General"
    estado: str = "ACTIVA"  # ACTIVA | PAUSADA
    idPublicacion: str = field(default_factory=lambda: f"PUB-{uuid.uuid4().hex[:8].upper()}")

    def publicar(self) -> None:
        self.estado = "ACTIVA"

    def pausar(self) -> None:
        self.estado = "PAUSADA"


@dataclass
class Oferta(Publicacion):
    modalidad: str = "PRESENCIAL"  # PRESENCIAL | REMOTO | MIXTO
    cupos: int = 1
    disponibilidad: str = "A convenir"


@dataclass
class Necesidad(Publicacion):
    urgencia: str = "MEDIA"  # BAJA | MEDIA | ALTA
    fechaLimite: str = ""
    presupuestoMax: Decimal = Decimal("0.00")


# --- ÉPICA 3: Motor de Matching Algorítmico y Ciclos de Trueque ---

@dataclass
class Participacion:
    """Un eslabón dirigido del ciclo: idMiembro ofrece idOferta a idReceptor para cubrir idNecesidad."""
    idMiembro: str          # Quien entrega el servicio (proveedor)
    idReceptor: str         # Quien recibe el servicio (demandante)
    idOferta: str
    idNecesidad: str
    tituloServicio: str
    categoria: str
    montoHoras: Decimal
    confirmada: bool = False
    idParticipacion: str = field(default_factory=lambda: f"PAR-{uuid.uuid4().hex[:8].upper()}")

    def marcarConfirmada(self) -> None:
        self.confirmada = True


@dataclass
class CicloIntercambio:
    participaciones: List[Participacion] = field(default_factory=list)
    estado: EstadoCiclo = EstadoCiclo.PROPUESTO
    firmaCanonica: str = ""
    idCiclo: str = field(default_factory=lambda: f"CIC-{uuid.uuid4().hex[:8].upper()}")

    def longitud(self) -> int:
        return len(self.participaciones)

    def esMultilateral(self) -> bool:
        return len(self.participaciones) >= 3

    def participantesIds(self) -> List[str]:
        return [p.idMiembro for p in self.participaciones]

    def confirmarParticipacion(self, idMiembro: str) -> EstadoCiclo:
        if self.estado in {EstadoCiclo.CONFIRMADO, EstadoCiclo.CANCELADO}:
            raise ValueError(f"El ciclo ya está en estado {self.estado.value} y no admite confirmaciones.")

        participacion = next((p for p in self.participaciones if p.idMiembro == idMiembro), None)
        if not participacion:
            raise PermissionError(f"El miembro {idMiembro} no forma parte de este ciclo.")

        participacion.marcarConfirmada()

        if all(p.confirmada for p in self.participaciones):
            self.estado = EstadoCiclo.CONFIRMADO
        else:
            self.estado = EstadoCiclo.CONFIRMADO_PARCIAL
        return self.estado

    def cancelar(self, idMiembro: str) -> None:
        if idMiembro not in self.participantesIds():
            raise PermissionError("Solo un participante del ciclo puede cancelarlo.")
        if self.estado == EstadoCiclo.CANCELADO:
            raise ValueError("El ciclo ya está cancelado.")
        self.estado = EstadoCiclo.CANCELADO

    def resumenCadena(self) -> str:
        if not self.participaciones:
            return ""
        partes = [
            f"{p.idMiembro} --[{p.tituloServicio} ({p.montoHoras}h)]--> {p.idReceptor}"
            for p in self.participaciones
        ]
        return " | ".join(partes)


class MotorMatching:
    """
    Servicio de dominio puro de la Épica 3.
    1) Calcula compatibilidad entre Oferta y Necesidad (categoría, palabras clave y presupuesto).
    2) Construye un grafo dirigido de intercambios y detecta ciclos simples de 2 hasta maxLongitudCiclo.
    """

    def __init__(self, maxLongitudCiclo: int = 4) -> None:
        self.maxLongitudCiclo = max(2, maxLongitudCiclo)

    @staticmethod
    def _tokens(texto: str) -> Set[str]:
        limpio = "".join(c.lower() if c.isalnum() or c.isspace() else " " for c in texto)
        stop = {"de", "la", "el", "en", "para", "con", "por", "un", "una", "y", "a", "del", "los", "las"}
        return {w for w in limpio.split() if len(w) >= 3 and w not in stop}

    def evaluarCompatibilidad(self, oferta: Oferta, necesidad: Necesidad) -> Tuple[bool, int]:
        """Devuelve (es_compatible, puntaje_afinidad 0..100)."""
        if oferta.estado != "ACTIVA" or necesidad.estado != "ACTIVA":
            return False, 0
        if oferta.idMiembro == necesidad.idMiembro:
            return False, 0
        if necesidad.presupuestoMax > Decimal("0.00") and oferta.creditosEstimados > necesidad.presupuestoMax:
            return False, 0

        puntaje = 0
        cat_igual = oferta.categoria.strip().lower() == necesidad.categoria.strip().lower()
        if cat_igual and oferta.categoria.strip().lower() != "general":
            puntaje += 60

        toks_of = self._tokens(f"{oferta.titulo} {oferta.descripcion}")
        toks_nec = self._tokens(f"{necesidad.titulo} {necesidad.descripcion}")
        comunes = toks_of.intersection(toks_nec)
        if comunes:
            puntaje += min(40, 20 * len(comunes))

        return puntaje >= 40, min(100, puntaje)

    def buscarCoincidenciasDirectas(
        self,
        ofertas: List[Oferta],
        necesidades: List[Necesidad],
        idMiembroFiltro: str = "",
    ) -> List[Dict[str, Any]]:
        """Encuentra emparejamientos directos 1-a-1 (Oferta <-> Necesidad)."""
        matches: List[Dict[str, Any]] = []
        for nec in necesidades:
            for of in ofertas:
                if idMiembroFiltro and idMiembroFiltro not in {nec.idMiembro, of.idMiembro}:
                    continue
                compatible, afinidad = self.evaluarCompatibilidad(of, nec)
                if compatible:
                    matches.append(
                        {
                            "idOferta": of.idPublicacion,
                            "proveedor": of.idMiembro,
                            "tituloOferta": of.titulo,
                            "idNecesidad": nec.idPublicacion,
                            "solicitante": nec.idMiembro,
                            "tituloNecesidad": nec.titulo,
                            "categoria": of.categoria,
                            "horas": str(of.creditosEstimados),
                            "afinidad": afinidad,
                        }
                    )
        matches.sort(key=lambda m: m["afinidad"], reverse=True)
        return matches

    @staticmethod
    def _firma_canonica(participaciones: List[Participacion]) -> str:
        """Normaliza un ciclo por rotación para no reportar A->B->C->A y B->C->A->B como dos distintos."""
        claves = [f"{p.idMiembro}:{p.idOferta}->{p.idReceptor}:{p.idNecesidad}" for p in participaciones]
        rotaciones = ["|".join(claves[i:] + claves[:i]) for i in range(len(claves))]
        return min(rotaciones)

    def detectarCiclos(
        self,
        ofertas: List[Oferta],
        necesidades: List[Necesidad],
        minLongitud: int = 2,
    ) -> List[CicloIntercambio]:
        """
        Detecta ciclos cerrados de trueque (bilaterales de 2 o multilaterales de 3..maxLongitudCiclo).
        Arista dirigida: proveedor -> solicitante (cuando una oferta del proveedor cubre una necesidad del solicitante).
        """
        grafo: Dict[str, List[Tuple[str, Oferta, Necesidad]]] = {}
        nodos: Set[str] = set()

        for of in ofertas:
            for nec in necesidades:
                compatible, _ = self.evaluarCompatibilidad(of, nec)
                if compatible:
                    grafo.setdefault(of.idMiembro, []).append((nec.idMiembro, of, nec))
                    nodos.add(of.idMiembro)
                    nodos.add(nec.idMiembro)

        ciclos_encontrados: List[CicloIntercambio] = []
        firmas_vistas: Set[str] = set()

        def dfs(
            inicio: str,
            actual: str,
            visitados: Set[str],
            camino: List[Tuple[str, str, Oferta, Necesidad]],
        ) -> None:
            if len(camino) >= self.maxLongitudCiclo:
                return
            for vecino, of, nec in grafo.get(actual, []):
                nuevo_camino = camino + [(actual, vecino, of, nec)]
                if vecino == inicio:
                    if len(nuevo_camino) >= minLongitud:
                        participaciones = [
                            Participacion(
                                idMiembro=prov,
                                idReceptor=rec,
                                idOferta=o.idPublicacion,
                                idNecesidad=n.idPublicacion,
                                tituloServicio=o.titulo,
                                categoria=o.categoria,
                                montoHoras=o.creditosEstimados,
                            )
                            for prov, rec, o, n in nuevo_camino
                        ]
                        firma = self._firma_canonica(participaciones)
                        if firma not in firmas_vistas:
                            firmas_vistas.add(firma)
                            ciclos_encontrados.append(
                                CicloIntercambio(participaciones=participaciones, firmaCanonica=firma)
                            )
                elif vecino not in visitados and vecino > inicio:
                    dfs(inicio, vecino, visitados | {vecino}, nuevo_camino)

        for nodo_inicio in sorted(nodos):
            dfs(nodo_inicio, nodo_inicio, {nodo_inicio}, [])

        ciclos_encontrados.sort(key=lambda c: c.longitud(), reverse=True)
        return ciclos_encontrados


# ==============================================================================
# NÚCLEO: 2. INTERFACES / PUERTOS (Definen QUÉ necesita el negocio, no CÓMO)
# ==============================================================================

class IMiembroRepository(Protocol):
    def obtener_miembro(self, id_miembro: str) -> Optional[Miembro]: ...
    def listar_miembros(self) -> List[Miembro]: ...
    def guardar_miembro(self, miembro: Miembro) -> None: ...


class IBilleteraRepository(Protocol):
    def obtener_billetera(self, id_miembro: str) -> Optional[Billetera]: ...
    def guardar_billetera(self, billetera: Billetera) -> None: ...


class IPublicacionRepository(Protocol):
    def obtener_publicacion(self, id_pub: str) -> Optional[Publicacion]: ...
    def listar_publicaciones(self, solo_activas: bool = True) -> List[Publicacion]: ...
    def guardar_publicacion(self, publicacion: Publicacion) -> None: ...


class ICicloRepository(Protocol):
    def obtener_ciclo(self, id_ciclo: str) -> Optional[CicloIntercambio]: ...
    def listar_ciclos(self) -> List[CicloIntercambio]: ...
    def guardar_ciclo(self, ciclo: CicloIntercambio) -> None: ...


class IParametrosRepository(Protocol):
    def obtener_parametros(self) -> ParametrosComunidad: ...


class IIdempotenciaRepository(Protocol):
    def obtener_respuesta_cacheada(self, clave_op: str) -> Optional[Dict[str, Any]]: ...
    def guardar_respuesta_cacheada(self, clave_op: str, respuesta: Dict[str, Any]) -> None: ...


# ==============================================================================
# NÚCLEO: 3. CASOS DE USO (Orquestación de Épica 1, Épica 2 y Épica 3)
# ==============================================================================

# --- Casos de Uso: ÉPICA 1 (Perfiles, Habilidades, Avales y Billetera) ---

class RegistrarMiembroUseCase:
    """Épica 1: Alta de miembro con validación de Aval y asignación de saldo inicial en Decimal."""

    def __init__(
        self,
        miembro_repo: IMiembroRepository,
        billetera_repo: IBilleteraRepository,
        param_repo: IParametrosRepository,
    ):
        self.miembro_repo = miembro_repo
        self.billetera_repo = billetera_repo
        self.param_repo = param_repo

    def ejecutar(
        self,
        nombre: str,
        telefono: str,
        zona: str,
        id_avalador: str,
        habilidades: List[Dict[str, str]],
        clave_op: str,
    ) -> Dict[str, Any]:
        if not nombre.strip() or not telefono.strip():
            raise ValueError("Nombre y teléfono son obligatorios.")
        if not self.miembro_repo.obtener_miembro(id_avalador):
            raise ValueError(f"El avalador '{id_avalador}' no existe en la comunidad.")

        nuevo_id = f"USR-{len(self.miembro_repo.listar_miembros()) + 1:03d}"
        aval = Aval(idAvalador=id_avalador, idAvalado=nuevo_id)
        if not aval.validarAval():
            raise ValueError("El aval comunitario no es válido.")

        lista_hab = [
            Habilidad(
                nombre=h["nombre"].strip(),
                nivel=h.get("nivel", "INTERMEDIO").upper(),
                categoria=h.get("categoria", "General").strip() or "General",
            )
            for h in habilidades
            if h.get("nombre", "").strip()
        ]
        miembro = Miembro(
            idMiembro=nuevo_id,
            nombre=nombre.strip(),
            telefono=telefono.strip(),
            zona=Zona(idZona=f"ZON-{nuevo_id}", nombre=zona.strip() or "Centro"),
            habilidades=lista_hab,
            avales=[aval],
        )

        saldo_inicial = self.param_repo.obtener_parametros().getSaldoInicial()
        billetera = Billetera(idBilletera=f"BILL-{nuevo_id}", idMiembro=nuevo_id)
        mov = billetera.registrarMovimiento(
            billeteraId=billetera.idBilletera,
            monto=saldo_inicial,
            tipo=TipoMovimiento.CREDITO_INICIAL,
            referenciaId=nuevo_id,
            claveOp=f"{clave_op}-init",
        )

        self.miembro_repo.guardar_miembro(miembro)
        self.billetera_repo.guardar_billetera(billetera)

        return {
            "idMiembro": miembro.idMiembro,
            "nombre": miembro.nombre,
            "zona": miembro.zona.nombre,
            "avalador": id_avalador,
            "habilidades": [f"{h.nombre} ({h.nivel})" for h in miembro.habilidades],
            "saldoInicialAsignado": str(mov.monto),
        }


class AgregarHabilidadUseCase:
    """Épica 1: Añade o actualiza una habilidad en el perfil de talento del miembro."""

    def __init__(self, miembro_repo: IMiembroRepository):
        self.miembro_repo = miembro_repo

    def ejecutar(self, id_miembro: str, nombre: str, nivel: str, categoria: str) -> Dict[str, Any]:
        miembro = self.miembro_repo.obtener_miembro(id_miembro)
        if not miembro:
            raise ValueError("Miembro no encontrado.")
        if not nombre.strip():
            raise ValueError("El nombre de la habilidad es obligatorio.")

        hab = Habilidad(nombre=nombre.strip(), categoria=categoria.strip() or "General")
        hab.actualizarNivel(nivel or "INTERMEDIO")
        miembro.agregarHabilidad(hab)
        self.miembro_repo.guardar_miembro(miembro)

        return {
            "idMiembro": miembro.idMiembro,
            "habilidades": [
                {"nombre": h.nombre, "nivel": h.nivel, "categoria": h.categoria}
                for h in miembro.habilidades
            ],
        }


class ConsultarPerfilUseCase:
    """Épica 1: Consulta perfil de talento, avales y saldo disponible del miembro."""

    def __init__(self, miembro_repo: IMiembroRepository, billetera_repo: IBilleteraRepository):
        self.miembro_repo = miembro_repo
        self.billetera_repo = billetera_repo

    def ejecutar(self, id_miembro: str) -> Dict[str, Any]:
        m = self.miembro_repo.obtener_miembro(id_miembro)
        b = self.billetera_repo.obtener_billetera(id_miembro)
        if not m or not b:
            raise ValueError("Perfil o billetera no encontrados.")
        return {
            "idMiembro": m.idMiembro,
            "nombre": m.nombre,
            "telefono": m.telefono,
            "zona": m.zona.nombre,
            "rol": m.rol,
            "reputacion": str(m.reputacion),
            "avalesVigentes": [a.idAvalador for a in m.avales if a.validarAval()],
            "habilidades": [f"{h.nombre} [{h.categoria} - {h.nivel}]" for h in m.habilidades],
            "saldoTotal": str(b.calcularSaldo()),
            "saldoReservado": str(b.calcularSaldoReservado()),
            "saldoDisponible": str(b.calcularSaldoDisponible()),
        }


# --- Casos de Uso: ÉPICA 2 (Publicación y Búsqueda de Ofertas y Necesidades) ---

class PublicarAnuncioUseCase:
    """Épica 2: Publica una Oferta o una Necesidad en el catálogo comunitario."""

    def __init__(self, miembro_repo: IMiembroRepository, pub_repo: IPublicacionRepository):
        self.miembro_repo = miembro_repo
        self.pub_repo = pub_repo

    def ejecutar(
        self,
        id_miembro: str,
        tipo: str,
        titulo: str,
        descripcion: str,
        categoria: str,
        creditos: Decimal,
        modalidad_o_urgencia: str = "",
    ) -> Dict[str, Any]:
        if not self.miembro_repo.obtener_miembro(id_miembro):
            raise ValueError("El miembro no está registrado.")
        if not titulo.strip() or creditos <= Decimal("0.00"):
            raise ValueError("Título obligatorio y monto en horas mayor a 0.00.")

        tipo_norm = tipo.upper().strip()
        cat_norm = categoria.strip() or "General"

        if tipo_norm == "NECESIDAD":
            urg = (modalidad_o_urgencia or "MEDIA").upper().strip()
            if urg not in {"BAJA", "MEDIA", "ALTA"}:
                urg = "MEDIA"
            pub: Publicacion = Necesidad(
                idMiembro=id_miembro,
                titulo=titulo.strip(),
                descripcion=descripcion.strip(),
                creditosEstimados=creditos,
                categoria=cat_norm,
                urgencia=urg,
                presupuestoMax=creditos,
            )
        else:
            mod = (modalidad_o_urgencia or "PRESENCIAL").upper().strip()
            if mod not in {"PRESENCIAL", "REMOTO", "MIXTO"}:
                mod = "PRESENCIAL"
            pub = Oferta(
                idMiembro=id_miembro,
                titulo=titulo.strip(),
                descripcion=descripcion.strip(),
                creditosEstimados=creditos,
                categoria=cat_norm,
                modalidad=mod,
            )
            tipo_norm = "OFERTA"

        self.pub_repo.guardar_publicacion(pub)
        return {
            "idPublicacion": pub.idPublicacion,
            "tipo": tipo_norm,
            "titulo": pub.titulo,
            "categoria": pub.categoria,
            "creditosEstimados": str(pub.creditosEstimados),
            "estado": pub.estado,
        }


class BuscarCatalogoUseCase:
    """Épica 2: Filtra Ofertas y Necesidades activas por tipo, categoría, texto o zona."""

    def __init__(self, pub_repo: IPublicacionRepository, miembro_repo: IMiembroRepository):
        self.pub_repo = pub_repo
        self.miembro_repo = miembro_repo

    def ejecutar(
        self,
        tipo: str = "",
        categoria: str = "",
        texto: str = "",
        zona: str = "",
    ) -> Dict[str, Any]:
        tipo_f = tipo.upper().strip()
        cat_f = categoria.lower().strip()
        txt_f = texto.lower().strip()
        zona_f = zona.lower().strip()

        resultados = []
        for p in self.pub_repo.listar_publicaciones(solo_activas=True):
            p_tipo = "NECESIDAD" if isinstance(p, Necesidad) else "OFERTA"
            if tipo_f and p_tipo != tipo_f:
                continue
            if cat_f and cat_f not in p.categoria.lower():
                continue
            if txt_f and txt_f not in f"{p.titulo} {p.descripcion}".lower():
                continue

            autor = self.miembro_repo.obtener_miembro(p.idMiembro)
            zona_autor = autor.zona.nombre if autor else "N/A"
            if zona_f and zona_f not in zona_autor.lower():
                continue

            resultados.append(
                {
                    "id": p.idPublicacion,
                    "tipo": p_tipo,
                    "titulo": p.titulo,
                    "categoria": p.categoria,
                    "horas": str(p.creditosEstimados),
                    "autor": f"{p.idMiembro} ({autor.nombre if autor else ''})",
                    "zona": zona_autor,
                }
            )
        return {"total": len(resultados), "publicaciones": resultados}


class CambiarEstadoPublicacionUseCase:
    """Épica 2: Permite al autor pausar o reactivar una publicación propia."""

    def __init__(self, pub_repo: IPublicacionRepository):
        self.pub_repo = pub_repo

    def ejecutar(self, id_miembro: str, id_pub: str, activar: bool) -> Dict[str, Any]:
        pub = self.pub_repo.obtener_publicacion(id_pub)
        if not pub:
            raise ValueError(f"Publicación '{id_pub}' no encontrada.")
        if pub.idMiembro != id_miembro:
            raise PermissionError("Solo el autor puede pausar o reactivar su publicación.")

        if activar:
            pub.publicar()
        else:
            pub.pausar()
        self.pub_repo.guardar_publicacion(pub)
        return {"idPublicacion": pub.idPublicacion, "titulo": pub.titulo, "estado": pub.estado}


# --- Casos de Uso: ÉPICA 3 (Motor de Matching y Ciclos de Trueque) ---

class BuscarCoincidenciasDirectasUseCase:
    """Épica 3: Sugiere coincidencias directas 1-a-1 Oferta <-> Necesidad."""

    def __init__(self, pub_repo: IPublicacionRepository, motor: MotorMatching):
        self.pub_repo = pub_repo
        self.motor = motor

    def ejecutar(self, id_miembro_filtro: str = "") -> Dict[str, Any]:
        pubs = self.pub_repo.listar_publicaciones(solo_activas=True)
        ofertas = [p for p in pubs if isinstance(p, Oferta)]
        necesidades = [p for p in pubs if isinstance(p, Necesidad)]
        matches = self.motor.buscarCoincidenciasDirectas(ofertas, necesidades, id_miembro_filtro)
        return {"totalCoincidencias": len(matches), "coincidencias": matches}


class DetectarCiclosTruequeUseCase:
    """Épica 3 (Crítica): Ejecuta MotorMatching para detectar ciclos de 2 a 4 personas y guardarlos."""

    def __init__(
        self,
        pub_repo: IPublicacionRepository,
        ciclo_repo: ICicloRepository,
        param_repo: IParametrosRepository,
    ):
        self.pub_repo = pub_repo
        self.ciclo_repo = ciclo_repo
        self.param_repo = param_repo

    def ejecutar(self, solo_multilaterales: bool = False) -> Dict[str, Any]:
        max_pasos = self.param_repo.obtener_parametros().maxPasosCiclo
        motor = MotorMatching(maxLongitudCiclo=max_pasos)

        pubs = self.pub_repo.listar_publicaciones(solo_activas=True)
        ofertas = [p for p in pubs if isinstance(p, Oferta)]
        necesidades = [p for p in pubs if isinstance(p, Necesidad)]

        min_len = 3 if solo_multilaterales else 2
        detectados = motor.detectarCiclos(ofertas, necesidades, minLongitud=min_len)

        existentes_por_firma = {
            c.firmaCanonica: c for c in self.ciclo_repo.listar_ciclos() if c.estado != EstadoCiclo.CANCELADO
        }

        salida = []
        for ciclo in detectados:
            if ciclo.firmaCanonica in existentes_por_firma:
                ciclo_real = existentes_por_firma[ciclo.firmaCanonica]
            else:
                self.ciclo_repo.guardar_ciclo(ciclo)
                ciclo_real = ciclo

            salida.append(
                {
                    "idCiclo": ciclo_real.idCiclo,
                    "tipo": "MULTILATERAL" if ciclo_real.esMultilateral() else "BILATERAL",
                    "participantes": ciclo_real.longitud(),
                    "estado": ciclo_real.estado.value,
                    "cadena": ciclo_real.resumenCadena(),
                }
            )

        return {"totalCiclos": len(salida), "ciclos": salida}


class ConfirmarParticipacionCicloUseCase:
    """
    Épica 3: Confirma la participación de un miembro en un ciclo propuesto.
    Cuando TODOS confirman (estado CONFIRMADO), reserva atómicamente las horas en cada billetera receptora.
    """

    def __init__(
        self,
        ciclo_repo: ICicloRepository,
        billetera_repo: IBilleteraRepository,
        param_repo: IParametrosRepository,
    ):
        self.ciclo_repo = ciclo_repo
        self.billetera_repo = billetera_repo
        self.param_repo = param_repo

    def ejecutar(self, id_miembro: str, id_ciclo: str, clave_op: str) -> Dict[str, Any]:
        ciclo = self.ciclo_repo.obtener_ciclo(id_ciclo)
        if not ciclo:
            raise ValueError(f"Ciclo '{id_ciclo}' no encontrado.")

        pendientes = [p for p in ciclo.participaciones if not p.confirmada]
        cerrara_ciclo = len(pendientes) == 1 and pendientes[0].idMiembro == id_miembro
        limite_negativo = self.param_repo.obtener_parametros().getLimiteNegativo()

        if cerrara_ciclo:
            for p in ciclo.participaciones:
                bill = self.billetera_repo.obtener_billetera(p.idReceptor)
                if not bill:
                    raise ValueError(f"Billetera no encontrada para {p.idReceptor}.")
                if bill.calcularSaldoDisponible() - p.montoHoras < limite_negativo:
                    raise ValueError(
                        f"El miembro {p.idReceptor} no tiene saldo disponible suficiente para confirmar el ciclo."
                    )

        nuevo_estado = ciclo.confirmarParticipacion(id_miembro)

        reservas_creadas = []
        if nuevo_estado == EstadoCiclo.CONFIRMADO:
            for p in ciclo.participaciones:
                bill_rec = self.billetera_repo.obtener_billetera(p.idReceptor)
                assert bill_rec is not None
                res = bill_rec.agregarReserva(
                    monto=p.montoHoras,
                    claveOp=f"{ciclo.idCiclo}-{p.idParticipacion}-res",
                    idReferencia=ciclo.idCiclo,
                )
                self.billetera_repo.guardar_billetera(bill_rec)
                reservas_creadas.append(
                    {"idReserva": res.idReserva, "miembro": p.idReceptor, "monto": str(res.monto)}
                )

        self.ciclo_repo.guardar_ciclo(ciclo)
        return {
            "idCiclo": ciclo.idCiclo,
            "estado": nuevo_estado.value,
            "confirmados": f"{sum(1 for p in ciclo.participaciones if p.confirmada)}/{ciclo.longitud()}",
            "cadena": ciclo.resumenCadena(),
            "reservasCreadas": reservas_creadas,
        }


class CancelarCicloUseCase:
    """Épica 3: Cancela un ciclo y libera cualquier reserva activa asociada."""

    def __init__(self, ciclo_repo: ICicloRepository, billetera_repo: IBilleteraRepository):
        self.ciclo_repo = ciclo_repo
        self.billetera_repo = billetera_repo

    def ejecutar(self, id_miembro: str, id_ciclo: str, clave_op: str) -> Dict[str, Any]:
        ciclo = self.ciclo_repo.obtener_ciclo(id_ciclo)
        if not ciclo:
            raise ValueError(f"Ciclo '{id_ciclo}' no encontrado.")

        ciclo.cancelar(id_miembro)

        liberadas = 0
        for p in ciclo.participaciones:
            bill = self.billetera_repo.obtener_billetera(p.idReceptor)
            if not bill:
                continue
            res = bill.obtenerReservaPorReferencia(ciclo.idCiclo)
            if res and res.liberarReserva(res.idReserva, "CICLO_CANCELADO", f"{clave_op}-{p.idReceptor}"):
                self.billetera_repo.guardar_billetera(bill)
                liberadas += 1

        self.ciclo_repo.guardar_ciclo(ciclo)
        return {"idCiclo": ciclo.idCiclo, "estado": ciclo.estado.value, "reservasLiberadas": liberadas}


# ==============================================================================
# INFRAESTRUCTURA: 4. ADAPTADORES (JSON Cifrado Fernet + SHA-256)
# ==============================================================================

class JsonCifradoRepository:
    """
    Implementa TODOS los Protocolos del Núcleo usando archivos locales cifrados (.json.enc).
    Si en el futuro cambias a PostgreSQL, solo reemplazas esta clase sin tocar el Núcleo.
    """

    def __init__(self, carpeta_datos: str = "datos"):
        self.carpeta_datos = carpeta_datos
        os.makedirs(self.carpeta_datos, exist_ok=True)
        self._fernet = Fernet(self._cargar_o_crear_clave())

        self._parametros = ParametrosComunidad()
        self._miembros: Dict[str, Miembro] = {}
        self._billeteras: Dict[str, Billetera] = {}
        self._publicaciones: Dict[str, Publicacion] = {}
        self._ciclos: Dict[str, CicloIntercambio] = {}
        self._bitacora: Dict[str, Dict[str, Any]] = {}

        self._cargar_todo()
        if not self._miembros:
            self._sembrar_fundador()

    def _cargar_o_crear_clave(self) -> bytes:
        ruta_clave = os.path.join(self.carpeta_datos, "clave_local.key")
        if os.path.exists(ruta_clave):
            with open(ruta_clave, "rb") as f:
                return f.read().strip()
        clave = Fernet.generate_key()
        with open(ruta_clave, "wb") as f:
            f.write(clave)
        return clave

    def _guardar_archivo(self, nombre: str, datos: Dict[str, Any]) -> None:
        plano = json.dumps(datos, ensure_ascii=False, sort_keys=True)
        sobre = {
            "hashIntegridad": hashlib.sha256(plano.encode("utf-8")).hexdigest(),
            "datos": datos,
        }
        token = self._fernet.encrypt(json.dumps(sobre, ensure_ascii=False).encode("utf-8"))
        ruta = os.path.join(self.carpeta_datos, f"{nombre}.json.enc")
        ruta_tmp = f"{ruta}.tmp"
        with open(ruta_tmp, "wb") as f:
            f.write(token)
        os.replace(ruta_tmp, ruta)

    def _cargar_archivo(self, nombre: str) -> Dict[str, Any]:
        ruta = os.path.join(self.carpeta_datos, f"{nombre}.json.enc")
        if not os.path.exists(ruta):
            return {}
        with open(ruta, "rb") as f:
            sobre = json.loads(self._fernet.decrypt(f.read()).decode("utf-8"))
        datos = sobre["datos"]
        plano = json.dumps(datos, ensure_ascii=False, sort_keys=True)
        if hashlib.sha256(plano.encode("utf-8")).hexdigest() != sobre["hashIntegridad"]:
            raise ValueError(f"Integridad SHA-256 comprometida en {nombre}.json.enc")
        return datos

    def _sembrar_fundador(self) -> None:
        fundador = Miembro(
            idMiembro="USR-001",
            nombre="Fundador Comunidad",
            telefono="0412-0000001",
            zona=Zona(idZona="ZON-01", nombre="Caricuao"),
            habilidades=[Habilidad(nombre="Coordinación", nivel="EXPERTO", categoria="Comunidad")],
            rol="ADMIN",
        )
        bill = Billetera(idBilletera="BILL-USR-001", idMiembro="USR-001")
        bill.registrarMovimiento(
            billeteraId=bill.idBilletera,
            monto=self._parametros.getSaldoInicial(),
            tipo=TipoMovimiento.CREDITO_INICIAL,
            referenciaId="USR-001",
            claveOp="op-seed-fundador",
        )
        self.guardar_miembro(fundador)
        self.guardar_billetera(bill)

    def _cargar_todo(self) -> None:
        for k, v in self._cargar_archivo("miembros").items():
            self._miembros[k] = Miembro(
                idMiembro=v["idMiembro"],
                nombre=v["nombre"],
                telefono=v["telefono"],
                zona=Zona(**v["zona"]),
                habilidades=[Habilidad(**h) for h in v["habilidades"]],
                avales=[Aval(**a) for a in v["avales"]],
                reputacion=Decimal(v["reputacion"]),
                totalEvaluaciones=v["totalEvaluaciones"],
                estadoCuenta=v["estadoCuenta"],
                rol=v["rol"],
            )
        for k, v in self._cargar_archivo("billeteras").items():
            self._billeteras[k] = Billetera(
                idBilletera=v["idBilletera"],
                idMiembro=v["idMiembro"],
                movimientos=[
                    Movimiento(
                        idMovimiento=m["idMovimiento"],
                        billeteraId=m["billeteraId"],
                        monto=Decimal(m["monto"]),
                        tipo=TipoMovimiento(m["tipo"]),
                        referenciaId=m["referenciaId"],
                        claveOp=m["claveOp"],
                        fechaHora=m["fechaHora"],
                    )
                    for m in v["movimientos"]
                ],
                reservas=[
                    Reserva(
                        idReserva=r["idReserva"],
                        idBilletera=r["idBilletera"],
                        monto=Decimal(r["monto"]),
                        claveOp=r["claveOp"],
                        idReferencia=r["idReferencia"],
                        estado=EstadoReserva(r["estado"]),
                        motivoCierre=r["motivoCierre"],
                    )
                    for r in v["reservas"]
                ],
            )
        for k, v in self._cargar_archivo("publicaciones").items():
            if v["tipo"] == "NECESIDAD":
                self._publicaciones[k] = Necesidad(
                    idPublicacion=v["idPublicacion"],
                    idMiembro=v["idMiembro"],
                    titulo=v["titulo"],
                    descripcion=v["descripcion"],
                    creditosEstimados=Decimal(v["creditosEstimados"]),
                    categoria=v["categoria"],
                    estado=v["estado"],
                    urgencia=v.get("urgencia", "MEDIA"),
                    presupuestoMax=Decimal(v.get("presupuestoMax", v["creditosEstimados"])),
                )
            else:
                self._publicaciones[k] = Oferta(
                    idPublicacion=v["idPublicacion"],
                    idMiembro=v["idMiembro"],
                    titulo=v["titulo"],
                    descripcion=v["descripcion"],
                    creditosEstimados=Decimal(v["creditosEstimados"]),
                    categoria=v["categoria"],
                    estado=v["estado"],
                    modalidad=v.get("modalidad", "PRESENCIAL"),
                )
        for k, v in self._cargar_archivo("ciclos").items():
            self._ciclos[k] = CicloIntercambio(
                idCiclo=v["idCiclo"],
                estado=EstadoCiclo(v["estado"]),
                firmaCanonica=v["firmaCanonica"],
                participaciones=[
                    Participacion(
                        idParticipacion=p["idParticipacion"],
                        idMiembro=p["idMiembro"],
                        idReceptor=p["idReceptor"],
                        idOferta=p["idOferta"],
                        idNecesidad=p["idNecesidad"],
                        tituloServicio=p["tituloServicio"],
                        categoria=p["categoria"],
                        montoHoras=Decimal(p["montoHoras"]),
                        confirmada=p["confirmada"],
                    )
                    for p in v["participaciones"]
                ],
            )
        self._bitacora = self._cargar_archivo("bitacora_idempotencia")

    # --- Implementación de los Puertos ---
    def obtener_parametros(self) -> ParametrosComunidad:
        return self._parametros

    def obtener_miembro(self, id_miembro: str) -> Optional[Miembro]:
        return self._miembros.get(id_miembro)

    def listar_miembros(self) -> List[Miembro]:
        return list(self._miembros.values())

    def guardar_miembro(self, miembro: Miembro) -> None:
        self._miembros[miembro.idMiembro] = miembro
        datos = {
            k: {
                "idMiembro": m.idMiembro,
                "nombre": m.nombre,
                "telefono": m.telefono,
                "zona": vars(m.zona),
                "habilidades": [vars(h) for h in m.habilidades],
                "avales": [vars(a) for a in m.avales],
                "reputacion": str(m.reputacion),
                "totalEvaluaciones": m.totalEvaluaciones,
                "estadoCuenta": m.estadoCuenta,
                "rol": m.rol,
            }
            for k, m in self._miembros.items()
        }
        self._guardar_archivo("miembros", datos)

    def obtener_billetera(self, id_miembro: str) -> Optional[Billetera]:
        return self._billeteras.get(id_miembro)

    def guardar_billetera(self, billetera: Billetera) -> None:
        self._billeteras[billetera.idMiembro] = billetera
        datos = {
            k: {
                "idBilletera": b.idBilletera,
                "idMiembro": b.idMiembro,
                "movimientos": [
                    {
                        "idMovimiento": m.idMovimiento,
                        "billeteraId": m.billeteraId,
                        "monto": str(m.monto),
                        "tipo": m.tipo.value,
                        "referenciaId": m.referenciaId,
                        "claveOp": m.claveOp,
                        "fechaHora": m.fechaHora,
                    }
                    for m in b.movimientos
                ],
                "reservas": [
                    {
                        "idReserva": r.idReserva,
                        "idBilletera": r.idBilletera,
                        "monto": str(r.monto),
                        "claveOp": r.claveOp,
                        "idReferencia": r.idReferencia,
                        "estado": r.estado.value,
                        "motivoCierre": r.motivoCierre,
                    }
                    for r in b.reservas
                ],
            }
            for k, b in self._billeteras.items()
        }
        self._guardar_archivo("billeteras", datos)

    def obtener_publicacion(self, id_pub: str) -> Optional[Publicacion]:
        return self._publicaciones.get(id_pub)

    def listar_publicaciones(self, solo_activas: bool = True) -> List[Publicacion]:
        return [
            p for p in self._publicaciones.values() if (not solo_activas or p.estado == "ACTIVA")
        ]

    def guardar_publicacion(self, publicacion: Publicacion) -> None:
        self._publicaciones[publicacion.idPublicacion] = publicacion
        datos = {}
        for k, p in self._publicaciones.items():
            item = {
                "idPublicacion": p.idPublicacion,
                "idMiembro": p.idMiembro,
                "tipo": "NECESIDAD" if isinstance(p, Necesidad) else "OFERTA",
                "titulo": p.titulo,
                "descripcion": p.descripcion,
                "creditosEstimados": str(p.creditosEstimados),
                "categoria": p.categoria,
                "estado": p.estado,
            }
            if isinstance(p, Necesidad):
                item["urgencia"] = p.urgencia
                item["presupuestoMax"] = str(p.presupuestoMax)
            elif isinstance(p, Oferta):
                item["modalidad"] = p.modalidad
            datos[k] = item
        self._guardar_archivo("publicaciones", datos)

    def obtener_ciclo(self, id_ciclo: str) -> Optional[CicloIntercambio]:
        return self._ciclos.get(id_ciclo)

    def listar_ciclos(self) -> List[CicloIntercambio]:
        return list(self._ciclos.values())

    def guardar_ciclo(self, ciclo: CicloIntercambio) -> None:
        self._ciclos[ciclo.idCiclo] = ciclo
        datos = {
            k: {
                "idCiclo": c.idCiclo,
                "estado": c.estado.value,
                "firmaCanonica": c.firmaCanonica,
                "participaciones": [
                    {
                        "idParticipacion": p.idParticipacion,
                        "idMiembro": p.idMiembro,
                        "idReceptor": p.idReceptor,
                        "idOferta": p.idOferta,
                        "idNecesidad": p.idNecesidad,
                        "tituloServicio": p.tituloServicio,
                        "categoria": p.categoria,
                        "montoHoras": str(p.montoHoras),
                        "confirmada": p.confirmada,
                    }
                    for p in c.participaciones
                ],
            }
            for k, c in self._ciclos.items()
        }
        self._guardar_archivo("ciclos", datos)

    def obtener_respuesta_cacheada(self, clave_op: str) -> Optional[Dict[str, Any]]:
        return self._bitacora.get(clave_op)

    def guardar_respuesta_cacheada(self, clave_op: str, respuesta: Dict[str, Any]) -> None:
        self._bitacora[clave_op] = respuesta
        self._guardar_archivo("bitacora_idempotencia", self._bitacora)


# ==============================================================================
# 5. CONTROLADOR (Puente JSON + Inyección de Dependencias + Idempotencia)
# ==============================================================================

class ControladorTrueketea:
    def __init__(self, carpeta_datos: str = "datos"):
        # 1. Infraestructura
        self.repository = JsonCifradoRepository(carpeta_datos=carpeta_datos)
        self.motor_matching = MotorMatching(
            maxLongitudCiclo=self.repository.obtener_parametros().maxPasosCiclo
        )

        # 2. Inyección de dependencias en Casos de Uso (Épicas 1, 2 y 3)
        self.uc_registrar = RegistrarMiembroUseCase(self.repository, self.repository, self.repository)
        self.uc_agregar_habilidad = AgregarHabilidadUseCase(self.repository)
        self.uc_consultar_perfil = ConsultarPerfilUseCase(self.repository, self.repository)

        self.uc_publicar = PublicarAnuncioUseCase(self.repository, self.repository)
        self.uc_buscar_catalogo = BuscarCatalogoUseCase(self.repository, self.repository)
        self.uc_cambiar_estado_pub = CambiarEstadoPublicacionUseCase(self.repository)

        self.uc_matches_directos = BuscarCoincidenciasDirectasUseCase(self.repository, self.motor_matching)
        self.uc_detectar_ciclos = DetectarCiclosTruequeUseCase(self.repository, self.repository, self.repository)
        self.uc_confirmar_ciclo = ConfirmarParticipacionCicloUseCase(self.repository, self.repository, self.repository)
        self.uc_cancelar_ciclo = CancelarCicloUseCase(self.repository, self.repository)

    @staticmethod
    def _parsear_decimal(valor: Any) -> Decimal:
        if isinstance(valor, float):
            raise ValueError("No se permite float; usa una cadena decimal exacta (ej. '2.00').")
        try:
            return Decimal(str(valor)).quantize(Decimal("0.01"))
        except InvalidOperation as exc:
            raise ValueError(f"Monto decimal inválido: {valor}") from exc

    def ejecutar(self, peticion: Dict[str, Any]) -> Dict[str, Any]:
        clave_op = str(peticion.get("claveOp", "")).strip()
        if not clave_op or "accion" not in peticion:
            return {
                "ok": False,
                "codigo": "ERR_CONTRATO_JSON",
                "claveOp": clave_op,
                "datos": None,
                "error": {"mensaje": "La petición JSON requiere 'accion' y 'claveOp'."},
            }

        cacheada = self.repository.obtener_respuesta_cacheada(clave_op)
        if cacheada is not None:
            return cacheada

        accion = peticion["accion"]
        sesion = peticion.get("sesion", {})
        payload = peticion.get("payload", {})
        id_miembro = sesion.get("idMiembro", "")

        try:
            es_escritura = True

            # --- ÉPICA 1 ---
            if accion == "registrar_miembro":
                datos = self.uc_registrar.ejecutar(
                    nombre=payload.get("nombre", ""),
                    telefono=payload.get("telefono", ""),
                    zona=payload.get("zona", "Caricuao"),
                    id_avalador=payload.get("idAvalador", ""),
                    habilidades=payload.get("habilidades", []),
                    clave_op=clave_op,
                )
                codigo = "OK_EPICA1_MIEMBRO_REGISTRADO"
            elif accion == "agregar_habilidad":
                datos = self.uc_agregar_habilidad.ejecutar(
                    id_miembro=id_miembro,
                    nombre=payload.get("nombre", ""),
                    nivel=payload.get("nivel", "INTERMEDIO"),
                    categoria=payload.get("categoria", "General"),
                )
                codigo = "OK_EPICA1_HABILIDAD_GUARDADA"
            elif accion == "consultar_perfil":
                es_escritura = False
                datos = self.uc_consultar_perfil.ejecutar(id_miembro)
                codigo = "OK_EPICA1_PERFIL"
            elif accion == "listar_miembros":
                es_escritura = False
                datos = {
                    "miembros": [
                        {
                            "idMiembro": m.idMiembro,
                            "nombre": m.nombre,
                            "zona": m.zona.nombre,
                            "habilidades": [h.nombre for h in m.habilidades],
                            "rol": m.rol,
                        }
                        for m in self.repository.listar_miembros()
                    ]
                }
                codigo = "OK_EPICA1_DIRECTORIO"

            # --- ÉPICA 2 ---
            elif accion == "publicar":
                datos = self.uc_publicar.ejecutar(
                    id_miembro=id_miembro,
                    tipo=payload.get("tipo", "OFERTA"),
                    titulo=payload.get("titulo", ""),
                    descripcion=payload.get("descripcion", ""),
                    categoria=payload.get("categoria", "General"),
                    creditos=self._parsear_decimal(payload.get("creditosEstimados", "1.00")),
                    modalidad_o_urgencia=payload.get("detalle", ""),
                )
                codigo = "OK_EPICA2_PUBLICACION_CREADA"
            elif accion == "buscar_catalogo":
                es_escritura = False
                datos = self.uc_buscar_catalogo.ejecutar(
                    tipo=payload.get("tipo", ""),
                    categoria=payload.get("categoria", ""),
                    texto=payload.get("texto", ""),
                    zona=payload.get("zona", ""),
                )
                codigo = "OK_EPICA2_CATALOGO"
            elif accion == "cambiar_estado_publicacion":
                datos = self.uc_cambiar_estado_pub.ejecutar(
                    id_miembro=id_miembro,
                    id_pub=payload.get("idPublicacion", ""),
                    activar=bool(payload.get("activar", False)),
                )
                codigo = "OK_EPICA2_ESTADO_ACTUALIZADO"

            # --- ÉPICA 3 ---
            elif accion == "buscar_coincidencias":
                es_escritura = False
                filtro = id_miembro if payload.get("soloMias", False) else ""
                datos = self.uc_matches_directos.ejecutar(id_miembro_filtro=filtro)
                codigo = "OK_EPICA3_COINCIDENCIAS"
            elif accion == "detectar_ciclos":
                es_escritura = False
                datos = self.uc_detectar_ciclos.ejecutar(
                    solo_multilaterales=bool(payload.get("soloMultilaterales", False))
                )
                codigo = "OK_EPICA3_CICLOS_DETECTADOS"
            elif accion == "listar_ciclos":
                es_escritura = False
                datos = {
                    "ciclos": [
                        {
                            "idCiclo": c.idCiclo,
                            "estado": c.estado.value,
                            "confirmados": f"{sum(1 for p in c.participaciones if p.confirmada)}/{c.longitud()}",
                            "cadena": c.resumenCadena(),
                        }
                        for c in self.repository.listar_ciclos()
                    ]
                }
                codigo = "OK_EPICA3_LISTA_CICLOS"
            elif accion == "confirmar_ciclo":
                datos = self.uc_confirmar_ciclo.ejecutar(
                    id_miembro=id_miembro,
                    id_ciclo=payload.get("idCiclo", ""),
                    clave_op=clave_op,
                )
                codigo = (
                    "OK_EPICA3_CICLO_CONFIRMADO"
                    if datos["estado"] == "CONFIRMADO"
                    else "OK_EPICA3_CONFIRMACION_PARCIAL"
                )
            elif accion == "cancelar_ciclo":
                datos = self.uc_cancelar_ciclo.ejecutar(
                    id_miembro=id_miembro,
                    id_ciclo=payload.get("idCiclo", ""),
                    clave_op=clave_op,
                )
                codigo = "OK_EPICA3_CICLO_CANCELADO"
            elif accion == "cargar_demo_ciclo":
                datos = self._cargar_demo_triangulo(clave_op)
                codigo = "OK_DEMO_CICLO_CARGADO"
            else:
                return {
                    "ok": False,
                    "codigo": "ERR_ACCION_DESCONOCIDA",
                    "claveOp": clave_op,
                    "datos": None,
                    "error": {"mensaje": f"Acción '{accion}' no soportada."},
                }

            respuesta = {"ok": True, "codigo": codigo, "claveOp": clave_op, "datos": datos, "error": None}
            if es_escritura:
                self.repository.guardar_respuesta_cacheada(clave_op, respuesta)
            return respuesta

        except (ValueError, PermissionError) as exc:
            return {
                "ok": False,
                "codigo": "ERR_REGLA_NEGOCIO",
                "claveOp": clave_op,
                "datos": None,
                "error": {"mensaje": str(exc)},
            }

    def _cargar_demo_triangulo(self, clave_op: str) -> Dict[str, Any]:
        """Crea 3 miembros y sus ofertas/necesidades formando un ciclo perfecto A -> B -> C -> A."""
        ana = self.uc_registrar.ejecutar(
            "Ana Música", "0414-1111111", "Caricuao", "USR-001",
            [{"nombre": "Guitarra", "nivel": "EXPERTO", "categoria": "Musica"}], f"{clave_op}-ana"
        )["idMiembro"]
        luis = self.uc_registrar.ejecutar(
            "Luis Idiomas", "0414-2222222", "Caricuao", "USR-001",
            [{"nombre": "Inglés", "nivel": "EXPERTO", "categoria": "Idiomas"}], f"{clave_op}-luis"
        )["idMiembro"]
        sofia = self.uc_registrar.ejecutar(
            "Sofía Hogar", "0414-3333333", "Montalbán", "USR-001",
            [{"nombre": "Plomería", "nivel": "EXPERTO", "categoria": "Hogar"}], f"{clave_op}-sofia"
        )["idMiembro"]

        self.uc_publicar.ejecutar(ana, "OFERTA", "Clases de Guitarra", "Nivel inicial", "Musica", Decimal("2.00"))
        self.uc_publicar.ejecutar(ana, "NECESIDAD", "Reparación de tubería", "Fuga en lavamanos", "Hogar", Decimal("2.00"))

        self.uc_publicar.ejecutar(luis, "OFERTA", "Conversación de Inglés", "Práctica oral", "Idiomas", Decimal("2.00"))
        self.uc_publicar.ejecutar(luis, "NECESIDAD", "Aprender guitarra acústica", "Acordes básicos", "Musica", Decimal("2.00"))

        self.uc_publicar.ejecutar(sofia, "OFERTA", "Servicio de Plomería", "Instalación y fugas", "Hogar", Decimal("2.00"))
        self.uc_publicar.ejecutar(sofia, "NECESIDAD", "Tutoría de Inglés", "Entrevista laboral", "Idiomas", Decimal("2.00"))

        return {
            "miembrosCreados": [ana, luis, sofia],
            "resumen": f"{ana} (Música) -> {luis} (Idiomas) -> {sofia} (Hogar) -> {ana}",
            "siguientePaso": "Ejecuta la opción 8 (Detectar ciclos de trueque) para ver el motor en acción.",
        }


# ==============================================================================
# 6. VISTA / INTERFAZ CLI (Solo habla con el Controlador por JSON)
# ==============================================================================

class InterfazTrueketeaCLI:
    def __init__(self):
        self.ctrl = ControladorTrueketea()
        self.sesion = {"idMiembro": "USR-001", "rol": "ADMIN"}

    def _enviar(self, accion: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        peticion = {
            "accion": accion,
            "claveOp": f"op-{uuid.uuid4().hex[:10]}",
            "sesion": self.sesion,
            "payload": payload or {},
        }
        resp = self.ctrl.ejecutar(peticion)
        estado = "ÉXITO" if resp["ok"] else "ERROR"
        print(f"\n=== [TRUEKETEA | {estado}] {resp['codigo']} ===")
        if resp["ok"]:
            for k, v in resp["datos"].items():
                if isinstance(v, list):
                    print(f"  {k}:")
                    if not v:
                        print("    (vacío)")
                    for elem in v:
                        print(f"    - {elem}")
                else:
                    print(f"  {k}: {v}")
        else:
            print(f"  Mensaje: {resp['error']['mensaje']}")
        print("==============================================")
        return resp

    def menu_principal(self):
        while True:
            print(f"\n=== TRUEKETEA CLEAN ARCHITECTURE (Épicas 1-3) | Sesión: {self.sesion['idMiembro']} ===")
            print("--- ÉPICA 1: Perfiles, Talentos y Avales ---")
            print("  1. Ver mi perfil, habilidades y billetera")
            print("  2. Registrar nuevo miembro con Aval")
            print("  3. Agregar/actualizar habilidad en mi perfil")
            print("  4. Ver directorio y cambiar de miembro activo")
            print("--- ÉPICA 2: Ofertas, Necesidades y Búsqueda ---")
            print("  5. Publicar Oferta o Necesidad")
            print("  6. Buscar en el catálogo (filtros por tipo/categoría/texto/zona)")
            print("  7. Pausar o reactivar una publicación propia")
            print("--- ÉPICA 3: Motor de Matching y Ciclos de Trueque ---")
            print("  8. Detectar ciclos de trueque (2 a 4 personas)")
            print("  9. Ver coincidencias directas 1-a-1 (Oferta <-> Necesidad)")
            print(" 10. Confirmar mi participación en un ciclo")
            print(" 11. Cancelar un ciclo")
            print(" 12. Cargar escenario DEMO de ciclo triangular (A -> B -> C -> A)")
            print("  0. Salir")

            op = input("\nSeleccione una opción: ").strip()

            if op == "1":
                self._enviar("consultar_perfil")
            elif op == "2":
                nombre = input("Nombre: ")
                tel = input("Teléfono: ")
                zona = input("Zona [Caricuao]: ") or "Caricuao"
                hab = input("Habilidad principal: ")
                cat = input("Categoría de habilidad [General]: ") or "General"
                nivel = input("Nivel (BASICO/INTERMEDIO/EXPERTO) [INTERMEDIO]: ") or "INTERMEDIO"
                avalador = input("ID Avalador [USR-001]: ") or "USR-001"
                resp = self._enviar(
                    "registrar_miembro",
                    {
                        "nombre": nombre,
                        "telefono": tel,
                        "zona": zona,
                        "idAvalador": avalador,
                        "habilidades": [{"nombre": hab, "categoria": cat, "nivel": nivel}] if hab else [],
                    },
                )
                if resp["ok"]:
                    self.sesion = {"idMiembro": resp["datos"]["idMiembro"], "rol": "MIEMBRO"}
            elif op == "3":
                hab = input("Nombre de la habilidad: ")
                cat = input("Categoría [General]: ") or "General"
                nivel = input("Nivel (BASICO/INTERMEDIO/EXPERTO) [INTERMEDIO]: ") or "INTERMEDIO"
                self._enviar("agregar_habilidad", {"nombre": hab, "categoria": cat, "nivel": nivel})
            elif op == "4":
                resp = self._enviar("listar_miembros")
                nuevo = input("Ingrese ID para cambiar sesión (Enter para mantener actual): ").strip()
                if nuevo:
                    for m in resp["datos"]["miembros"]:
                        if m["idMiembro"] == nuevo:
                            self.sesion = {"idMiembro": m["idMiembro"], "rol": m["rol"]}
                            print(f">> Sesión cambiada a {m['nombre']} ({m['idMiembro']})")
                            break
            elif op == "5":
                tipo = input("Tipo (OFERTA / NECESIDAD) [OFERTA]: ") or "OFERTA"
                titulo = input("Título: ")
                desc = input("Descripción: ")
                cat = input("Categoría (ej. Musica, Idiomas, Hogar): ") or "General"
                horas = input("Horas estimadas en decimal (ej. 2.00): ") or "1.00"
                detalle = input("Modalidad (PRESENCIAL/REMOTO) o Urgencia (BAJA/MEDIA/ALTA): ")
                self._enviar(
                    "publicar",
                    {
                        "tipo": tipo,
                        "titulo": titulo,
                        "descripcion": desc,
                        "categoria": cat,
                        "creditosEstimados": horas,
                        "detalle": detalle,
                    },
                )
            elif op == "6":
                tipo = input("Filtrar tipo (OFERTA/NECESIDAD o Enter para todos): ")
                cat = input("Filtrar categoría (o Enter): ")
                txt = input("Palabra clave (o Enter): ")
                zona = input("Filtrar zona (o Enter): ")
                self._enviar("buscar_catalogo", {"tipo": tipo, "categoria": cat, "texto": txt, "zona": zona})
            elif op == "7":
                id_pub = input("ID de tu publicación (PUB-...): ").strip()
                accion_p = input("¿Activar o Pausar? (A/P) [P]: ").strip().upper()
                self._enviar("cambiar_estado_publicacion", {"idPublicacion": id_pub, "activar": accion_p == "A"})
            elif op == "8":
                multi = input("¿Solo ciclos multilaterales de 3-4 personas? (S/N) [N]: ").strip().upper() == "S"
                self._enviar("detectar_ciclos", {"soloMultilaterales": multi})
            elif op == "9":
                mias = input("¿Solo coincidencias donde participo? (S/N) [N]: ").strip().upper() == "S"
                self._enviar("buscar_coincidencias", {"soloMias": mias})
            elif op == "10":
                self._enviar("listar_ciclos")
                id_ciclo = input("ID del ciclo a confirmar (CIC-...): ").strip()
                if id_ciclo:
                    self._enviar("confirmar_ciclo", {"idCiclo": id_ciclo})
            elif op == "11":
                self._enviar("listar_ciclos")
                id_ciclo = input("ID del ciclo a cancelar (CIC-...): ").strip()
                if id_ciclo:
                    self._enviar("cancelar_ciclo", {"idCiclo": id_ciclo})
            elif op == "12":
                self._enviar("cargar_demo_ciclo")
            elif op == "0":
                print("Hasta luego.")
                break


if __name__ == "__main__":
    interfaz = InterfazTrueketeaCLI()
    interfaz.menu_principal()
