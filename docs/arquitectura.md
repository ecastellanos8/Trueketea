# Arquitectura de Software — Trueketea (Resumen DaC)

Este archivo acompaña al Documento de Arquitectura de Software (`Trueketea_DAS_v1.5_Final_Grupo1.docx`) en formato Markdown con diagramas Mermaid renderizables directamente en GitHub.

## Capas del Sistema

```mermaid
flowchart TD
    A[Miembro / Administrador] -->|Terminal CLI| B[cli/interfaz_cli.py]
    B -->|Sobres JSON + claveOp| C[controlador/controlador_trueketea.py]
    C -->|Valida esquemas| D[controlador/validador_json.py]
    C -->|Reglas de negocio| E[dominio/* - Núcleo Python Decimal]
    E -->|Lectura / Escritura atómica| F[persistencia/repositorio_json.py]
    F -->|Fernet + SHA-256| G[(datos/*.json.enc)]
```

## Máquina de Estados de Transaccion

```mermaid
stateDiagram-v2
    [*] --> PENDIENTE
    PENDIENTE --> ACORDADA : crearReserva()
    ACORDADA --> EN_CURSO : iniciarServicio()
    ACORDADA --> CANCELADA : cancelar
    EN_CURSO --> CONFIRMADA_PARCIAL : 1ra confirmación
    EN_CURSO --> EN_DISPUTA : reportar
    CONFIRMADA_PARCIAL --> COMPLETADA : 2da confirmación + liquidar
    CONFIRMADA_PARCIAL --> EN_DISPUTA : disputa
    EN_DISPUTA --> COMPLETADA : resolución admin
    COMPLETADA --> [*]
    CANCELADA --> [*]
```

## Contratos de Firmas Oficiales

* `ParametrosComunidad.getSaldoInicial() -> Decimal`
* `Billetera.registrarMovimiento(billeteraId: str, monto: Decimal, tipo: TipoMovimiento, referenciaId: str, claveOp: str) -> Movimiento`
* `Reserva.liberarReserva(reservaId: str, motivo: str, claveOp: str) -> bool`
