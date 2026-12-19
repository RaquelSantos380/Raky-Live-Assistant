# Raky Live Assistant

Painel local para o TikTok LIVE Studio, preparado para acompanhar o perfil público **@lojinhadaraky** e pesquisar os pets publicados na loja Raky Pets.

## O que está preparado
- `index.html`: painel visual com cartões de pets, fotos, preços, alertas de presentes, comentários e avisos.
- `app.py`: ponte local entre o computador e o painel, com modo de simulação e monitoramento da LIVE.
- `iniciar_windows.bat`: instala as dependências e inicia o programa.
- Busca de pets no mesmo endpoint público usado pela vitrine da Raky Pets (`smart-worker`).
- Atualização automática do catálogo a cada 30 segundos.
- A busca considera apenas pets publicados e disponíveis no estoque atual, com nome, variação, preço e foto vindos da loja.
- Eventos preparados: comentários, presentes, novos seguidores e compartilhamentos.
- **Placar de Carinho:** ranking ao vivo dos três maiores apoiadores, com medalhas e pontos equivalentes aos diamantes recebidos.
- O placar é zerado quando uma nova LIVE é detectada e permanece na tela se o painel reconectar.
- Comandos locais: nome do pet, `buscar <nome>`, `presente` (simula Rosa), `galaxia` (simula Galáxia), `status`.

## Teste sem transmitir
1. Baixe o repositório em **Code → Download ZIP** e extraia a pasta.
2. Execute `iniciar_windows.bat`.
3. Deixe a janela preta aberta e mantenha a fonte de navegador do LIVE Studio apontando para o painel local.
4. Aguarde a mensagem `[ Catálogo ] ... pet(s) disponíveis carregados da Raky Pets`.
5. Digite `dragão` ou `buscar <nome do pet>` na janela preta.
6. O painel deve mostrar o pet encontrado na publicação atual da loja, com preço, foto e disponibilidade reais.
7. Digite `presente` e depois `galaxia` para simular presentes e conferir o Placar de Carinho. A simulação usa o mesmo visitante de teste; a Galáxia adiciona 1.000 pontos fictícios apenas para testar a visualização.
8. Digite `status` para ver quantos pets foram carregados.

Os comandos de busca são simulações locais: não iniciam transmissão nem enviam mensagens ao TikTok. Eles consultam o catálogo publicado da loja.

## Quando entrar ao vivo
Com o programa aberto, ele verifica a LIVE pública de `@lojinhadaraky` aproximadamente uma vez por minuto. Quando detectar a transmissão, tenta conectar e encaminhar comentários, presentes, novos seguidores e compartilhamentos. Comentários que contenham o nome de um pet publicado e disponível acionam a busca no catálogo da Raky Pets.

A conexão real ainda precisa ser validada durante uma LIVE pública. A biblioteca TikTokLive é comunitária/não oficial e pode deixar de funcionar se o TikTok mudar seu protocolo. Não é necessário fornecer senha, cookie ou código de sessão do TikTok.

## Observações
- O Python e o painel precisam ficar abertos no mesmo computador.
- O endereço local do painel é `http://127.0.0.1:8000`.
- O monitoramento do TikTok e a atualização do catálogo dependem de internet.
- Se o catálogo não carregar, confira a mensagem `[ Catálogo ]` e digite `status`.
- O painel só apresenta itens que estão na publicação atual e com estoque disponível na Raky Pets.
