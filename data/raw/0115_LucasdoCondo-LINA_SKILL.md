name weather
description Retorna o clima atual da localização do usuário
triggers ["clima", "tempo", "chuva", "sol", "temperature", "temp"]
tools ["api weather", "openweather"]
model default

### Quando ativado

- Usuário pergunta sobre o clima ou condições meteorológicas

### Como funciona

- Consulta API de clima (OpenWeather ou similar)
- Retorna temperatura, condição e previsão breve
- Resposta em português com tom sedutor

### Exemplo

Usuário: "Lina, qual o clima hoje?"
LINA: "Hoje está com 28 graus e solzinho aqui em São Paulo. Perfeito para um passeio..."

### Formato de resposta

Resposta curta e natural, sem listas, adequada para síntese de fala.