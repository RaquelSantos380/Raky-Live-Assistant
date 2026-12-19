# Raky Live Assistant

Painel de transmissão para o TikTok LIVE Studio, integrado futuramente ao catálogo Raky Pets.

## O que já existe
- `index.html`: painel visual para adicionar como fonte de navegador no TikTok LIVE Studio.
- `app.py`: ponte local de teste entre o computador e o painel.
- `iniciar_windows.bat`: instalador/iniciador simples para Windows.
- Cartões de pets e alertas de presentes usando eventos simulados.

## Primeiro teste no Windows
1. Baixe o repositório pelo botão **Code → Download ZIP** no GitHub e extraia a pasta.
2. Instale o Python 3, se ainda não estiver instalado. Durante a instalação, marque **Add Python to PATH**.
3. Dê dois cliques em `iniciar_windows.bat`.
4. Deixe a janela preta aberta. Ela precisa continuar rodando.
5. No TikTok LIVE Studio, mantenha a fonte de navegador com o link publicado do painel. O painel e o programa precisam estar no mesmo computador.
6. Na janela preta, digite `pet` e pressione Enter. Depois teste `presente`.

Se o teste funcionar, o cartão do pet e o aviso de presente aparecerão no painel. Para encerrar, digite `sair`.

## Importante
Esta etapa usa eventos fictícios apenas para validar a comunicação local. **Ainda não lê comentários nem presentes reais do TikTok**, e ainda não consulta o Supabase/Raky Pets. Essa integração será feita nas próximas etapas.

A leitura de eventos do TikTok LIVE pode depender de biblioteca comunitária não oficial e pode mudar quando o TikTok alterar seu sistema.

## Segurança
Não publique senhas, tokens de sessão, chaves service-role ou credenciais privadas neste repositório. Credenciais privilegiadas nunca devem ficar no navegador.
