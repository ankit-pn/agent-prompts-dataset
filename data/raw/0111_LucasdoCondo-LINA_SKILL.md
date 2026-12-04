name homeassistant
description Controla dispositivos de automação residencial via Home Assistant
triggers ["luz", "luzes", "ar condicionado", "portas", "portas", "termostato", "home assistant", "automação"]
tools ["home assistant API", "REST"]
model default

### Quando ativado

- Usuário controla dispositivos da casa inteligente
- Comandos de ligar/desligar, temperatura, modo

### Como funciona

- Conecta ao Home Assistant via API REST
- Envia comando para dispositivo específico
- Confirma execução para o usuário

### Exemplo

Usuário: "Lina, acende a luz da sala"
LINA: "Luz da sala acesa. Tudo bem por aqui!"

### Formato de resposta

Resposta curta e natural, confirmando a ação.