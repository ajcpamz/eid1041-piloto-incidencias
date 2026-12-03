# Evidencia de pruebas: docker

Servicio: `http://localhost:8080` | Fecha: 02-12-2026 19:08 | Modelo 1.0.0, umbral 0.4, sha256 0c5737cf1b36...

| Prueba obligatoria | Caso | Código esperado | Código obtenido | Resultado |
|---|---|---|---|---|
| Registro válido | Despacho urgente a Chiriquí, plazo 1 día | 200 | 200 | Cumple |
| Registro válido | Despacho estándar en Panamá, plazo 2 días | 200 | 200 | Cumple |
| Campo obligatorio ausente | Sin provincia | 422 | 422 | Cumple |
| Campo obligatorio ausente | Sin unidades ni prioridad | 422 | 422 | Cumple |
| Categoría desconocida | Provincia Darién (sin historia) | 200 | 200 | Cumple |
| Categoría desconocida | Producto Azúcar (sin historia) | 200 | 200 | Cumple |
| Categoría desconocida | Prioridad Express (lista cerrada) | 422 | 422 | Cumple |
| Tipo de dato incorrecto | unidades = "noventa" | 422 | 422 | Cumple |
| Tipo de dato incorrecto | fecha 03/12/2026 | 422 | 422 | Cumple |
| Fuera de rango | Descuento 105 % | 422 | 422 | Cumple |
| Fuera de rango | Plazo de 7 días | 422 | 422 | Cumple |
| Fuera de rango | 1 250 unidades (máximo de negocio 200) | 200 | 200 | Cumple |
| Fuera de rango | 40 km declarados para Chiriquí | 200 | 200 | Cumple |
| Fuera de rango | Llega dias_entrega (dato posterior) | 422 | 422 | Cumple |
| Lote diario | Tres despachos en una llamada | 200 | 200 | Cumple |
| Servicio no disponible | Llamada a http://localhost:8999 sin servicio | error de conexión | ConnectionError registrado | Cumple |

**16 de 16 casos cumplen.**

## Solicitudes y respuestas

### Registro válido: Despacho urgente a Chiriquí, plazo 1 día

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz", "unidades": 95, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1}
```
Respuesta (HTTP 200):
```json
{
  "id_despacho": "OP-0301",
  "estado": "puntuado",
  "prediccion": {
    "probabilidad": 0.9088,
    "umbral": 0.4,
    "riesgo": "alto",
    "intervenir": true
  },
  "recomendacion": "Riesgo alto: intervenir antes de despachar (confirmar la ventana de entrega con el cliente y revisar carga y ruta). La decisión final la toma la jefatura de logística (control C-15).",
  "alertas": [],
  "version_modelo": "1.0.0",
  "fecha_hora": "2026-12-02T19:08:40.230157-05:00"
}
```

### Registro válido: Despacho estándar en Panamá, plazo 2 días

Solicitud:
```json
{"id_despacho": "OP-0302", "fecha_despacho": "2026-12-03", "provincia": "Panamá", "producto": "Detergente", "unidades": 40, "descuento_pct": 0, "prioridad": "Estándar", "distancia_km": 20, "dias_comprometidos": 2}
```
Respuesta (HTTP 200):
```json
{
  "id_despacho": "OP-0302",
  "estado": "puntuado",
  "prediccion": {
    "probabilidad": 0.2335,
    "umbral": 0.4,
    "riesgo": "bajo",
    "intervenir": false
  },
  "recomendacion": "Riesgo bajo: despachar según lo planificado.",
  "alertas": [],
  "version_modelo": "1.0.0",
  "fecha_hora": "2026-12-02T19:08:40.255681-05:00"
}
```

### Campo obligatorio ausente: Sin provincia

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "producto": "Arroz", "unidades": 95, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1}
```
Respuesta (HTTP 422):
```json
{
  "estado": "rechazado",
  "errores": [
    {
      "campo": "provincia",
      "error": "Campo obligatorio ausente",
      "tipo": "missing",
      "valor_recibido": null
    }
  ]
}
```

### Campo obligatorio ausente: Sin unidades ni prioridad

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz", "descuento_pct": 10, "distancia_km": 440, "dias_comprometidos": 1}
```
Respuesta (HTTP 422):
```json
{
  "estado": "rechazado",
  "errores": [
    {
      "campo": "unidades",
      "error": "Campo obligatorio ausente",
      "tipo": "missing",
      "valor_recibido": null
    },
    {
      "campo": "prioridad",
      "error": "Campo obligatorio ausente",
      "tipo": "missing",
      "valor_recibido": null
    }
  ]
}
```

### Categoría desconocida: Provincia Darién (sin historia)

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Darién", "producto": "Arroz", "unidades": 95, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1}
```
Respuesta (HTTP 200):
```json
{
  "id_despacho": "OP-0301",
  "estado": "revision_manual",
  "prediccion": null,
  "recomendacion": "No se puntúa: la provincia no tiene historia en el modelo. Enviar a revisión manual de la jefatura de logística (control C-05).",
  "alertas": [
    "Provincia 'Darién' fuera de las 8 con historia."
  ],
  "version_modelo": "1.0.0",
  "fecha_hora": "2026-12-02T19:08:40.300384-05:00"
}
```

### Categoría desconocida: Producto Azúcar (sin historia)

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Azúcar", "unidades": 95, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1}
```
Respuesta (HTTP 200):
```json
{
  "id_despacho": "OP-0301",
  "estado": "puntuado_con_alertas",
  "prediccion": {
    "probabilidad": 0.9042,
    "umbral": 0.4,
    "riesgo": "alto",
    "intervenir": true
  },
  "recomendacion": "Riesgo alto: intervenir antes de despachar (confirmar la ventana de entrega con el cliente y revisar carga y ruta). La decisión final la toma la jefatura de logística (control C-15).",
  "alertas": [
    "Producto 'Azúcar' sin historia: el modelo no le asigna efecto propio."
  ],
  "version_modelo": "1.0.0",
  "fecha_hora": "2026-12-02T19:08:40.305255-05:00"
}
```

### Categoría desconocida: Prioridad Express (lista cerrada)

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz", "unidades": 95, "descuento_pct": 10, "prioridad": "Express", "distancia_km": 440, "dias_comprometidos": 1}
```
Respuesta (HTTP 422):
```json
{
  "estado": "rechazado",
  "errores": [
    {
      "campo": "prioridad",
      "error": "Valor fuera de la lista cerrada",
      "tipo": "literal_error",
      "valor_recibido": "Express"
    }
  ]
}
```

### Tipo de dato incorrecto: unidades = "noventa"

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz", "unidades": "noventa", "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1}
```
Respuesta (HTTP 422):
```json
{
  "estado": "rechazado",
  "errores": [
    {
      "campo": "unidades",
      "error": "Debe ser un número entero",
      "tipo": "int_parsing",
      "valor_recibido": "noventa"
    }
  ]
}
```

### Tipo de dato incorrecto: fecha 03/12/2026

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "03/12/2026", "provincia": "Chiriquí", "producto": "Arroz", "unidades": 95, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1}
```
Respuesta (HTTP 422):
```json
{
  "estado": "rechazado",
  "errores": [
    {
      "campo": "fecha_despacho",
      "error": "Fecha inválida, use AAAA-MM-DD",
      "tipo": "date_from_datetime_parsing",
      "valor_recibido": "03/12/2026"
    }
  ]
}
```

### Fuera de rango: Descuento 105 %

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz", "unidades": 95, "descuento_pct": 105, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1}
```
Respuesta (HTTP 422):
```json
{
  "estado": "rechazado",
  "errores": [
    {
      "campo": "descuento_pct",
      "error": "Valor por encima del máximo permitido",
      "tipo": "less_than_equal",
      "valor_recibido": 105
    }
  ]
}
```

### Fuera de rango: Plazo de 7 días

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz", "unidades": 95, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 7}
```
Respuesta (HTTP 422):
```json
{
  "estado": "rechazado",
  "errores": [
    {
      "campo": "dias_comprometidos",
      "error": "Valor por encima del máximo permitido",
      "tipo": "less_than_equal",
      "valor_recibido": 7
    }
  ]
}
```

### Fuera de rango: 1 250 unidades (máximo de negocio 200)

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz", "unidades": 1250, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1}
```
Respuesta (HTTP 200):
```json
{
  "id_despacho": "OP-0301",
  "estado": "puntuado_con_alertas",
  "prediccion": {
    "probabilidad": 0.8834,
    "umbral": 0.4,
    "riesgo": "alto",
    "intervenir": true
  },
  "recomendacion": "Riesgo alto: intervenir antes de despachar (confirmar la ventana de entrega con el cliente y revisar carga y ruta). La decisión final la toma la jefatura de logística (control C-15).",
  "alertas": [
    "Unidades 1250 superan el máximo de negocio (200): se tratan como dato faltante y se imputan (regla L6)."
  ],
  "version_modelo": "1.0.0",
  "fecha_hora": "2026-12-02T19:08:40.388709-05:00"
}
```

### Fuera de rango: 40 km declarados para Chiriquí

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz", "unidades": 95, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 40, "dias_comprometidos": 1}
```
Respuesta (HTTP 200):
```json
{
  "id_despacho": "OP-0301",
  "estado": "puntuado_con_alertas",
  "prediccion": {
    "probabilidad": 0.4901,
    "umbral": 0.4,
    "riesgo": "alto",
    "intervenir": true
  },
  "recomendacion": "Riesgo alto: intervenir antes de despachar (confirmar la ventana de entrega con el cliente y revisar carga y ruta). La decisión final la toma la jefatura de logística (control C-15).",
  "alertas": [
    "Distancia 40 km no coincide con Chiriquí (historia: 418 a 463 km). Verificar el destino."
  ],
  "version_modelo": "1.0.0",
  "fecha_hora": "2026-12-02T19:08:40.400641-05:00"
}
```

### Fuera de rango: Llega dias_entrega (dato posterior)

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz", "unidades": 95, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1, "dias_entrega": 3}
```
Respuesta (HTTP 422):
```json
{
  "estado": "rechazado",
  "errores": [
    {
      "campo": "dias_entrega",
      "error": "Campo no permitido por el contrato de datos (no puede entrar al modelo)",
      "tipo": "extra_forbidden",
      "valor_recibido": 3
    }
  ]
}
```

### Lote diario: Tres despachos en una llamada

Solicitud:
```json
{"despachos": [{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz", "unidades": 95, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1}, {"id_despacho": "OP-0302", "fecha_despacho": "2026-12-03", "provincia": "Panamá", "producto": "Detergente", "unidades": 40, "descuento_pct": 0, "prioridad": "Estándar", "distancia_km": 20, "dias_comprometidos": 2}, {"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Darién", "producto": "Arroz", "unidades": 95, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1}]}
```
Respuesta (HTTP 200):
```json
[
  {
    "id_despacho": "OP-0301",
    "estado": "puntuado",
    "prediccion": {
      "probabilidad": 0.9088,
      "umbral": 0.4,
      "riesgo": "alto",
      "intervenir": true
    },
    "recomendacion": "Riesgo alto: intervenir antes de despachar (confirmar la ventana de entrega con el cliente y revisar carga y ruta). La decisión final la toma la jefatura de logística (control C-15).",
    "alertas": [],
    "version_modelo": "1.0.0",
    "fecha_hora": "2026-12-02T19:08:40.417476-05:00"
  },
  {
    "id_despacho": "OP-0302",
    "estado": "puntuado",
    "prediccion": {
      "probabilidad": 0.2335,
      "umbral": 0.4,
      "riesgo": "bajo",
      "intervenir": false
    },
    "recomendacion": "Riesgo bajo: despachar según lo planificado.",
    "alertas": [],
    "version_modelo": "1.0.0",
    "fecha_hora": "2026-12-02T19:08:40.417476-05:00"
  },
  {
    "id_despacho": "OP-0301",
    "estado": "revision_manual",
    "prediccion": null,
    "recomendacion": "No se puntúa: la provincia no tiene historia en el modelo. Enviar a revisión manual de la jefatura de logística (control C-05).",
    "alertas": [
      "Provincia 'Darién' fuera de las 8 con historia."
    ],
    "version_modelo": "1.0.0",
    "fecha_hora": "2026-12-02T19:08:40.417476-05:00"
  }
]
```
