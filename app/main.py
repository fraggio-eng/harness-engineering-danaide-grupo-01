from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db, init_db
from app.schemas import (
    AbiertosPorNivelResponse,
    CumplimientoSlaResponse,
    RespuestaCreate,
    RespuestaResponse,
    RevisionSlaResponse,
    TicketAsignacion,
    TicketCreate,
    TicketDetalleResponse,
    TicketResumenResponse,
)
from app.services import (
    EstadoNoPermiteAsignar,
    EstadoNoPermiteCerrar,
    EstadoNoPermiteEscalar,
    EstadoNoPermiteResponder,
    FiltroInvalido,
    NivelNoPermiteEscalar,
    asignar_ticket,
    cerrar_ticket,
    consultar_ticket,
    escalar_ticket,
    listar_tickets,
    registrar_ticket,
    reportar_abiertos_por_nivel,
    reportar_cumplimiento_sla,
    responder_ticket,
    revisar_sla,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Mesa de Ayuda API",
    version="0.1.0",
    lifespan=lifespan,
)


@app.post(
    "/tickets",
    response_model=TicketDetalleResponse,
    status_code=status.HTTP_201_CREATED,
)
def crear_ticket(payload: TicketCreate, db: Session = Depends(get_db)):
    return registrar_ticket(db, payload)


@app.get(
    "/tickets",
    response_model=list[TicketResumenResponse],
)
def obtener_listado_tickets(
    estado: str | None = None,
    prioridad: str | None = None,
    cliente: str | None = None,
    nivel: str | None = None,
    db: Session = Depends(get_db),
):
    try:
        return listar_tickets(db, estado=estado, prioridad=prioridad, cliente=cliente, nivel=nivel)
    except FiltroInvalido as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        )


@app.get(
    "/tickets/{ticket_id}",
    response_model=TicketDetalleResponse,
)
def obtener_ticket(ticket_id: str, db: Session = Depends(get_db)):
    ticket = consultar_ticket(db, ticket_id)
    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El ticket consultado no existe.",
        )
    return ticket


@app.post(
    "/tickets/revision-sla",
    response_model=RevisionSlaResponse,
)
def revisar_sla_de_tickets(db: Session = Depends(get_db)):
    return revisar_sla(db)


@app.get(
    "/reportes/abiertos-por-nivel",
    response_model=AbiertosPorNivelResponse,
)
def obtener_reporte_de_abiertos_por_nivel(db: Session = Depends(get_db)):
    return reportar_abiertos_por_nivel(db)


@app.get(
    "/reportes/cumplimiento-sla",
    response_model=CumplimientoSlaResponse,
)
def obtener_reporte_de_cumplimiento_sla(db: Session = Depends(get_db)):
    return reportar_cumplimiento_sla(db, datetime.now(timezone.utc))


@app.post(
    "/tickets/{ticket_id}/asignacion",
    response_model=TicketDetalleResponse,
)
def asignar_persona_a_ticket(
    ticket_id: str, payload: TicketAsignacion, db: Session = Depends(get_db)
):
    try:
        ticket = asignar_ticket(db, ticket_id, payload)
    except EstadoNoPermiteAsignar:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Solo se puede asignar un ticket en estado Abierto o Derivado.",
        )
    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El ticket consultado no existe.",
        )
    return ticket


@app.post(
    "/tickets/{ticket_id}/respuestas",
    response_model=RespuestaResponse,
    status_code=status.HTTP_201_CREATED,
)
def registrar_respuesta_en_ticket(
    ticket_id: str, payload: RespuestaCreate, db: Session = Depends(get_db)
):
    try:
        respuesta = responder_ticket(db, ticket_id, payload)
    except EstadoNoPermiteResponder:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Solo se puede responder un ticket en estado En proceso.",
        )
    if respuesta is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El ticket consultado no existe.",
        )
    return respuesta


@app.post(
    "/tickets/{ticket_id}/escalamiento",
    response_model=TicketDetalleResponse,
)
def escalar_ticket_por_id(ticket_id: str, db: Session = Depends(get_db)):
    try:
        ticket = escalar_ticket(db, ticket_id)
    except EstadoNoPermiteEscalar:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Solo se puede escalar un ticket en estado En proceso.",
        )
    except NivelNoPermiteEscalar:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El ticket ya está en el nivel 3.",
        )
    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El ticket consultado no existe.",
        )
    return ticket


@app.post(
    "/tickets/{ticket_id}/cierre",
    response_model=TicketDetalleResponse,
)
def cerrar_ticket_por_id(ticket_id: str, db: Session = Depends(get_db)):
    try:
        ticket = cerrar_ticket(db, ticket_id)
    except EstadoNoPermiteCerrar:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Solo se puede cerrar un ticket en estado En proceso.",
        )
    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El ticket consultado no existe.",
        )
    return ticket
