import asyncio
import json
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import websockets

# Perfil público que o Raky Live Assistant deve acompanhar.
TIKTOK_USERNAME = "@LojinhaDaRaky"
LIVE_CHECK_INTERVAL = 60
LIVE_RETRY_INTERVAL = 60

ROOT = Path(__file__).resolve().parent
HTTP_HOST = "127.0.0.1"
HTTP_PORT = 8000
WS_HOST = "127.0.0.1"
WS_PORT = 8765
clients = set()
tiktok_state = "aguardando"


class QuietHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt, *args):
        print("[WEB]", fmt % args)


def start_web_server():
    server = ThreadingHTTPServer((HTTP_HOST, HTTP_PORT), QuietHandler)
    print(f"Painel local: http://{HTTP_HOST}:{HTTP_PORT}")
    server.serve_forever()


async def broadcast(payload):
    if not clients:
        print("Nenhum painel conectado ainda. Abra o endereço local no LIVE Studio.")
        return
    message = json.dumps(payload, ensure_ascii=False)
    results = await asyncio.gather(
        *(client.send(message) for client in list(clients)),
        return_exceptions=True,
    )
    for result in results:
        if isinstance(result, Exception):
            print("Aviso: não foi possível enviar para uma das telas:", result)


async def websocket_handler(websocket):
    clients.add(websocket)
    print("Painel conectado! ❤️")
    try:
        await websocket.wait_closed()
    finally:
        clients.discard(websocket)
        print("Painel desconectado.")


async def start_tiktok_listener():
    """Aguarda a LIVE pública começar e conecta sem exigir transmissão de teste."""
    global tiktok_state

    try:
        from TikTokLive import TikTokLiveClient
        from TikTokLive.events import CommentEvent, ConnectEvent, DisconnectEvent, GiftEvent
        try:
            from TikTokLive.events import FollowEvent, ShareEvent
        except ImportError:
            FollowEvent = ShareEvent = None
    except Exception as exc:
        tiktok_state = "biblioteca indisponível"
        print("\n[ TikTok ] Não consegui carregar a integração:", exc)
        print("[ TikTok ] Confira a instalação da dependência TikTokLive.")
        return

    client = TikTokLiveClient(unique_id=TIKTOK_USERNAME)

    @client.on(ConnectEvent)
    async def on_connect(event):
        nonlocal client
        global tiktok_state
        tiktok_state = "conectado"
        print(f"\n[ TikTok ] Conectado à LIVE de {TIKTOK_USERNAME}! ❤️")
        await broadcast({
            "type": "notice",
            "title": "🔴 Raky Live conectada!",
            "message": "Os eventos reais do TikTok estão chegando.",
            "durationMs": 5000,
        })

    @client.on(DisconnectEvent)
    async def on_disconnect(event):
        global tiktok_state
        tiktok_state = "desconectado"
        print("\n[ TikTok ] Conexão encerrada. Vou verificar novamente.")

    @client.on(CommentEvent)
    async def on_comment(event):
        username = getattr(getattr(event, "user", None), "nickname", None) or "Visitante"
        comment = str(getattr(event, "comment", "") or "").strip()
        if not comment:
            return
        print(f"[ Comentário ] {username}: {comment}")
        await broadcast({
            "type": "comment",
            "username": username,
            "comment": comment,
            "durationMs": 6500,
        })

    @client.on(GiftEvent)
    async def on_gift(event):
        gift = getattr(event, "gift", None)
        if gift is None:
            return
        # Presentes em sequência só são contabilizados quando a sequência termina.
        if getattr(gift, "streakable", False) and getattr(event, "streaking", False):
            return
        username = getattr(getattr(event, "user", None), "nickname", None) or "Alguém"
        gift_name = getattr(gift, "name", None) or "presente"
        quantity = max(1, int(getattr(event, "repeat_count", 1) or 1))
        diamonds = int(getattr(gift, "diamond_count", 0) or 0)
        label = f"{quantity}x {gift_name}" if quantity > 1 else gift_name
        points = diamonds * quantity
        print(f"[ Presente ] {username} enviou {label} ({points} diamantes)")
        await broadcast({
            "type": "gift",
            "username": username,
            "giftName": label,
            "points": points,
            "durationMs": 6500,
        })

    if FollowEvent is not None:
        @client.on(FollowEvent)
        async def on_follow(event):
            username = getattr(getattr(event, "user", None), "nickname", None) or "Alguém"
            print(f"[ Seguidor ] {username} começou a seguir!")
            await broadcast({
                "type": "notice",
                "title": "💚 Novo seguidor!",
                "message": f"{username} começou a seguir a LojinhaDaRaky.",
                "durationMs": 6000,
            })

    if ShareEvent is not None:
        @client.on(ShareEvent)
        async def on_share(event):
            username = getattr(getattr(event, "user", None), "nickname", None) or "Alguém"
            print(f"[ Compartilhamento ] {username} compartilhou a LIVE!")
            await broadcast({
                "type": "notice",
                "title": "📣 LIVE compartilhada!",
                "message": f"{username} compartilhou a transmissão.",
                "durationMs": 6000,
            })

    print(f"\n[ TikTok ] Monitorando {TIKTOK_USERNAME}.")
    print("[ TikTok ] Quando a LIVE pública começar, tentarei conectar automaticamente.")
    while True:
        try:
            tiktok_state = "verificando"
            is_live = await client.is_live()
            if not is_live:
                tiktok_state = "aguardando LIVE"
                await asyncio.sleep(LIVE_CHECK_INTERVAL)
                continue

            tiktok_state = "conectando"
            print(f"\n[ TikTok ] {TIKTOK_USERNAME} está ao vivo. Conectando...")
            task = await client.start()
            # Aguarda a conexão terminar para poder tentar novamente.
            await task
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            tiktok_state = "erro de conexão"
            print(f"\n[ TikTok ] Não foi possível conectar agora: {exc}")
        await asyncio.sleep(LIVE_RETRY_INTERVAL)


async def console():
    print("\nComandos de teste: dragão | pet | presente | comentario | status | sair")
    while True:
        command = await asyncio.to_thread(input, "> ")
        command = command.strip().lower()
        if command == "pet":
            await broadcast({
                "type": "pet",
                "name": "Dragão de demonstração",
                "price": "R$ 12,90",
                "stockText": "Modo de simulação • dados fictícios",
                "durationMs": 8000,
            })
        elif command in {"dragao", "dragão", "buscar dragao", "buscar dragão"}:
            print("[ Simulação de chat ] Alguém comentou: dragão")
            await broadcast({
                "type": "pet",
                "name": "Dragão",
                "price": "R$ 12,90",
                "stockText": "Resultado de demonstração • preço e estoque fictícios",
                "durationMs": 8000,
            })
        elif command == "presente":
            await broadcast({
                "type": "gift",
                "username": "Visitante de teste",
                "giftName": "Rosa",
                "points": 1,
                "durationMs": 6000,
            })
        elif command == "comentario":
            await broadcast({
                "type": "comment",
                "username": "Visitante de teste",
                "comment": "Que lojinha linda! ❤️",
                "durationMs": 6500,
            })
        elif command == "status":
            print(f"TikTok: {tiktok_state} | Perfil: {TIKTOK_USERNAME}")
            print(f"Painéis conectados: {len(clients)}")
        elif command in {"sair", "exit", "quit"}:
            print("Encerrando o Raky Live Assistant...")
            return
        elif command:
            print("Comando não reconhecido. Use: dragão, pet, presente, comentario, status ou sair")


async def main():
    threading.Thread(target=start_web_server, daemon=True).start()
    async with websockets.serve(websocket_handler, WS_HOST, WS_PORT):
        print("\nRaky Live Assistant iniciado.")
        print(f"Abra no LIVE Studio: http://{HTTP_HOST}:{HTTP_PORT}")
        print("Modo de simulação ativo: os comandos de teste não iniciam uma transmissão.")
        asyncio.create_task(start_tiktok_listener())
        await console()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nPrograma encerrado.")
