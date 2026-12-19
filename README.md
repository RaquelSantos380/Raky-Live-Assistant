# Raky Live Assistant

Painel de transmissão para o TikTok LIVE Studio, integrado ao catálogo Raky Pets.

## Módulos planejados
- Cartões de pets e preços consultados do catálogo Raky Pets.
- Fila de exibição com 8 segundos por cartão e cooldown independente de 15 segundos por pet.
- Reconhecimento de presentes por valor em moedas, com pontuação acumulada por pessoa.
- Alertas automáticos da loja e respostas visuais a perguntas frequentes.
- Controles de pausa, retomada e limpeza da fila.

## Arquitetura
- `index.html`: overlay web adicionado ao LIVE Studio como fonte de link.
- Aplicação local: conecta-se ao chat da LIVE e envia eventos ao overlay.
- Catálogo: consulta segura ao Supabase da Raky Pets; credenciais privilegiadas nunca ficam no navegador nem neste repositório.

## Desenvolvimento
A primeira versão será testada com eventos simulados antes de conectar à LIVE real. A leitura do TikTok LIVE poderá depender de uma biblioteca comunitária não oficial e de mudanças do próprio TikTok.

## Segurança
Não publique senhas, tokens de sessão, chaves service-role ou credenciais privadas neste repositório.
