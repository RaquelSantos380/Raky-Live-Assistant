import asyncio
import json
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import websockets

ROOT = Path(__file__).resolve().parent
HTTP_HOST = "127.0.0.1"
HTTP_PORT = 8000
WS_HOST = "127.0.0.1"
WS_PORT = 8765
clients = set()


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


async def console():
    print("\nComandos de teste: pet | presente | sair")
    while True:
        command = await asyncio.to_thread(input, "> ")
        command = command.strip().lower()
        if command == "pet":
            await broadcast({
                "type": "pet",
                "name": "Dragão de demonstração",
                "price": "R$ 12,90",
                "stockText": "Teste de conexão • dados fictícios",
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
        elif command in {"sair", "exit", "quit"}:
            print("Encerrando o Raky Live Assistant...")
            return
        elif command:
            print("Comando não reconhecido. Use: pet, presente ou sair")


async def main():
    threading.Thread(target=start_web_server, daemon=True).start()
    async with websockets.serve(websocket_handler, WS_HOST, WS_PORT):
        print("\nRaky Live Assistant iniciado.")
        print(f"Abra no LIVE Studio: http://{HTTP_HOST}:{HTTP_PORT}")
        print("Esta é a versão de teste: ainda não lê o TikTok real.")
        await console()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nPrograma encerrado.")
