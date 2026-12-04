name time
description Retorna a hora atual formatada em português
triggers ["horas", "que horas", "hora", "agora", "time"]
tools ["date", "python3"]
model default

### Quando ativado

- Usuário pergunta pela hora ou expressões relacionadas ao tempo

### Como funciona

- Obtém a hora atual do sistema
- Formata em formato brasileiro (HH:MM)
- Responde com a hora atual de forma natural

### Exemplo

Usuário: "Lina, que horas são?"
LINA: "São 14 e 30 minutos."

### Formato de resposta

Resposta curta e natural, sem listas, adequada para síntese de fala.