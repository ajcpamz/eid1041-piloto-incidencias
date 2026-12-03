# Evidencia de pruebas: docker_v11

Servicio: `http://localhost:8080` | Versión 1.1.0 | Fecha: 03-12-2026 12:31 | Modelo 1.0.0, umbral 0.4, sha256 0c5737cf1b36...

| Prueba obligatoria | Caso | Código esperado | Código obtenido | Resultado |
|---|---|---|---|---|
| Registro válido | Despacho urgente a Chiriquí, plazo 1 día (despacho) | 200 | 200 | Cumple |
| Registro válido | Despacho estándar en Panamá, plazo 2 días (despacho) | 200 | 200 | Cumple |
| Campo obligatorio ausente | Sin provincia (despacho) | 422 | 422 | Cumple |
| Campo obligatorio ausente | Sin unidades ni prioridad (despacho) | 422 | 422 | Cumple |
| Categoría desconocida | Provincia Darién (sin historia) (despacho) | 200 | 200 | Cumple |
| Categoría desconocida | Producto Azúcar (sin historia) (despacho) | 200 | 200 | Cumple |
| Categoría desconocida | Prioridad Express (lista cerrada) (despacho) | 422 | 422 | Cumple |
| Tipo de dato incorrecto | unidades = "noventa" (despacho) | 422 | 422 | Cumple |
| Tipo de dato incorrecto | fecha 03/12/2026 (despacho) | 422 | 422 | Cumple |
| Fuera de rango | Descuento 105 % (despacho) | 422 | 422 | Cumple |
| Fuera de rango | Plazo de 7 días (despacho) | 422 | 422 | Cumple |
| Fuera de rango | 1 250 unidades (máximo de negocio 200) (despacho) | 200 | 200 | Cumple |
| Fuera de rango | 40 km declarados para Chiriquí (despacho) | 200 | 200 | Cumple |
| Fuera de rango | Llega dias_entrega (dato posterior) (despacho) | 422 | 422 | Cumple |
| Lote diario | Tres despachos en una llamada (despacho) | 200 | 200 | Cumple |
| C1 Clave de API | Predecir sin clave (sin clave) | 401 | 401 | Cumple |
| C1 Clave de API | Predecir con clave inventada (inventada) | 401 | 401 | Cumple |
| C6 Matriz de accesos | Auditoría intenta puntuar (auditoria) | 403 | 403 | Cumple |
| C6 Matriz de accesos | Despacho intenta decidir (despacho) | 403 | 403 | Cumple |
| C6 Matriz de accesos | Despacho intenta ver /modelo (despacho) | 403 | 403 | Cumple |
| C4 Decisión humana | Jefatura decide sin motivo (jefatura) | 422 | 422 | Cumple |
| C4 Decisión humana | Jefatura registra la decisión sobre OP-0301 (jefatura) | 201 | 201 | Cumple |
| C4 Decisión humana | Segunda decisión sobre el mismo caso (jefatura) | 409 | 409 | Cumple |
| C4 Decisión humana | Jefatura consulta pendientes (jefatura) | 200 | 200 | Cumple |
| C2 Registros | Auditoría verifica la cadena de huellas (auditoria) | 200 | 200 | Cumple |
| C6 Matriz de accesos | Auditoría consulta /modelo (auditoria) | 200 | 200 | Cumple |
| Servicio no disponible | Llamada a http://localhost:8999 sin servicio | error de conexión | ConnectionError registrado | Cumple |

**27 de 27 casos cumplen.**

## Solicitudes y respuestas

### Registro válido: Despacho urgente a Chiriquí, plazo 1 día

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz", "unidades": 95, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1}
```
Respuesta (HTTP 200):
```json
{
  "id_prediccion": "1d02cfe2c85d4096",
  "id_despacho": "OP-0301",
  "estado": "puntuado",
  "prediccion": {
    "probabilidad": 0.9088,
    "umbral": 0.4,
    "riesgo": "alto",
    "intervenir": true
  },
  "recomendacion": "Riesgo alto: se sugiere intervenir antes de despachar (confirmar la ventana de entrega con el cliente y revisar carga y ruta). No se actúa sin la decisión registrada de la jefatura de logística (K-17).",
  "requiere_decision": true,
  "alertas": [],
  "version_modelo": "1.0.0",
  "fecha_hora": "2026-12-03T12:30:52.383841-05:00"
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
  "id_prediccion": "02c3e8e85d244b06",
  "id_despacho": "OP-0302",
  "estado": "puntuado",
  "prediccion": {
    "probabilidad": 0.2335,
    "umbral": 0.4,
    "riesgo": "bajo",
    "intervenir": false
  },
  "recomendacion": "Riesgo bajo: despachar según lo planificado.",
  "requiere_decision": false,
  "alertas": [],
  "version_modelo": "1.0.0",
  "fecha_hora": "2026-12-03T12:30:54.459861-05:00"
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
  "id_prediccion": "bd47b5d576674014",
  "id_despacho": "OP-0301",
  "estado": "revision_manual",
  "prediccion": null,
  "recomendacion": "No se puntúa: la provincia no tiene historia en el modelo. Enviar a revisión manual de la jefatura de logística (control C-05).",
  "requiere_decision": true,
  "alertas": [
    "Provincia 'Darién' fuera de las 8 con historia."
  ],
  "version_modelo": "1.0.0",
  "fecha_hora": "2026-12-03T12:31:00.627019-05:00"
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
  "id_prediccion": "d2137647eca94e4f",
  "id_despacho": "OP-0301",
  "estado": "puntuado_con_alertas",
  "prediccion": {
    "probabilidad": 0.9042,
    "umbral": 0.4,
    "riesgo": "alto",
    "intervenir": true
  },
  "recomendacion": "Riesgo alto: se sugiere intervenir antes de despachar (confirmar la ventana de entrega con el cliente y revisar carga y ruta). No se actúa sin la decisión registrada de la jefatura de logística (K-17).",
  "requiere_decision": true,
  "alertas": [
    "Producto 'Azúcar' sin historia: el modelo no le asigna efecto propio."
  ],
  "version_modelo": "1.0.0",
  "fecha_hora": "2026-12-03T12:31:02.704323-05:00"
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
  "id_prediccion": "b29e8a2b3ee24e78",
  "id_despacho": "OP-0301",
  "estado": "puntuado_con_alertas",
  "prediccion": {
    "probabilidad": 0.8834,
    "umbral": 0.4,
    "riesgo": "alto",
    "intervenir": true
  },
  "recomendacion": "Riesgo alto: se sugiere intervenir antes de despachar (confirmar la ventana de entrega con el cliente y revisar carga y ruta). No se actúa sin la decisión registrada de la jefatura de logística (K-17).",
  "requiere_decision": true,
  "alertas": [
    "Unidades 1250 superan el máximo de negocio (200): se tratan como dato faltante y se imputan (regla L6)."
  ],
  "version_modelo": "1.0.0",
  "fecha_hora": "2026-12-03T12:31:15.115125-05:00"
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
  "id_prediccion": "3fdaa1ba4eed4c58",
  "id_despacho": "OP-0301",
  "estado": "puntuado_con_alertas",
  "prediccion": {
    "probabilidad": 0.4901,
    "umbral": 0.4,
    "riesgo": "alto",
    "intervenir": true
  },
  "recomendacion": "Riesgo alto: se sugiere intervenir antes de despachar (confirmar la ventana de entrega con el cliente y revisar carga y ruta). No se actúa sin la decisión registrada de la jefatura de logística (K-17).",
  "requiere_decision": true,
  "alertas": [
    "Distancia 40 km no coincide con Chiriquí (historia: 418 a 463 km). Verificar el destino."
  ],
  "version_modelo": "1.0.0",
  "fecha_hora": "2026-12-03T12:31:17.193473-05:00"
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
    "id_prediccion": "41534d5fafc143e3",
    "id_despacho": "OP-0301",
    "estado": "puntuado",
    "prediccion": {
      "probabilidad": 0.9088,
      "umbral": 0.4,
      "riesgo": "alto",
      "intervenir": true
    },
    "recomendacion": "Riesgo alto: se sugiere intervenir antes de despachar (confirmar la ventana de entrega con el cliente y revisar carga y ruta). No se actúa sin la decisión registrada de la jefatura de logística (K-17).",
    "requiere_decision": true,
    "alertas": [],
    "version_modelo": "1.0.0",
    "fecha_hora": "2026-12-03T12:31:21.310963-05:00"
  },
  {
    "id_prediccion": "27e05a9a53ba40d4",
    "id_despacho": "OP-0302",
    "estado": "puntuado",
    "prediccion": {
      "probabilidad": 0.2335,
      "umbral": 0.4,
      "riesgo": "bajo",
      "intervenir": false
    },
    "recomendacion": "Riesgo bajo: despachar según lo planificado.",
    "requiere_decision": false,
    "alertas": [],
    "version_modelo": "1.0.0",
    "fecha_hora": "2026-12-03T12:31:21.310963-05:00"
  },
  {
    "id_prediccion": "d5a0404e70e24eb6",
    "id_despacho": "OP-0301",
    "estado": "revision_manual",
    "prediccion": null,
    "recomendacion": "No se puntúa: la provincia no tiene historia en el modelo. Enviar a revisión manual de la jefatura de logística (control C-05).",
    "requiere_decision": true,
    "alertas": [
      "Provincia 'Darién' fuera de las 8 con historia."
    ],
    "version_modelo": "1.0.0",
    "fecha_hora": "2026-12-03T12:31:21.310963-05:00"
  }
]
```

### C1 Clave de API: Predecir sin clave

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz", "unidades": 95, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1}
```
Respuesta (HTTP 401):
```json
{
  "detail": "Falta la clave de API o no es válida (cabecera X-API-Key)"
}
```

### C1 Clave de API: Predecir con clave inventada

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz", "unidades": 95, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1}
```
Respuesta (HTTP 401):
```json
{
  "detail": "Falta la clave de API o no es válida (cabecera X-API-Key)"
}
```

### C6 Matriz de accesos: Auditoría intenta puntuar

Solicitud:
```json
{"id_despacho": "OP-0301", "fecha_despacho": "2026-12-03", "provincia": "Chiriquí", "producto": "Arroz", "unidades": 95, "descuento_pct": 10, "prioridad": "Urgente", "distancia_km": 440, "dias_comprometidos": 1}
```
Respuesta (HTTP 403):
```json
{
  "detail": "El rol 'auditoria' no tiene el permiso 'predecir' según la matriz de accesos"
}
```

### C6 Matriz de accesos: Despacho intenta decidir

Solicitud:
```json
{"id_despacho": "OP-0301", "decision": "intervenir", "motivo": "Cliente confirma ventana de 8 a 10; se adelanta la salida"}
```
Respuesta (HTTP 403):
```json
{
  "detail": "El rol 'despacho' no tiene el permiso 'decidir' según la matriz de accesos"
}
```

### C6 Matriz de accesos: Despacho intenta ver /modelo

Solicitud:
```json
(sin cuerpo)
```
Respuesta (HTTP 403):
```json
{
  "detail": "El rol 'despacho' no tiene el permiso 'ver_modelo' según la matriz de accesos"
}
```

### C4 Decisión humana: Jefatura decide sin motivo

Solicitud:
```json
{"id_despacho": "OP-0301", "decision": "intervenir", "motivo": "ok"}
```
Respuesta (HTTP 422):
```json
{
  "estado": "rechazado",
  "errores": [
    {
      "campo": "motivo",
      "error": "Texto demasiado corto",
      "tipo": "string_too_short",
      "valor_recibido": "ok"
    }
  ]
}
```

### C4 Decisión humana: Jefatura registra la decisión sobre OP-0301

Solicitud:
```json
{"id_despacho": "OP-0301", "decision": "intervenir", "motivo": "Cliente confirma ventana de 8 a 10; se adelanta la salida"}
```
Respuesta (HTTP 201):
```json
{
  "estado": "registrada",
  "id_prediccion": "d5a0404e70e24eb6",
  "decision": "intervenir",
  "decidido_por": "jefatura.demo",
  "fecha_hora": "2026-12-03 12:31:35.704197-05:00"
}
```

### C4 Decisión humana: Segunda decisión sobre el mismo caso

Solicitud:
```json
{"id_despacho": "OP-0301", "decision": "intervenir", "motivo": "Cliente confirma ventana de 8 a 10; se adelanta la salida"}
```
Respuesta (HTTP 409):
```json
{
  "estado": "rechazado",
  "detalle": "Ese caso ya tiene una decisión registrada y los registros no se modifican. Una corrección se pide a gobernanza y queda como incidente."
}
```

### C4 Decisión humana: Jefatura consulta pendientes

Solicitud:
```json
(sin cuerpo)
```
Respuesta (HTTP 200):
```json
{
  "casos_que_requieren_decision": 7,
  "con_decision": 1,
  "porcentaje_con_decision": 14.3,
  "pendientes": [
    {
      "id_prediccion": "1d02cfe2c85d4096",
      "fecha_hora": "2026-12-03 12:30:52.383841-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "puntuado",
      "probabilidad": 0.9088,
      "requiere_decision": true
    },
    {
      "id_prediccion": "bd47b5d576674014",
      "fecha_hora": "2026-12-03 12:31:00.627019-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "d2137647eca94e4f",
      "fecha_hora": "2026-12-03 12:31:02.704323-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.9042,
      "requiere_decision": true
    },
    {
      "id_prediccion": "b29e8a2b3ee24e78",
      "fecha_hora": "2026-12-03 12:31:15.115125-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.8834,
      "requiere_decision": true
    },
    {
      "id_prediccion": "3fdaa1ba4eed4c58",
      "fecha_hora": "2026-12-03 12:31:17.193473-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4901,
      "requiere_decision": true
    },
    {
      "id_prediccion": "41534d5fafc143e3",
      "fecha_hora": "2026-12-03 12:31:21.310963-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "puntuado",
      "probabilidad": 0.9088,
      "requiere_decision": true
    }
  ]
}
```

### C2 Registros: Auditoría verifica la cadena de huellas

Solicitud:
```json
(sin cuerpo)
```
Respuesta (HTTP 200):
```json
{
  "integros": true,
  "archivos": [
    {
      "archivo": "predicciones.jsonl",
      "lineas": 9,
      "integro": true,
      "ultima_huella": "87c4f737232d544fa190d4359c2e14e2567ab4c65442c71b602f7d48acf3e2be"
    },
    {
      "archivo": "decisiones.jsonl",
      "lineas": 1,
      "integro": true,
      "ultima_huella": "bd8fa3eb25830a83335fed0fb7c3b88acda8c2a5309c59f16a62c52de573dfe7"
    },
    {
      "archivo": "fallos.jsonl",
      "lineas": 9,
      "integro": true,
      "ultima_huella": "df857408ea253a9b8b599c03d0416a680fc8fa60e0082ed60e668ea7f534f04b"
    },
    {
      "archivo": "accesos.jsonl",
      "lineas": 25,
      "integro": true,
      "ultima_huella": "44c0f3bbbd3e698937387f738a9329e139a0f41ada406c3fb11fadb3ec015541"
    }
  ]
}
```

### C6 Matriz de accesos: Auditoría consulta /modelo

Solicitud:
```json
(sin cuerpo)
```
Respuesta (HTTP 200):
```json
{
  "version_modelo": "1.0.0",
  "modelo": "Regresión logística (C = 0.03, class_weight balanced) con día de la semana",
  "umbral": 0.4,
  "sha256": "0c5737cf1b361740b4a354a14a1f8c856ad0f38b0cf6442d0ef49d8bcaed9963",
  "entrenado_con": {
    "desde": "2026-01-05",
    "hasta": "2026-03-29",
    "despachos": 252,
    "incidencias": 67
  },
  "prueba": {
    "desde": "2026-03-30",
    "hasta": "2026-04-13",
    "despachos": 45,
    "incidencias": 8,
    "umbral_0.50": {
      "umbral": 0.5,
      "exactitud": 0.7556,
      "precision": 0.4,
      "recall": 0.75,
      "f1": 0.5217,
      "balanced_accuracy": 0.7534,
      "auc_roc": 0.7973,
      "VP": 6,
      "FP": 9,
      "FN": 2,
      "VN": 28,
      "costo_por_despacho": 11.33
    },
    "umbral_0.40": {
      "umbral": 0.4,
      "exactitud": 0.6,
      "precision": 0.3077,
      "recall": 1.0,
      "f1": 0.4706,
      "balanced_accuracy": 0.7568,
      "auc_roc": 0.7973,
      "VP": 8,
      "FP": 18,
      "FN": 0,
      "VN": 19,
      "costo_por_despacho": 10.4
    }
  },
  "variables_entrada": [
    "fecha_despacho",
    "provincia",
    "producto",
    "unidades",
    "descuento_pct",
    "prioridad",
    "distancia_km",
    "dias_comprometidos"
  ],
  "dominio": {
    "provincias": [
      "Bocas del Toro",
      "Chiriquí",
      "Coclé",
      "Colón",
      "Los Santos",
      "Panamá",
      "Panamá Oeste",
      "Veraguas"
    ],
    "productos": [
      "Aceite vegetal",
      "Arroz",
      "Bolsas para basura",
      "Detergente",
      "Jabón líquido",
      "Papel toalla"
    ],
    "prioridades": [
      "Estándar",
      "Urgente"
    ],
    "distancia_por_provincia": {
      "Bocas del Toro": [
        590.0,
        634.0
      ],
      "Chiriquí": [
        418.0,
        463.0
      ],
      "Coclé": [
        112.0,
        157.0
      ],
      "Colón": [
        58.0,
        102.0
      ],
      "Los Santos": [
        289.0,
        326.0
      ],
      "Panamá": [
        6.0,
        48.0
      ],
      "Panamá Oeste": [
        32.0,
        76.0
      ],
      "Veraguas": [
        228.0,
        273.0
      ]
    }
  },
  "versiones": {
    "python": "3.12.15",
    "pandas": "3.0.3",
    "numpy": "2.4.6",
    "scikit-learn": "1.9.0"
  }
}
```
