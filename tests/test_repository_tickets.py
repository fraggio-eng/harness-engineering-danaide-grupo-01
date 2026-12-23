from datetime import datetime


def test_r6_repositorio_genera_registros_distintos(tmp_path):
    from sqlalchemy import select
    from app.db import Base, create_engine_for_url, create_session_factory
    from app.models import Ticket

    db_url = f"sqlite:///{tmp_path / 'test_tickets.db'}"
    engine = create_engine_for_url(db_url)
    Base.metadata.create_all(bind=engine)
    SessionLocal = create_session_factory(engine)

    with SessionLocal() as session:
        ticket_1 = Ticket(
            cliente="Cliente Sintético SA",
            titulo="Error en portal interno",
            categoria="Aplicaciones",
            prioridad="Alta",
            descripcion="No carga la pantalla de inicio al ingresar.",
        )
        ticket_2 = Ticket(
            cliente="Cliente Sintético SA",
            titulo="Error en portal interno",
            categoria="Aplicaciones",
            prioridad="Alta",
            descripcion="No carga la pantalla de inicio al ingresar.",
        )
        session.add_all([ticket_1, ticket_2])
        session.commit()
        session.refresh(ticket_1)
        session.refresh(ticket_2)

        assert ticket_1.id is not None
        assert ticket_2.id is not None
        assert ticket_1.id != ticket_2.id
        assert ticket_1.seq < ticket_2.seq

        todos = session.scalars(select(Ticket)).all()
        assert len(todos) == 2

    engine.dispose()


def test_r5_modelo_ticket_sin_vencimiento_por_defecto(tmp_path):
    from app.db import Base, create_engine_for_url, create_session_factory
    from app.models import Ticket

    db_url = f"sqlite:///{tmp_path / 'test_defaults.db'}"
    engine = create_engine_for_url(db_url)
    Base.metadata.create_all(bind=engine)
    SessionLocal = create_session_factory(engine)

    with SessionLocal() as session:
        ticket = Ticket(
            cliente="Empresa Demo",
            titulo="Falla en impresora de red",
            categoria="Infraestructura",
            prioridad="Media",
            descripcion="La impresora del piso 2 no responde.",
        )
        session.add(ticket)
        session.commit()
        session.refresh(ticket)

        assert ticket.estado == "Abierto"
        assert ticket.asignacion is None
        assert isinstance(ticket.fecha_creacion, datetime)
        assert ticket.sla_primera_respuesta_vence_en is None
        assert ticket.sla_resolucion_vence_en is None

    engine.dispose()


def test_get_db_entrega_y_cierra_sesion(tmp_path, monkeypatch):
    from sqlalchemy.orm import Session
    from app import db

    db_url = f"sqlite:///{tmp_path / 'test_dep.db'}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    db.reset_db_cache()

    gen = db.get_db()
    session = next(gen)
    assert isinstance(session, Session)
    gen.close()
    db.reset_db_cache()


def test_cierre_condicional_no_pisa_otro_estado(tmp_path):
    from sqlalchemy import select
    from app.db import Base, create_engine_for_url, create_session_factory
    from app.models import Ticket
    from app.repositories import cerrar_ticket_en_bd

    db_url = f"sqlite:///{tmp_path / 'test_cierre.db'}"
    engine = create_engine_for_url(db_url)
    Base.metadata.create_all(bind=engine)
    SessionLocal = create_session_factory(engine)

    with SessionLocal() as sesion_cierre:
        ticket = Ticket(
            cliente="ana.gomez@example.com",
            titulo="Sin acceso a la VPN",
            categoria="Redes",
            prioridad="Media",
            descripcion="La conexión se corta al iniciar sesión.",
            estado="En proceso",
            asignacion="Operador Ejemplo",
        )
        sesion_cierre.add(ticket)
        sesion_cierre.commit()
        ticket_id = ticket.id

        with SessionLocal() as otra_sesion:
            otro = otra_sesion.scalar(select(Ticket).where(Ticket.id == ticket_id))
            otro.estado = "Bloqueado"
            otra_sesion.commit()

        filas = cerrar_ticket_en_bd(sesion_cierre, ticket_id)

        assert filas == 0

    with SessionLocal() as lectura:
        assert lectura.scalar(select(Ticket.estado).where(Ticket.id == ticket_id)) == "Bloqueado"
    engine.dispose()


def test_escalamiento_condicional_no_pisa_otro_estado(tmp_path):
    from sqlalchemy import select
    from app.db import Base, create_engine_for_url, create_session_factory
    from app.models import Ticket
    from app.repositories import escalar_ticket_en_bd

    db_url = f"sqlite:///{tmp_path / 'test_escalamiento.db'}"
    engine = create_engine_for_url(db_url)
    Base.metadata.create_all(bind=engine)
    SessionLocal = create_session_factory(engine)

    with SessionLocal() as sesion_escalamiento:
        ticket = Ticket(
            cliente="ana.gomez@example.com",
            titulo="Sin acceso a la VPN",
            categoria="Redes",
            prioridad="Media",
            descripcion="La conexión se corta al iniciar sesión.",
            estado="En proceso",
            asignacion="Operador Ejemplo",
        )
        sesion_escalamiento.add(ticket)
        sesion_escalamiento.commit()
        ticket_id = ticket.id

        with SessionLocal() as otra_sesion:
            otro = otra_sesion.scalar(select(Ticket).where(Ticket.id == ticket_id))
            otro.estado = "Bloqueado"
            otra_sesion.commit()

        filas = escalar_ticket_en_bd(sesion_escalamiento, ticket_id)

        assert filas == 0

    with SessionLocal() as lectura:
        guardado = lectura.scalar(select(Ticket).where(Ticket.id == ticket_id))
        assert (guardado.estado, guardado.nivel) == ("Bloqueado", 1)
    engine.dispose()


def test_asignacion_condicional_no_pisa_otro_estado(tmp_path):
    from sqlalchemy import select
    from app.db import Base, create_engine_for_url, create_session_factory
    from app.models import Ticket
    from app.repositories import asignar_ticket_en_bd

    db_url = f"sqlite:///{tmp_path / 'test_asignacion.db'}"
    engine = create_engine_for_url(db_url)
    Base.metadata.create_all(bind=engine)
    SessionLocal = create_session_factory(engine)

    with SessionLocal() as sesion_asignacion:
        ticket = Ticket(
            cliente="ana.gomez@example.com",
            titulo="Sin acceso a la VPN",
            categoria="Redes",
            prioridad="Media",
            descripcion="La conexión se corta al iniciar sesión.",
        )
        sesion_asignacion.add(ticket)
        sesion_asignacion.commit()
        ticket_id = ticket.id

        with SessionLocal() as otra_sesion:
            otro = otra_sesion.scalar(select(Ticket).where(Ticket.id == ticket_id))
            otro.estado = "Bloqueado"
            otra_sesion.commit()

        filas = asignar_ticket_en_bd(sesion_asignacion, ticket_id, "Operador Ejemplo")

        assert filas == 0

    with SessionLocal() as lectura:
        guardado = lectura.scalar(select(Ticket).where(Ticket.id == ticket_id))
        assert (guardado.estado, guardado.asignacion) == ("Bloqueado", None)
    engine.dispose()


def test_revision_condicional_no_pisa_un_cierre(tmp_path):
    from datetime import timedelta, timezone

    from sqlalchemy import select
    from app.db import Base, create_engine_for_url, create_session_factory
    from app.models import Ticket
    from app.repositories import cerrar_ticket_en_bd, revisar_sla_en_bd

    db_url = f"sqlite:///{tmp_path / 'test_revision_cierre.db'}"
    engine = create_engine_for_url(db_url)
    Base.metadata.create_all(bind=engine)
    SessionLocal = create_session_factory(engine)
    ahora = datetime.now(timezone.utc)

    with SessionLocal() as sesion_revision:
        ticket = Ticket(
            cliente="ana.gomez@example.com",
            titulo="Sin acceso a la VPN",
            categoria="Redes",
            prioridad="Media",
            descripcion="La conexión se corta al iniciar sesión.",
            estado="En proceso",
            asignacion="Operador Ejemplo",
            sla_primera_respuesta_vence_en=ahora - timedelta(hours=1),
        )
        sesion_revision.add(ticket)
        sesion_revision.commit()
        ticket_id = ticket.id

        with SessionLocal() as otra_sesion:
            assert cerrar_ticket_en_bd(otra_sesion, ticket_id) == 1

        revisar_sla_en_bd(sesion_revision, ahora)

    with SessionLocal() as lectura:
        guardado = lectura.scalar(select(Ticket).where(Ticket.id == ticket_id))
        assert (guardado.estado, guardado.nivel, guardado.sla_primera_respuesta_vencida) == ("Cerrado", 1, False)
    engine.dispose()
