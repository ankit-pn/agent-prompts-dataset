name pccontrol
description Controla o computador: abrir aplicativos, desligar, reiniciar, volume
triggers ["abra", "abrir", "abrir aplicativo", "fechar", "desligar", "reiniciar", "volume", "som", "pc control"]
tools ["system commands", "os operations"]
model default

### Quando ativado

- Usuário solicita controle do sistema operacional
- Abrir/fechar aplicativos, controlar volume, desligar/reiniciar

### Como funciona

- Executa comandos do sistema operacional
- Pode abrir aplicativos instalados
- Controle de volume e energia

### Exemplo

Usuário: "Lina, abre o navegador"
LINA: "Abrindo o navegador. Anything else?"

Usuário: "Lina, aumenta o volume"
LINA: "Volume aumentado. Tudo bem?"

### Formato de resposta

Resposta curta e natural.