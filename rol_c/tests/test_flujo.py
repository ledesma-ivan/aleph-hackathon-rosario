"""Prueba sin Telegram: simula mensajes contra los handlers. Uso: python -m tests.test_flujo"""
import asyncio
import datetime as dt
import os
import tempfile
from pathlib import Path

os.environ["MODO_DEMO"] = "1"
os.environ["MOTOR_REAL"] = "0"  # el .env no debe cambiar la prueba
os.environ["TURNO_PRUEBA"] = ""
os.environ["MAPA_URL"] = "http://127.0.0.1:9"  # mapa apagado

from telegram import CallbackQuery, Chat, Location, Message, MessageEntity, Update, User
from telegram.ext import ExtBot

from bot import clientes, textos
from bot.catalogo import AR, LOCALIDADES, TERMINALES, franjas
from bot.main import construir

enviado: list[str] = []


async def falso_post(self, endpoint, data=None, *a, **k):
    data = data or {}
    if endpoint == "getMe":
        return {"id": 1, "is_bot": True, "first_name": "t", "username": "test_bot"}
    enviado.append(str(data.get("text") or data.get("title") or ""))
    if endpoint == "answerCallbackQuery":
        return True
    return {"message_id": 1, "date": 0, "chat": {"id": 5, "type": "private"}}


async def main():
    ExtBot._do_post = falso_post
    app = construir("1:prueba")
    await app.initialize()
    user, chat = User(5, "Chofer", False), Chat(5, "private")
    n = 0

    async def manda(texto=None, loc=None, cb=None):
        nonlocal n
        n += 1
        enviado.clear()
        ent = ([MessageEntity("bot_command", 0, len(texto.split()[0]))]
               if texto and texto.startswith("/") else None)
        m = Message(n, dt.datetime.now(dt.timezone.utc), chat, from_user=user,
                    text=texto, entities=ent, location=loc)
        m.set_bot(app.bot)
        if cb:
            q = CallbackQuery(str(n), user, "x", message=m, data=cb)
            q.set_bot(app.bot)
            u = Update(n, callback_query=q)
        else:
            u = Update(n, message=m)
        await app.process_update(u)
        salida = " | ".join(t for t in enviado if t)
        print(f">>> {cb or texto or 'ubicación'}\n    {salida}")
        assert textos.ERROR not in salida, salida
        return salida

    # los reportes de prueba no tocan seed/
    seed_real = clientes.SEED
    tmp = Path(tempfile.mkdtemp())

    for pueblo in LOCALIDADES:
        await manda("/start jurado")
        await manda(pueblo)
        await manda(list(TERMINALES)[0])
        assert f"Desde {pueblo.split(' ', 1)[1]}" in await manda(list(franjas())[0])
    assert "Directa" in await manda(cb="ruta:comparar")
    # día y después franja
    await manda("/start")
    await manda(list(LOCALIDADES)[0])
    assert textos.PIDE_DIA in await manda(list(TERMINALES)[0])
    assert textos.PIDE_TURNO in await manda(textos.BTN_MANANA)
    assert "Turno 06:00–08:00" in await manda("🌅 Mañana 06–08")
    # probar otra hora con una franja lejana, para que no dependa del reloj
    await manda("/start")
    await manda(list(LOCALIDADES)[0])
    await manda(list(TERMINALES)[0])
    await manda(list(franjas())[-1])
    assert "Turno" in await manda(cb="hora:-60")
    assert "Convoy" in await manda(cb="convoy")
    assert "Parada" in await manda(textos.BTN_PARADA)
    await manda(textos.BTN_REPORTAR)
    original = clientes.json.dumps
    clientes.SEED = tmp  # solo para el archivo de pendientes
    # sin GPS reciente pide la ubicación antes de enviar, y envía una sola vez
    assert "Tocá Mi ubicación" in await manda(cb="ataque:boquilleo")
    assert (await manda(loc=Location(-60.9, -33.0))).count("guardado") == 1  # mapa apagado
    assert "guardado" in await manda(cb="ataque:piedras")  # GPS reciente: 2 toques
    assert len((tmp / "reportes_pendientes.jsonl").read_text("utf-8").splitlines()) == 2
    # en medio de "Nueva bajada", la ubicación va al reporte
    app.user_data[5].pop("gps_ts")
    await manda("/start")
    await manda(textos.BTN_REPORTAR)
    await manda(cb="ataque:otro")
    assert "guardado" in await manda(loc=Location(-60.9, -33.0))
    clientes.SEED = seed_real
    # aviso de salida
    await manda("/start")
    await manda(list(LOCALIDADES)[0])
    await manda(list(TERMINALES)[0])
    await manda(list(franjas())[-1])
    assert "te escribo" in await manda(cb="avisar")
    await manda(cb="avisar")
    assert len([j for j in app.job_queue.jobs() if j.name == "salida:5"]) == 1
    # franja a la que ya no se llega: lo dice
    await manda("/start")
    await manda(list(LOCALIDADES)[0])
    await manda(list(TERMINALES)[0])
    ya = dt.datetime.now(AR).replace(microsecond=0)
    app.user_data[5]["franjas"] = {"🕑 ya": (ya.isoformat(), (ya + dt.timedelta(hours=2)).isoformat())}
    assert textos.SALIDA_PASADA in await manda("🕑 ya")
    # fuera de la conversación el bot igual contesta
    assert textos.NO_ENTENDI in await manda("hola")
    clientes.SEED = seed_real
    assert original is clientes.json.dumps
    # motor real caído: avisa y no muestra ningún ejemplo
    os.environ.update(MOTOR_REAL="1", MOTOR_URL="http://127.0.0.1:9")
    await manda("/start")
    await manda(list(LOCALIDADES)[0])
    await manda(list(TERMINALES)[0])
    salida = await manda(list(franjas())[0])
    assert textos.SIN_MOTOR in salida and "Turno" not in salida
    os.environ["MOTOR_REAL"] = "0"
    await manda("/start")
    assert textos.NO_ENTENDI in await manda("hola")
    assert textos.CANCELADO in await manda(textos.BTN_CANCELAR)
    f = franjas(dt.datetime(2026, 11, 28, 21, 30, tzinfo=AR))
    assert len(f) == 9 and all("Mañana" in k for k in f)
    await app.shutdown()
    print("TODO OK")


asyncio.run(main())
