import asyncio
import difflib
import json
import threading
import unicodedata
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen

import websockets

# Perfil público acompanhado pelo Raky Live Assistant.
TIKTOK_USERNAME = "@lojinhadaraky"

# Este é o mesmo endpoint público que o site Raky Pets usa para montar a vitrine.
CATALOG_URL = "https://tbwqkfdfzldozdrjdylo.supabase.co/functions/v1/smart-worker"
CATALOG_REFRESH_SECONDS = 30
LIVE_CHECK_INTERVAL = 60
LIVE_RETRY_INTERVAL = 60

ROOT = Path(__file__).resolve().parent
HTTP_HOST = "127.0.0.1"
HTTP_PORT = 8000
WS_HOST = "127.0.0.1"
WS_PORT = 8765
clients = set()
tiktok_state = "aguardando"
catalog_pets = []
catalog_version = None
catalog_error = None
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


def _download_catalog():
    request = Request(
        CATALOG_URL,
        headers={"User-Agent": "Raky-Live-Assistant/1.0", "Accept": "application/json"},
    )
    with urlopen(request, timeout=15) as response:
        if response.status != 200:
            raise RuntimeError(f"Catálogo respondeu HTTP {response.status}")
        data = json.loads(response.read().decode("utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("pets"), list):
        raise RuntimeError("A resposta do catálogo não contém a lista de pets.")
    return data


async def refresh_catalog():
    global catalog_pets, catalog_version, catalog_error
    try:
        data = await asyncio.to_thread(_download_catalog)
        # O endpoint já filtra o catálogo publicado e o estoque disponível,
        # exatamente como a vitrine pública da Raky Pets.
        catalog_pets = [
            pet for pet in data["pets"]
            if isinstance(pet, dict) and pet.get("name") and pet.get("available", True)
        ]
        catalog_version = data.get("version")
        catalog_error = None
        print(f"[ Catálogo ] {len(catalog_pets)} pet(s) disponíveis carregados da Raky Pets (publicação {catalog_version}).")
        return True
    except Exception as exc:
        catalog_error = str(exc)
        print(f"[ Catálogo ] Não consegui atualizar a vitrine da Raky Pets: {exc}")
        return False


async def catalog_refresh_loop():
    await refresh_catalog()
    while True:
        await asyncio.sleep(CATALOG_REFRESH_SECONDS)
        await refresh_catalog()


def normalize_text(value):
    value = unicodedata.normalize("NFD", str(value or "").casefold())
    value = "".join(char for char in value if unicodedata.category(char) != "Mn")
    return " ".join(value.split())


# Índice independente para cada combinação solicitada durante esta execução.
rotation_positions = {}

CATEGORY_ALIASES = {
    "brinquedo": "B", "brinquedos": "B", "toy": "B", "toys": "B",
    "roupa": "P", "roupas": "P", "clothing": "P", "clothes": "P",
    "figurinha": "G", "figurinhas": "G", "sticker": "G", "stickers": "G",
    "veiculo": "V", "veiculos": "V", "vehicle": "V", "vehicles": "V",
    "comida": "C", "comidas": "C", "food": "C", "foods": "C",
    "carrinho": "S", "carrinhos": "S", "carrinho de bebe": "S",
    "stroller": "S", "strollers": "S",
}

VARIATION_ALIASES = {
    "normal": "NORMAL", "norm": "NORMAL",
    "mega": "MEGA", "m": "MEGA",
    "neon": "NEON", "n": "NEON",
    "fly": "FLY", "voador": "FLY",
    "ride": "RIDE", "montavel": "RIDE",
    "nfr": "NFR", "nr": "NR", "fr": "FR", "mr": "MR",
    "mfr": "MFR", "nf": "NF", "mf": "MF",
}


def _variation_code(value):
    value = normalize_text(value).replace(" ", "").upper()
    return value or "NORMAL"


def _parse_pet_request(comment):
    text = normalize_text(comment)
    for prefix in ("buscar ", "procura ", "procurar ", "quero ", "tem ", "mostra ", "quanto e ", "quanto "):
        if text.startswith(prefix):
            text = text[len(prefix):].strip()
            break

    words = text.split()
    category = None
    variation_terms = []
    name_words = []
    i = 0
    while i < len(words):
        # Reconhece "carrinho de bebe" como uma categoria só.
        if words[i:i + 3] == ["carrinho", "de", "bebe"]:
            category = "S"
            i += 3
            continue
        word = words[i]
        if word in CATEGORY_ALIASES:
            category = CATEGORY_ALIASES[word]
        elif word in VARIATION_ALIASES:
            variation_terms.append(VARIATION_ALIASES[word])
        else:
            name_words.append(word)
        i += 1

    # Siglas compostas podem vir coladas ao nome ou separadas.
    name_query = " ".join(name_words).strip()
    return name_query, category, tuple(variation_terms)


def _matches_requested_variation(pet, requested):
    if not requested:
        return True
    code = _variation_code(pet.get("variation"))
    for term in requested:
        if term == "NORMAL" and code != "NORMAL":
            return False
        if term == "MEGA" and not code.startswith("M"):
            return False
        if term == "NEON" and not code.startswith("N"):
            return False
        if term == "FLY" and "F" not in code:
            return False
        if term == "RIDE" and "R" not in code:
            return False
        if term not in {"NORMAL", "MEGA", "NEON", "FLY", "RIDE"} and code != term:
            return False
    return True


def find_pet_from_comment(comment):
    name_query, requested_category, requested_variation = _parse_pet_request(comment)
    if len(name_query) < 2:
        return None

    matches = []
    for pet in catalog_pets:
        name = normalize_text(pet.get("name"))
        if len(name) < 2:
            continue

        # No catálogo da Raky, as categorias não-pet são códigos no campo
        # variation: B/P/G/V/C/S. O restante representa a variação do pet.
        stored_code = _variation_code(pet.get("variation"))
        item_category = stored_code if stored_code in {"B", "P", "G", "V", "C", "S"} else "pet"
        if requested_category:
            if item_category != requested_category:
                continue
        elif item_category != "pet":
            # Uma busca simples por nome não deve misturar pets com brinquedos,
            # roupas, veículos ou outras categorias.
            continue

        if not _matches_requested_variation(pet, requested_variation):
            continue

        if name_query == name:
            score = 1.0
        elif name_query in name:
            score = 0.98
        elif any(token.startswith(name_query) for token in name.split()):
            score = 0.94
        else:
            name_tokens = name.split()
            query_tokens = name_query.split()
            if all(any(q == n or n.startswith(q) for n in name_tokens) for q in query_tokens):
                score = 0.92
            else:
                score = difflib.SequenceMatcher(None, name_query, name).ratio()
                for token in name_tokens:
                    score = max(score, difflib.SequenceMatcher(None, name_query, token).ratio())
        if score >= 0.52:
            matches.append((score, len(name), pet))

    if not matches:
        return None

    matches.sort(key=lambda item: (item[0], item[1]), reverse=True)
    best_score, best_length, _ = matches[0]
    # A alternância ocorre somente entre resultados do mesmo nome e filtros.
    best_matches = [
        pet for score, length, pet in matches
        if score == best_score and length == best_length
    ]
    rotation_key = (name_query, requested_category or "pet", requested_variation)
    position = rotation_positions.get(rotation_key, 0) % len(best_matches)
    rotation_positions[rotation_key] = position + 1
    return best_matches[position]

def money_brl(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "Consulte a loja"
    formatted = f"{number:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def pet_display_name(pet):
    name = str(pet.get("name") or "Pet")
    variation = str(pet.get("variation") or "").strip()
    if variation and variation.casefold() != "normal":
        return f"{name} {variation}"
    return name


async def show_catalog_pet(pet, requested_by=None):
    quantity = int(pet.get("quantity") or 0)
    stock_text = f"{quantity} disponível(is) na Raky Pets"
    if requested_by:
        stock_text = f"Pedido por {requested_by} • {stock_text}"
    await broadcast({
        "type": "pet",
        "name": pet_display_name(pet),
        "price": money_brl(pet.get("price")),
        "image": pet.get("image_url") or "",
        "stockText": stock_text,
        "durationMs": 9000,
    })


async def search_and_show_pet(comment, requested_by=None):
    if not catalog_pets:
        await refresh_catalog()
    pet = find_pet_from_comment(comment)
    if not pet:
        if catalog_error:
            message = "Não consegui acessar o catálogo da loja agora. Vou tentar atualizar novamente."
        else:
            message = f"Não encontrei “{comment}” entre os pets publicados e disponíveis."
        print(f"[ Busca ] {message}")
        await broadcast({
            "type": "notice",
            "title": "🔎 Busca na Raky Pets",
            "message": message,
            "durationMs": 6500,
        })
        return
    print(f"[ Busca ] {requested_by or 'Teste'} pediu {pet_display_name(pet)} — {money_brl(pet.get('price'))}")
    await show_catalog_pet(pet, requested_by=requested_by)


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
        return

    client = TikTokLiveClient(unique_id=TIKTOK_USERNAME)

    @client.on(ConnectEvent)
    async def on_connect(event):
        global tiktok_state
        tiktok_state = "conectado"
        print(f"\n[ TikTok ] Conectado à LIVE de {TIKTOK_USERNAME}! ❤️")
        await broadcast({
            "type": "notice",
            "title": "🔴 Raky Live conectada!",
            "message": "Comentários e presentes reais serão recebidos.",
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
        await search_and_show_pet(comment, requested_by=username)

    @client.on(GiftEvent)
    async def on_gift(event):
        gift = getattr(event, "gift", None)
        if gift is None:
            return
        if getattr(gift, "streakable", False) and getattr(event, "streaking", False):
            return
        username = getattr(getattr(event, "user", None), "nickname", None) or "Alguém"
        gift_name = getattr(gift, "name", None) or "presente"
        quantity = max(1, int(getattr(event, "repeat_count", 1) or 1))
        label = f"{quantity}x {gift_name}" if quantity > 1 else gift_name
        print(f"[ Presente ] {username} enviou {label}")
        await broadcast({
            "type": "gift",
            "username": username,
            "giftName": label,
            "durationMs": 6500,
        })

    if FollowEvent is not None:
        @client.on(FollowEvent)
        async def on_follow(event):
            username = getattr(getattr(event, "user", None), "nickname", None) or "Alguém"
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
            await broadcast({
                "type": "notice",
                "title": "📣 LIVE compartilhada!",
                "message": f"{username} compartilhou a transmissão.",
                "durationMs": 6000,
            })

    print(f"\n[ TikTok ] Monitorando {TIKTOK_USERNAME}.")
    print("[ TikTok ] A conexão real será tentada quando a LIVE pública começar.")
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
            await task
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            tiktok_state = "erro de conexão"
            print(f"\n[ TikTok ] Não foi possível conectar agora: {exc}")
        await asyncio.sleep(LIVE_RETRY_INTERVAL)


async def console():
    print("\nComandos: nome do pet | presente (simula Rosa) | galaxia (simula Galáxia) | status | sair")
    while True:
        command = await asyncio.to_thread(input, "> ")
        command = command.strip()
        lowered = command.casefold()
        if lowered == "pet":
            print("Agora a busca usa o catálogo real. Digite o nome do pet.")
        elif lowered in {"dragao", "dragão"}:
            await search_and_show_pet("dragão", requested_by="Teste local")
        elif lowered.startswith("buscar "):
            await search_and_show_pet(command[7:].strip(), requested_by="Teste local")
        elif lowered not in {"presente", "galaxia", "comentario", "status", "sair", "exit", "quit"} and lowered:
            await search_and_show_pet(command, requested_by="Teste local")
        elif lowered in {"presente", "galaxia"}:
            demo_name = "Galáxia" if lowered == "galaxia" else "Rosa"
            demo_user = "Visitante de teste"
            await broadcast({
                "type": "gift",
                "username": demo_user,
                "giftName": demo_name,
                "durationMs": 6000,
            })
        elif lowered == "comentario":
            await search_and_show_pet("dragão", requested_by="Visitante de teste")
        elif lowered == "status":
            print(f"TikTok: {tiktok_state} | Perfil: {TIKTOK_USERNAME}")
            print(f"Catálogo: {len(catalog_pets)} pet(s) carregados | publicação: {catalog_version}")
            if catalog_error:
                print(f"Último erro do catálogo: {catalog_error}")
            print(f"Painéis conectados: {len(clients)}")
        elif lowered in {"sair", "exit", "quit"}:
            print("Encerrando o Raky Live Assistant...")
            return
        elif lowered:
            print("Comando não reconhecido. Digite o nome do pet diretamente, ou use: presente, status ou sair")


async def main():
    threading.Thread(target=start_web_server, daemon=True).start()
    async with websockets.serve(websocket_handler, WS_HOST, WS_PORT):
        print("\nRaky Live Assistant iniciado.")
        print(f"Abra no LIVE Studio: http://{HTTP_HOST}:{HTTP_PORT}")
        print("Modo de simulação ativo: buscas usam o catálogo publicado da Raky Pets.")
        asyncio.create_task(catalog_refresh_loop())
        asyncio.create_task(start_tiktok_listener())
        await console()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nPrograma encerrado.")
