name websearch
description Busca informações na web e responde perguntas
triggers ["pesquisa", "pesquise", "busca", "google", "wikipedia", "informação", "sobre"]
tools ["google search", "wiki API"]
model default

### Quando ativado

- Usuário solicita informação, definição, dados gerais sobre um tema
- Perguntas generais que não exigem controle de sistema

### Como funciona

- Realiza busca na web usando API de busca
- Resumindo informações principais
- Responde em português de forma natural

### Exemplo

Usuário: "Lina, quem ganhou o premio noble de física?"
LINA: "O premio Nobel de física de 2023 foi concedido a Pierre Agostini, Ferenc Krausz e Anne L'Huillier..."

### Formato de resposta

Resposta curta e informativa, sem listas, adequada para síntese de fala.