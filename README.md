# Raky Live Assistant

Painel local para o TikTok LIVE Studio, preparado para acompanhar o perfil público **@LojinhaDaRaky**.

## O que está preparado
- `index.html`: painel visual com cartões de pets, alertas de presentes, comentários e avisos.
- `app.py`: ponte local entre o computador e o painel, com modo de simulação e monitoramento da LIVE.
- `iniciar_windows.bat`: instala as dependências e inicia o programa.
- Integração com TikTokLive: verifica periodicamente se `@LojinhaDaRaky` iniciou uma LIVE pública e tenta conectar automaticamente.
- Eventos preparados: comentários, presentes (com filtro de sequência), novos seguidores e compartilhamentos.
- Comandos de simulação: `pet`, `presente`, `comentario` e `status`.

## Teste sem transmitir
1. Baixe o repositório em **Code → Download ZIP** e extraia a pasta.
2. Execute `iniciar_windows.bat`.
3. Deixe a janela preta aberta e mantenha a fonte de navegador do LIVE Studio apontando para o painel local.
4. Digite `pet`, `presente` ou `comentario` na janela preta para simular os eventos.
5. Digite `status` para ver o estado do monitoramento do TikTok.

Os comandos de simulação não iniciam uma transmissão e não enviam nada para o TikTok.

## Quando entrar ao vivo
Com o programa aberto, ele verifica a LIVE pública de `@LojinhaDaRaky` aproximadamente uma vez por minuto. Quando detectar a transmissão, tenta conectar e encaminhar comentários, presentes, novos seguidores e compartilhamentos para o painel.

A conexão real ainda precisa ser validada durante uma LIVE pública. A biblioteca TikTokLive é comunitária/não oficial e pode deixar de funcionar se o TikTok mudar seu protocolo. Não é necessário fornecer senha, cookie ou código de sessão do TikTok.

## Observações
- O Python e o painel precisam ficar abertos no mesmo computador.
- O endereço local do painel é `http://127.0.0.1:8000`.
- O monitoramento do TikTok depende de conexão com a internet.
- Se a biblioteca não instalar ou não carregar, a simulação local continua sendo útil para testar o visual e a ponte.
