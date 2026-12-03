# Evidencia de pruebas: docker_v12

Servicio: `http://127.0.0.1:8080` | Versión 1.2.0 | Fecha: 03-12-2026 14:49 | Modelo 1.0.0, umbral 0.4, sha256 0c5737cf1b36...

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
| Servicio no disponible | Llamada a http://127.0.0.1:8999 sin servicio | error de conexión | ConnectionError registrado | Cumple |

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
  "id_prediccion": "c6a990fa639642d3",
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
  "fecha_hora": "2026-12-03T14:49:40.528090-05:00",
  "errores": null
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
  "id_prediccion": "f024b6226f824969",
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
  "fecha_hora": "2026-12-03T14:49:40.559777-05:00",
  "errores": null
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
  "id_prediccion": "ba4f05986a794124",
  "id_despacho": "OP-0301",
  "estado": "revision_manual",
  "prediccion": null,
  "recomendacion": "No se puntúa: la provincia no tiene historia en el modelo. Enviar a revisión manual de la jefatura de logística (control C-05).",
  "requiere_decision": true,
  "alertas": [
    "Provincia 'Darién' fuera de las 8 con historia."
  ],
  "version_modelo": "1.0.0",
  "fecha_hora": "2026-12-03T14:49:40.597439-05:00",
  "errores": null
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
  "id_prediccion": "461c02e018e24d7c",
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
  "fecha_hora": "2026-12-03T14:49:40.601779-05:00",
  "errores": null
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
  "id_prediccion": "2a1b01bc6a9f40f9",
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
  "fecha_hora": "2026-12-03T14:49:40.658377-05:00",
  "errores": null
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
  "id_prediccion": "a24264d8f2ef4510",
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
  "fecha_hora": "2026-12-03T14:49:40.690554-05:00",
  "errores": null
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
{
  "resumen": {
    "recibidos": 3,
    "puntuados": 2,
    "revision_manual": 1,
    "rechazados": 0,
    "riesgo_alto": 1,
    "avisos": [],
    "publicar_lista": true
  },
  "resultados": [
    {
      "id_prediccion": "d64b7fc7dbc143da",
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
      "fecha_hora": "2026-12-03T14:49:40.721538-05:00",
      "errores": null
    },
    {
      "id_prediccion": "2aefaf7159a3472a",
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
      "fecha_hora": "2026-12-03T14:49:40.721538-05:00",
      "errores": null
    },
    {
      "id_prediccion": "35f4812160534532",
      "id_despacho": "OP-0301",
      "estado": "revision_manual",
      "prediccion": null,
      "recomendacion": "No se puntúa: la provincia no tiene historia en el modelo. Enviar a revisión manual de la jefatura de logística (control C-05).",
      "requiere_decision": true,
      "alertas": [
        "Provincia 'Darién' fuera de las 8 con historia."
      ],
      "version_modelo": "1.0.0",
      "fecha_hora": "2026-12-03T14:49:40.721538-05:00",
      "errores": null
    }
  ]
}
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
  "id_prediccion": "35f4812160534532",
  "decision": "intervenir",
  "decidido_por": "jefatura.demo",
  "fecha_hora": "2026-12-03 14:49:40.780916-05:00"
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
  "casos_que_requieren_decision": 221,
  "con_decision": 4,
  "porcentaje_con_decision": 1.8,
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
    },
    {
      "id_prediccion": "6768ab2853a04f2e",
      "fecha_hora": "2026-12-03 14:48:45.583511-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "puntuado",
      "probabilidad": 0.9088,
      "requiere_decision": true
    },
    {
      "id_prediccion": "9d9b70f751b74808",
      "fecha_hora": "2026-12-03 14:48:45.682071-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "03edbb58f5fe4585",
      "fecha_hora": "2026-12-03 14:48:45.688641-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.9042,
      "requiere_decision": true
    },
    {
      "id_prediccion": "015ebbb197324b79",
      "fecha_hora": "2026-12-03 14:48:45.775478-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.8834,
      "requiere_decision": true
    },
    {
      "id_prediccion": "d40a448f7e324111",
      "fecha_hora": "2026-12-03 14:48:45.792822-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4901,
      "requiere_decision": true
    },
    {
      "id_prediccion": "5220a62c178c41c4",
      "fecha_hora": "2026-12-03 14:48:45.817543-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "puntuado",
      "probabilidad": 0.9088,
      "requiere_decision": true
    },
    {
      "id_prediccion": "ac3289d92e0e443e",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "bea50b94a4c1710c",
      "estado": "puntuado",
      "probabilidad": 0.4152,
      "requiere_decision": true
    },
    {
      "id_prediccion": "3e7cf78c29bb4495",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "ba8dc04d64fb540e",
      "estado": "puntuado",
      "probabilidad": 0.5208,
      "requiere_decision": true
    },
    {
      "id_prediccion": "8e603b2aef1642a0",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "2ad9f85ec41c2553",
      "estado": "puntuado",
      "probabilidad": 0.4824,
      "requiere_decision": true
    },
    {
      "id_prediccion": "cbc032399c394b32",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "465f7feb545eca30",
      "estado": "puntuado",
      "probabilidad": 0.5392,
      "requiere_decision": true
    },
    {
      "id_prediccion": "31175af8254a429e",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "a133ff1a271b8772",
      "estado": "puntuado",
      "probabilidad": 0.5312,
      "requiere_decision": true
    },
    {
      "id_prediccion": "719de6c089a94a09",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "4fe1f8ca6dc34dda",
      "estado": "puntuado",
      "probabilidad": 0.5975,
      "requiere_decision": true
    },
    {
      "id_prediccion": "6caa940437224991",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "29105740c29658a8",
      "estado": "puntuado",
      "probabilidad": 0.4854,
      "requiere_decision": true
    },
    {
      "id_prediccion": "8ff1ba8460bb4d94",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "43e72c023dd60178",
      "estado": "puntuado",
      "probabilidad": 0.5914,
      "requiere_decision": true
    },
    {
      "id_prediccion": "b3a6e104dc234bc3",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "684c7f9858d6fb7a",
      "estado": "puntuado",
      "probabilidad": 0.5901,
      "requiere_decision": true
    },
    {
      "id_prediccion": "9838e440b0cd423b",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "11302ac2a9d21e9c",
      "estado": "puntuado",
      "probabilidad": 0.7143,
      "requiere_decision": true
    },
    {
      "id_prediccion": "bdbd21b3e08e4074",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "368b3eb6b0bba2a1",
      "estado": "puntuado",
      "probabilidad": 0.4437,
      "requiere_decision": true
    },
    {
      "id_prediccion": "7930043c2df54afb",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "6c165c2350d2ddf5",
      "estado": "puntuado",
      "probabilidad": 0.6347,
      "requiere_decision": true
    },
    {
      "id_prediccion": "52e14a6032e8467f",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "8a8e59646369e3e2",
      "estado": "puntuado",
      "probabilidad": 0.4041,
      "requiere_decision": true
    },
    {
      "id_prediccion": "4ca3fa257df04495",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "91214eb394d89d71",
      "estado": "puntuado",
      "probabilidad": 0.5569,
      "requiere_decision": true
    },
    {
      "id_prediccion": "df8b56312cad46b0",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "ea596daefbe7b579",
      "estado": "puntuado",
      "probabilidad": 0.4612,
      "requiere_decision": true
    },
    {
      "id_prediccion": "51c563f1c15a4f18",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "f9116a7030a55e0f",
      "estado": "puntuado",
      "probabilidad": 0.7504,
      "requiere_decision": true
    },
    {
      "id_prediccion": "956a5eccb02e4cee",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "3fa551daf72d7607",
      "estado": "puntuado",
      "probabilidad": 0.4319,
      "requiere_decision": true
    },
    {
      "id_prediccion": "4da8e77d0dbc4218",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "25cf58c4c3b98a11",
      "estado": "puntuado",
      "probabilidad": 0.4362,
      "requiere_decision": true
    },
    {
      "id_prediccion": "dc2c1b881afe41f1",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "eef36ee1def77167",
      "estado": "puntuado",
      "probabilidad": 0.5119,
      "requiere_decision": true
    },
    {
      "id_prediccion": "72ff26ce46d24cc1",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "3cf2ed277f4f3065",
      "estado": "puntuado",
      "probabilidad": 0.4686,
      "requiere_decision": true
    },
    {
      "id_prediccion": "e9ec810f78e14279",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "429c06e3a7885902",
      "estado": "puntuado",
      "probabilidad": 0.5679,
      "requiere_decision": true
    },
    {
      "id_prediccion": "63820d7cc45649b3",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "6780d56af1c67e2e",
      "estado": "puntuado",
      "probabilidad": 0.5464,
      "requiere_decision": true
    },
    {
      "id_prediccion": "00faab4e7bcf496d",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "ffeb9406ee29dcae",
      "estado": "puntuado",
      "probabilidad": 0.452,
      "requiere_decision": true
    },
    {
      "id_prediccion": "dc67fd77dd91455d",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "3787f45cd74b1f1a",
      "estado": "puntuado",
      "probabilidad": 0.4698,
      "requiere_decision": true
    },
    {
      "id_prediccion": "86e627ab62cc4b0f",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "58ae3917511bdcac",
      "estado": "puntuado",
      "probabilidad": 0.7179,
      "requiere_decision": true
    },
    {
      "id_prediccion": "472e759249b04aaf",
      "fecha_hora": "2026-12-03 14:48:55.847957-05:00",
      "id_seudonimo": "1746069f03e625ec",
      "estado": "puntuado",
      "probabilidad": 0.5733,
      "requiere_decision": true
    },
    {
      "id_prediccion": "98e693cd5872432e",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "bea50b94a4c1710c",
      "estado": "puntuado",
      "probabilidad": 0.4152,
      "requiere_decision": true
    },
    {
      "id_prediccion": "563e970d021d460d",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "ba8dc04d64fb540e",
      "estado": "puntuado",
      "probabilidad": 0.5208,
      "requiere_decision": true
    },
    {
      "id_prediccion": "11637a8dd8ca4a7b",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "2ad9f85ec41c2553",
      "estado": "puntuado",
      "probabilidad": 0.4824,
      "requiere_decision": true
    },
    {
      "id_prediccion": "81645dddf8964892",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "a133ff1a271b8772",
      "estado": "puntuado",
      "probabilidad": 0.5312,
      "requiere_decision": true
    },
    {
      "id_prediccion": "36289b1e26c04d5c",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "4fe1f8ca6dc34dda",
      "estado": "puntuado",
      "probabilidad": 0.5975,
      "requiere_decision": true
    },
    {
      "id_prediccion": "d655d0398bb14fe7",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "29105740c29658a8",
      "estado": "puntuado",
      "probabilidad": 0.4854,
      "requiere_decision": true
    },
    {
      "id_prediccion": "f3af223c513048a4",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "43e72c023dd60178",
      "estado": "puntuado",
      "probabilidad": 0.5914,
      "requiere_decision": true
    },
    {
      "id_prediccion": "b1478261c1d34368",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "684c7f9858d6fb7a",
      "estado": "puntuado",
      "probabilidad": 0.5901,
      "requiere_decision": true
    },
    {
      "id_prediccion": "b024857cfce04d6c",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "11302ac2a9d21e9c",
      "estado": "puntuado",
      "probabilidad": 0.7143,
      "requiere_decision": true
    },
    {
      "id_prediccion": "95b65c32c5bc47db",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "368b3eb6b0bba2a1",
      "estado": "puntuado",
      "probabilidad": 0.4437,
      "requiere_decision": true
    },
    {
      "id_prediccion": "c54213dc77824302",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "6c165c2350d2ddf5",
      "estado": "puntuado",
      "probabilidad": 0.6347,
      "requiere_decision": true
    },
    {
      "id_prediccion": "8c81190335654ed6",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "8a8e59646369e3e2",
      "estado": "puntuado",
      "probabilidad": 0.4041,
      "requiere_decision": true
    },
    {
      "id_prediccion": "2471e75035084fcc",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "91214eb394d89d71",
      "estado": "puntuado",
      "probabilidad": 0.5569,
      "requiere_decision": true
    },
    {
      "id_prediccion": "86f75344edf54c9d",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "ea596daefbe7b579",
      "estado": "puntuado",
      "probabilidad": 0.4612,
      "requiere_decision": true
    },
    {
      "id_prediccion": "2b0dfe8ab30c4718",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "f9116a7030a55e0f",
      "estado": "puntuado",
      "probabilidad": 0.7504,
      "requiere_decision": true
    },
    {
      "id_prediccion": "7409512e7ea14108",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "3fa551daf72d7607",
      "estado": "puntuado",
      "probabilidad": 0.4319,
      "requiere_decision": true
    },
    {
      "id_prediccion": "d7260dcd38b848ef",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "25cf58c4c3b98a11",
      "estado": "puntuado",
      "probabilidad": 0.4362,
      "requiere_decision": true
    },
    {
      "id_prediccion": "3c5cd512c6bd4ce5",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "eef36ee1def77167",
      "estado": "puntuado",
      "probabilidad": 0.5119,
      "requiere_decision": true
    },
    {
      "id_prediccion": "76b92bcdef2a4b37",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "3cf2ed277f4f3065",
      "estado": "puntuado",
      "probabilidad": 0.4686,
      "requiere_decision": true
    },
    {
      "id_prediccion": "cc6609f309fa4163",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "429c06e3a7885902",
      "estado": "puntuado",
      "probabilidad": 0.5679,
      "requiere_decision": true
    },
    {
      "id_prediccion": "42ce9954019141ce",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "6780d56af1c67e2e",
      "estado": "puntuado",
      "probabilidad": 0.5464,
      "requiere_decision": true
    },
    {
      "id_prediccion": "08648ae127c146b3",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "ffeb9406ee29dcae",
      "estado": "puntuado",
      "probabilidad": 0.452,
      "requiere_decision": true
    },
    {
      "id_prediccion": "eb25dc7487af45b8",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "3787f45cd74b1f1a",
      "estado": "puntuado",
      "probabilidad": 0.4698,
      "requiere_decision": true
    },
    {
      "id_prediccion": "8641526e5352438b",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "58ae3917511bdcac",
      "estado": "puntuado",
      "probabilidad": 0.7179,
      "requiere_decision": true
    },
    {
      "id_prediccion": "9d5e3adcfe0548d0",
      "fecha_hora": "2026-12-03 14:48:55.901290-05:00",
      "id_seudonimo": "1746069f03e625ec",
      "estado": "puntuado",
      "probabilidad": 0.5733,
      "requiere_decision": true
    },
    {
      "id_prediccion": "d90876750bef4989",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "bea50b94a4c1710c",
      "estado": "puntuado",
      "probabilidad": 0.4051,
      "requiere_decision": true
    },
    {
      "id_prediccion": "5ee1484cc3444dfb",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "ba8dc04d64fb540e",
      "estado": "puntuado",
      "probabilidad": 0.5099,
      "requiere_decision": true
    },
    {
      "id_prediccion": "3ba092423ff94e0b",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "2ad9f85ec41c2553",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4028,
      "requiere_decision": true
    },
    {
      "id_prediccion": "c9a5606403e7496c",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "465f7feb545eca30",
      "estado": "puntuado",
      "probabilidad": 0.511,
      "requiere_decision": true
    },
    {
      "id_prediccion": "ff235c72bcdc44c8",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "a133ff1a271b8772",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.457,
      "requiere_decision": true
    },
    {
      "id_prediccion": "3c79778463f24c69",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "4fe1f8ca6dc34dda",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.5206,
      "requiere_decision": true
    },
    {
      "id_prediccion": "fc54260649d64868",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "29105740c29658a8",
      "estado": "puntuado",
      "probabilidad": 0.4314,
      "requiere_decision": true
    },
    {
      "id_prediccion": "49ffc5ffac63494e",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "43e72c023dd60178",
      "estado": "puntuado",
      "probabilidad": 0.5678,
      "requiere_decision": true
    },
    {
      "id_prediccion": "6c224a6fb8dd4b64",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "684c7f9858d6fb7a",
      "estado": "puntuado",
      "probabilidad": 0.561,
      "requiere_decision": true
    },
    {
      "id_prediccion": "0116387f803248f6",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "11302ac2a9d21e9c",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.6186,
      "requiere_decision": true
    },
    {
      "id_prediccion": "7642a584bbb04243",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "368b3eb6b0bba2a1",
      "estado": "puntuado",
      "probabilidad": 0.4392,
      "requiere_decision": true
    },
    {
      "id_prediccion": "319bd8c7278e4c5a",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "6c165c2350d2ddf5",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.5663,
      "requiere_decision": true
    },
    {
      "id_prediccion": "f58d58bf912f4583",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "8a8e59646369e3e2",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4017,
      "requiere_decision": true
    },
    {
      "id_prediccion": "5e9111ce8da64239",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "91214eb394d89d71",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.5004,
      "requiere_decision": true
    },
    {
      "id_prediccion": "286d28c563b24740",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "ea596daefbe7b579",
      "estado": "puntuado",
      "probabilidad": 0.4541,
      "requiere_decision": true
    },
    {
      "id_prediccion": "86b6d0cf8d504660",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "f9116a7030a55e0f",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.6655,
      "requiere_decision": true
    },
    {
      "id_prediccion": "6d298d8d21f64227",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "3fa551daf72d7607",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4188,
      "requiere_decision": true
    },
    {
      "id_prediccion": "018f8f20724e4b70",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "eef36ee1def77167",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4325,
      "requiere_decision": true
    },
    {
      "id_prediccion": "388b3e11dc8b45d6",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "3cf2ed277f4f3065",
      "estado": "puntuado",
      "probabilidad": 0.4075,
      "requiere_decision": true
    },
    {
      "id_prediccion": "7debf8a9666049fc",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "429c06e3a7885902",
      "estado": "puntuado",
      "probabilidad": 0.5624,
      "requiere_decision": true
    },
    {
      "id_prediccion": "b22324a3d82f4be7",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "6780d56af1c67e2e",
      "estado": "puntuado",
      "probabilidad": 0.5292,
      "requiere_decision": true
    },
    {
      "id_prediccion": "07673480fb144bd7",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "ffeb9406ee29dcae",
      "estado": "puntuado",
      "probabilidad": 0.4369,
      "requiere_decision": true
    },
    {
      "id_prediccion": "426f0f403d3045a9",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "58ae3917511bdcac",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.6467,
      "requiere_decision": true
    },
    {
      "id_prediccion": "22f0c60541ff4bb6",
      "fecha_hora": "2026-12-03 14:48:55.919778-05:00",
      "id_seudonimo": "1746069f03e625ec",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.5136,
      "requiere_decision": true
    },
    {
      "id_prediccion": "5e3ea3f6b4314196",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "719c9eafca774fdf",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "69d6e0929ffd4b4f",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "fb1c5c479783a5e7",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "536f355a8a29405e",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "7ac8531baeb258d5",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "a7ddbe695eea4f03",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "13f7d65f8e43641a",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "ef111b46747c42f7",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "bea50b94a4c1710c",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "fcdc357f6da745ef",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "ba8dc04d64fb540e",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "86cce90f791642d9",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "2ad9f85ec41c2553",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "efd8b87f7a1e42c4",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "465f7feb545eca30",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "81d55382d6a9493e",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "a133ff1a271b8772",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "f78effcf7e8a45d4",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "4fe1f8ca6dc34dda",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "a54d315b40114af0",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "29105740c29658a8",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "b3e63940a51a4a46",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "43e72c023dd60178",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "d423df4e8c8b44cb",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "684c7f9858d6fb7a",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "0084b5d21b264f60",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "11302ac2a9d21e9c",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "3546074935c24ec4",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "b1c7d0b257488110",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "8a5bd3020cc64087",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "56bc04583695ed09",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "32521bc9839b42f5",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "8ab2685f02c194e3",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "774fb17ef28c40da",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "368b3eb6b0bba2a1",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "4f4e6d47b94e49f6",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "6c165c2350d2ddf5",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "d9c9ef1b75f447bb",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "8a8e59646369e3e2",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "bc11de0de0bb44c6",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "22b1c18304dfd665",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "4ffe240bb7724c76",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "d7ec88b64a8572b1",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "6a5f5d3caf904a72",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "9395f129e4e75c1a",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "fd94d5cd8bce405a",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "7177bfb2e36b4913",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "4b390a37ccfc41e7",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "91214eb394d89d71",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "47ddc22195e84d2e",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "ea596daefbe7b579",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "c83d574e86364c9d",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "46e18e097485e980",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "41c20d0dbfc34804",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "f9116a7030a55e0f",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "f45b243b522e42c2",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "3fa551daf72d7607",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "907b19d831c84538",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "aaf11c2dd33b4090",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "03efc6c642d84dee",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "132612246433ac2e",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "60dd16c884bd4bf8",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "25cf58c4c3b98a11",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "8a3a62abf5494916",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "eef36ee1def77167",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "29f5be68f7d5406d",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "3cf2ed277f4f3065",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "d556a480077341e2",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "429c06e3a7885902",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "3cc3d5b3a6b342c1",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "6780d56af1c67e2e",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "940ba05ba94045de",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "5da98b187455ee0a",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "a6636d71ec7047e8",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "ffeb9406ee29dcae",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "324f3057299a448a",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "815e53a56aae974b",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "d49c6ecee8c2402e",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "3787f45cd74b1f1a",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "ebd9678449594e4b",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "58ae3917511bdcac",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "8dbc8453a7384596",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "1746069f03e625ec",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "f62472e2efca4fab",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "ac61fded036ff0b2",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "acb50c342db14010",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "368f46a8067cb64c",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "0149249f056149af",
      "fecha_hora": "2026-12-03 14:48:55.961868-05:00",
      "id_seudonimo": "184d0d15d5f52c16",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "f06a5ec569314feb",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "bea50b94a4c1710c",
      "estado": "puntuado",
      "probabilidad": 0.4152,
      "requiere_decision": true
    },
    {
      "id_prediccion": "2132bdc303a84d98",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "ba8dc04d64fb540e",
      "estado": "puntuado",
      "probabilidad": 0.5208,
      "requiere_decision": true
    },
    {
      "id_prediccion": "86e8bac021f444be",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "2ad9f85ec41c2553",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4786,
      "requiere_decision": true
    },
    {
      "id_prediccion": "6ced5a5db2824b60",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "465f7feb545eca30",
      "estado": "puntuado",
      "probabilidad": 0.5392,
      "requiere_decision": true
    },
    {
      "id_prediccion": "75d115ff72474fe7",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "a133ff1a271b8772",
      "estado": "puntuado",
      "probabilidad": 0.5312,
      "requiere_decision": true
    },
    {
      "id_prediccion": "f668c4205126432b",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "4fe1f8ca6dc34dda",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.6008,
      "requiere_decision": true
    },
    {
      "id_prediccion": "955cb687c14b4e45",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "29105740c29658a8",
      "estado": "puntuado",
      "probabilidad": 0.4854,
      "requiere_decision": true
    },
    {
      "id_prediccion": "4faaf4c8628a49db",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "43e72c023dd60178",
      "estado": "puntuado",
      "probabilidad": 0.5914,
      "requiere_decision": true
    },
    {
      "id_prediccion": "802ed1c5e91a4e3e",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "684c7f9858d6fb7a",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.5983,
      "requiere_decision": true
    },
    {
      "id_prediccion": "301b79a8c17c48cb",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "11302ac2a9d21e9c",
      "estado": "puntuado",
      "probabilidad": 0.7143,
      "requiere_decision": true
    },
    {
      "id_prediccion": "63fe28b336df4e3d",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "368b3eb6b0bba2a1",
      "estado": "puntuado",
      "probabilidad": 0.4437,
      "requiere_decision": true
    },
    {
      "id_prediccion": "79fbcdef79d74358",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "6c165c2350d2ddf5",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.6402,
      "requiere_decision": true
    },
    {
      "id_prediccion": "fe2ec04186d64948",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "8a8e59646369e3e2",
      "estado": "puntuado",
      "probabilidad": 0.4041,
      "requiere_decision": true
    },
    {
      "id_prediccion": "1e78a7967cc04518",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "91214eb394d89d71",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.5662,
      "requiere_decision": true
    },
    {
      "id_prediccion": "2cc8aace7ae34486",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "ea596daefbe7b579",
      "estado": "puntuado",
      "probabilidad": 0.4612,
      "requiere_decision": true
    },
    {
      "id_prediccion": "0aef7b30890f4628",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "f9116a7030a55e0f",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.7509,
      "requiere_decision": true
    },
    {
      "id_prediccion": "6646f292dbb94fb2",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "3fa551daf72d7607",
      "estado": "puntuado",
      "probabilidad": 0.4319,
      "requiere_decision": true
    },
    {
      "id_prediccion": "50cf139d41ce445d",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "25cf58c4c3b98a11",
      "estado": "puntuado",
      "probabilidad": 0.4362,
      "requiere_decision": true
    },
    {
      "id_prediccion": "fef73c18a71541af",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "eef36ee1def77167",
      "estado": "puntuado",
      "probabilidad": 0.5119,
      "requiere_decision": true
    },
    {
      "id_prediccion": "edaee14491fb4c93",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "3cf2ed277f4f3065",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4411,
      "requiere_decision": true
    },
    {
      "id_prediccion": "948ea4191ea34127",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "429c06e3a7885902",
      "estado": "puntuado",
      "probabilidad": 0.5679,
      "requiere_decision": true
    },
    {
      "id_prediccion": "3f196a2d543641ac",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "6780d56af1c67e2e",
      "estado": "puntuado",
      "probabilidad": 0.5464,
      "requiere_decision": true
    },
    {
      "id_prediccion": "25dc58a8eb934de5",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "ffeb9406ee29dcae",
      "estado": "puntuado",
      "probabilidad": 0.452,
      "requiere_decision": true
    },
    {
      "id_prediccion": "7f38e3e403c642b9",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "3787f45cd74b1f1a",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4717,
      "requiere_decision": true
    },
    {
      "id_prediccion": "fbe300c998604b76",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "58ae3917511bdcac",
      "estado": "puntuado",
      "probabilidad": 0.7179,
      "requiere_decision": true
    },
    {
      "id_prediccion": "036c101b465e4907",
      "fecha_hora": "2026-12-03 14:48:55.971744-05:00",
      "id_seudonimo": "1746069f03e625ec",
      "estado": "puntuado",
      "probabilidad": 0.5733,
      "requiere_decision": true
    },
    {
      "id_prediccion": "789d7317e69d4113",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "bea50b94a4c1710c",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4227,
      "requiere_decision": true
    },
    {
      "id_prediccion": "458ff221d96943ba",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "ba8dc04d64fb540e",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.5131,
      "requiere_decision": true
    },
    {
      "id_prediccion": "39d3e12c10904316",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "2ad9f85ec41c2553",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4902,
      "requiere_decision": true
    },
    {
      "id_prediccion": "d742af7140ec4872",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "465f7feb545eca30",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.5469,
      "requiere_decision": true
    },
    {
      "id_prediccion": "f92ee2b891c945a7",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "a133ff1a271b8772",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.5157,
      "requiere_decision": true
    },
    {
      "id_prediccion": "f92c91749a434018",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "4fe1f8ca6dc34dda",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.605,
      "requiere_decision": true
    },
    {
      "id_prediccion": "2fb94daa4c9d4f30",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "29105740c29658a8",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4776,
      "requiere_decision": true
    },
    {
      "id_prediccion": "9a7166f2dd424f88",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "43e72c023dd60178",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.5988,
      "requiere_decision": true
    },
    {
      "id_prediccion": "f04533287bae4379",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "684c7f9858d6fb7a",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.575,
      "requiere_decision": true
    },
    {
      "id_prediccion": "c1b024b188e347df",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "11302ac2a9d21e9c",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.7143,
      "requiere_decision": true
    },
    {
      "id_prediccion": "9f1403d6eaa544b9",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "368b3eb6b0bba2a1",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.436,
      "requiere_decision": true
    },
    {
      "id_prediccion": "7ac02ec218fd4d57",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "6c165c2350d2ddf5",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.6275,
      "requiere_decision": true
    },
    {
      "id_prediccion": "378e59a5964d4c4f",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "8a8e59646369e3e2",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4041,
      "requiere_decision": true
    },
    {
      "id_prediccion": "4ac4fbb890d94a87",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "91214eb394d89d71",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.5416,
      "requiere_decision": true
    },
    {
      "id_prediccion": "3f566efb43a041bd",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "ea596daefbe7b579",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4536,
      "requiere_decision": true
    },
    {
      "id_prediccion": "3c797f7625cf43bd",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "f9116a7030a55e0f",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.7562,
      "requiere_decision": true
    },
    {
      "id_prediccion": "980cbb66c5a64159",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "3fa551daf72d7607",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4243,
      "requiere_decision": true
    },
    {
      "id_prediccion": "9654ae041eff4b96",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "132612246433ac2e",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.402,
      "requiere_decision": true
    },
    {
      "id_prediccion": "6e01c274a03f4053",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "25cf58c4c3b98a11",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4286,
      "requiere_decision": true
    },
    {
      "id_prediccion": "0cb3828485cc466c",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "eef36ee1def77167",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4964,
      "requiere_decision": true
    },
    {
      "id_prediccion": "2f8ae15ae8fb42cb",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "3cf2ed277f4f3065",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4686,
      "requiere_decision": true
    },
    {
      "id_prediccion": "4a496008d0e94fd8",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "429c06e3a7885902",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.5527,
      "requiere_decision": true
    },
    {
      "id_prediccion": "65d423404b23491a",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "6780d56af1c67e2e",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.5541,
      "requiere_decision": true
    },
    {
      "id_prediccion": "46a2168578ca4dae",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "ffeb9406ee29dcae",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4597,
      "requiere_decision": true
    },
    {
      "id_prediccion": "4d72547fe36a49da",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "3787f45cd74b1f1a",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4698,
      "requiere_decision": true
    },
    {
      "id_prediccion": "d480ca621c8b485f",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "58ae3917511bdcac",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.7116,
      "requiere_decision": true
    },
    {
      "id_prediccion": "df7fd6c4ba774d44",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "1746069f03e625ec",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.5581,
      "requiere_decision": true
    },
    {
      "id_prediccion": "edb77022c7a6464a",
      "fecha_hora": "2026-12-03 14:48:56.008307-05:00",
      "id_seudonimo": "184d0d15d5f52c16",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4016,
      "requiere_decision": true
    },
    {
      "id_prediccion": "5b047d20bb0e41ca",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "bea50b94a4c1710c",
      "estado": "puntuado",
      "probabilidad": 0.4152,
      "requiere_decision": true
    },
    {
      "id_prediccion": "8dfd1676d8914026",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "ba8dc04d64fb540e",
      "estado": "puntuado",
      "probabilidad": 0.5208,
      "requiere_decision": true
    },
    {
      "id_prediccion": "ee8da05acbcc4b48",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "2ad9f85ec41c2553",
      "estado": "puntuado",
      "probabilidad": 0.4824,
      "requiere_decision": true
    },
    {
      "id_prediccion": "703fbf4eb7bf4bf6",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "465f7feb545eca30",
      "estado": "puntuado",
      "probabilidad": 0.5392,
      "requiere_decision": true
    },
    {
      "id_prediccion": "e1b48102b2a64cf4",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "a133ff1a271b8772",
      "estado": "puntuado",
      "probabilidad": 0.5312,
      "requiere_decision": true
    },
    {
      "id_prediccion": "87a98474e1154e21",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "29105740c29658a8",
      "estado": "puntuado",
      "probabilidad": 0.4854,
      "requiere_decision": true
    },
    {
      "id_prediccion": "ecf077e76aa4495e",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "43e72c023dd60178",
      "estado": "puntuado",
      "probabilidad": 0.5914,
      "requiere_decision": true
    },
    {
      "id_prediccion": "0f5fcb21c62f406b",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "684c7f9858d6fb7a",
      "estado": "puntuado",
      "probabilidad": 0.5901,
      "requiere_decision": true
    },
    {
      "id_prediccion": "f0d82aed41e649b5",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "11302ac2a9d21e9c",
      "estado": "puntuado",
      "probabilidad": 0.7143,
      "requiere_decision": true
    },
    {
      "id_prediccion": "8ce024c7d552459b",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "368b3eb6b0bba2a1",
      "estado": "puntuado",
      "probabilidad": 0.4437,
      "requiere_decision": true
    },
    {
      "id_prediccion": "6fbec6a193844905",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "6c165c2350d2ddf5",
      "estado": "puntuado",
      "probabilidad": 0.6347,
      "requiere_decision": true
    },
    {
      "id_prediccion": "c3eb43de157c4e6a",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "8a8e59646369e3e2",
      "estado": "puntuado",
      "probabilidad": 0.4041,
      "requiere_decision": true
    },
    {
      "id_prediccion": "ace386abe3cc40e5",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "91214eb394d89d71",
      "estado": "puntuado",
      "probabilidad": 0.5569,
      "requiere_decision": true
    },
    {
      "id_prediccion": "76156d6a961146eb",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "ea596daefbe7b579",
      "estado": "puntuado",
      "probabilidad": 0.4612,
      "requiere_decision": true
    },
    {
      "id_prediccion": "045a5e47bee340df",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "f9116a7030a55e0f",
      "estado": "puntuado",
      "probabilidad": 0.7504,
      "requiere_decision": true
    },
    {
      "id_prediccion": "99aa89e63d894d40",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "3fa551daf72d7607",
      "estado": "puntuado",
      "probabilidad": 0.4319,
      "requiere_decision": true
    },
    {
      "id_prediccion": "233a7fb939ea44c6",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "25cf58c4c3b98a11",
      "estado": "puntuado",
      "probabilidad": 0.4362,
      "requiere_decision": true
    },
    {
      "id_prediccion": "81bced8a5d2b4301",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "eef36ee1def77167",
      "estado": "puntuado",
      "probabilidad": 0.5119,
      "requiere_decision": true
    },
    {
      "id_prediccion": "72642e7906ce4fed",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "3cf2ed277f4f3065",
      "estado": "puntuado",
      "probabilidad": 0.4686,
      "requiere_decision": true
    },
    {
      "id_prediccion": "e2c4e27023a74049",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "429c06e3a7885902",
      "estado": "puntuado",
      "probabilidad": 0.5679,
      "requiere_decision": true
    },
    {
      "id_prediccion": "36afdc1095eb4e91",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "6780d56af1c67e2e",
      "estado": "puntuado",
      "probabilidad": 0.5464,
      "requiere_decision": true
    },
    {
      "id_prediccion": "997f4715c1794d64",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "ffeb9406ee29dcae",
      "estado": "puntuado",
      "probabilidad": 0.452,
      "requiere_decision": true
    },
    {
      "id_prediccion": "845ae162e39547f6",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "3787f45cd74b1f1a",
      "estado": "puntuado",
      "probabilidad": 0.4698,
      "requiere_decision": true
    },
    {
      "id_prediccion": "264fe3795ee84768",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "58ae3917511bdcac",
      "estado": "puntuado",
      "probabilidad": 0.7179,
      "requiere_decision": true
    },
    {
      "id_prediccion": "14eb239613d542fc",
      "fecha_hora": "2026-12-03 14:48:56.028036-05:00",
      "id_seudonimo": "1746069f03e625ec",
      "estado": "puntuado",
      "probabilidad": 0.5733,
      "requiere_decision": true
    },
    {
      "id_prediccion": "c6a990fa639642d3",
      "fecha_hora": "2026-12-03 14:49:40.528090-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "puntuado",
      "probabilidad": 0.9088,
      "requiere_decision": true
    },
    {
      "id_prediccion": "ba4f05986a794124",
      "fecha_hora": "2026-12-03 14:49:40.597439-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "revision_manual",
      "probabilidad": null,
      "requiere_decision": true
    },
    {
      "id_prediccion": "461c02e018e24d7c",
      "fecha_hora": "2026-12-03 14:49:40.601779-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.9042,
      "requiere_decision": true
    },
    {
      "id_prediccion": "2a1b01bc6a9f40f9",
      "fecha_hora": "2026-12-03 14:49:40.658377-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.8834,
      "requiere_decision": true
    },
    {
      "id_prediccion": "a24264d8f2ef4510",
      "fecha_hora": "2026-12-03 14:49:40.690554-05:00",
      "id_seudonimo": "e6f874911ccccb65",
      "estado": "puntuado_con_alertas",
      "probabilidad": 0.4901,
      "requiere_decision": true
    },
    {
      "id_prediccion": "d64b7fc7dbc143da",
      "fecha_hora": "2026-12-03 14:49:40.721538-05:00",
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
      "lineas": 340,
      "integro": true,
      "ultima_huella": "bd07a6ab136334c33c789887e678489a694602711a78bc3dd554af4d940e5804"
    },
    {
      "archivo": "decisiones.jsonl",
      "lineas": 4,
      "integro": true,
      "ultima_huella": "c3577f5cdda4a0bc8ef995994a56f3f986bd4c56046754fd0f1ce628a45d5745"
    },
    {
      "archivo": "fallos.jsonl",
      "lineas": 36,
      "integro": true,
      "ultima_huella": "e60b28e3f7eff854abeca8775b85dc7909da9e116aaa91d26de1acbacb63ded9"
    },
    {
      "archivo": "accesos.jsonl",
      "lineas": 97,
      "integro": true,
      "ultima_huella": "ac34d78aae0a58be993551fcd417f39f30419fa6eb804306fd91642295466ddc"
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
