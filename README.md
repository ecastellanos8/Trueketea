# Trueketea — Plataforma Comunitaria de Trueque y Banco de Tiempo (CLI)

**Trueketea** es una aplicación comunitaria de intercambio de talentos y banco de tiempo desarrollada íntegramente en **Python 3.11+**, operada por **terminal (CLI)** mediante **contratos JSON idempotentes** y **persistencia local cifrada** (`datos/*.json.enc`) con verificación de integridad SHA-256.

---

## Arquitectura del Proyecto (DAS v1.5)

El repositorio sigue una arquitectura en cuatro capas desacopladas:

```text
trueketea/
├── .github/workflows/ci.yml      # Pruebas automáticas en cada Push / Pull Request
├── docs/                         # Documentación arquitectónica y contratos JSON
├── cli/                          # Capa de Presentación (Frontend en Terminal)
├── controlador/                  # Capa de Controlador, sesión y validación JSON
├── dominio/                      # Capa de Dominio puro (Decimal, Avales, Banco de Tiempo)
├── persistencia/                 # Repositorio local JSON cifrado (Fernet + SHA-256)
├── datos/                        # Archivos locales *.json.enc (ignorados por Git)
├── tests/                        # Pruebas unitarias y de integración CLI-JSON
├── main.py                       # Punto de entrada de la aplicación
└── requirements.txt              # Dependencias del proyecto
```

---

## Requisitos Previos

* **Python 3.11** o superior.
* **Git** instalado en el equipo.

---

## Instalación y Puesta en Marcha

1. **Clonar el repositorio:**
   ```bash
   git clone <URL_DE_TU_REPOSITORIO>
   cd trueketea
   ```

2. **Crear y activar el entorno virtual:**
   * **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     ```
   * **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Ejecutar la aplicación en terminal:**
   ```bash
   python main.py
   ```

5. **Ejecutar las pruebas automáticas:**
   ```bash
   pytest -v
   ```

---

## Flujo de Trabajo en GitHub (Grupo 1)

* `main`: rama protegida con versiones estables entregables. **No hacer push directo.**
* `develop`: rama de integración del sprint activo.
* `feature/HU-XX-descripcion`: ramas cortas creadas desde `develop` para cada Historia de Usuario:
  * `feature/HU-01-alta-aval`
  * `feature/HU-02-catalogo`
  * `feature/HU-03-reserva-atomica`
  * `feature/HU-04-cierre-idempotente`

### Reglas de equipo
* Todos los montos de horas/créditos deben usar `decimal.Decimal` (nunca `float`).
* Toda operación de escritura exige una `claveOp` única para garantizar idempotencia.
* Nunca subir archivos `.key`, `.env` ni `datos/*.json.enc` al repositorio.
