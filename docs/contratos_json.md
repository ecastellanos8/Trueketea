# Contratos JSON — Comunicación Terminal CLI ↔ Controlador

Toda cifra financiera o de horas se serializa como cadena decimal exacta (ej. `"2.50"`) y se procesa con `decimal.Decimal`.

## Petición Estándar

```json
{
  "accion": "cerrar_transaccion",
  "claveOp": "op-20261226-tx042-usr007",
  "sesion": {
    "idMiembro": "USR-007",
    "rol": "MIEMBRO"
  },
  "payload": {
    "idTransaccion": "TX-042",
    "puntaje": 5,
    "comentario": "Servicio puntual y excelente trato comunitario."
  }
}
```

## Respuesta Exitosa

```json
{
  "ok": true,
  "codigo": "OK_TRANSACCION_COMPLETADA",
  "claveOp": "op-20261226-tx042-usr007",
  "datos": {
    "idTransaccion": "TX-042",
    "estado": "COMPLETADA",
    "montoLiquidado": "2.50",
    "nuevoSaldoDisponible": "12.50"
  },
  "error": null
}
```

## Respuesta de Error Controlado

```json
{
  "ok": false,
  "codigo": "ERR_ESTADO_INVALIDO",
  "claveOp": "op-20261226-tx042-usr007",
  "datos": null,
  "error": {
    "mensaje": "Solo se pueden cerrar transacciones en estado EN_CURSO o CONFIRMADA_PARCIAL.",
    "detalle": "Estado actual registrado: PENDIENTE"
  }
}
```
