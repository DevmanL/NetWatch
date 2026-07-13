# NetWatch

**NetWatch** es una herramienta de monitoreo de red por línea de comandos (CLI) escrita en Python. Permite vigilar de forma continua uno o varios hosts (IPs o dominios), mostrar su disponibilidad en una tabla en vivo y registrar cambios de estado entre ciclos de comprobación.

Ideal para comprobar rápidamente si tu conexión, tu router, DNS o servicios externos siguen respondiendo, sin necesidad de instalar un stack de monitorización completo.

---

## Tabla de contenidos

- [Características](#características)
- [Requisitos](#requisitos)
- [Instalación](#instalación)
- [Inicio rápido](#inicio-rápido)
- [Comandos](#comandos)
- [Configuración (`config.yaml`)](#configuración-configyaml)
- [Interfaz de monitoreo](#interfaz-de-monitoreo)
- [Archivos generados en runtime](#archivos-generados-en-runtime)
- [Registro de eventos (logs)](#registro-de-eventos-logs)
- [Seguimiento de estado](#seguimiento-de-estado)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Arquitectura interna](#arquitectura-interna)
- [Desarrollo](#desarrollo)
- [Solución de problemas](#solución-de-problemas)
- [Limitaciones conocidas](#limitaciones-conocidas)
- [Licencia y autor](#licencia-y-autor)

---

## Características

- **CLI sencilla** con subcomandos: `init`, `add`, `list` y `monitor`.
- **Monitoreo periódico** mediante `ping` del sistema operativo.
- **Tabla en vivo** con [Rich](https://github.com/Textualize/rich): estado UP/DOWN, TTL, latencia y pérdida de paquetes.
- **Detección de cambios de estado** entre ciclos (UP → DOWN o DOWN → UP).
- **Panel de historial** con los últimos 8 cambios detectados en la sesión.
- **Resaltado visual** de filas que cambiaron de estado en el ciclo actual.
- **Persistencia de estado** en `logs/state.json` para comparar entre ejecuciones.
- **Registro en archivo** de eventos, pings y cambios de conectividad.
- **Configuración YAML** legible y editable manualmente.

---

## Requisitos

| Requisito | Detalle |
|-----------|---------|
| **Python** | 3.11 o superior |
| **Sistema operativo** | Linux (usa `ping -c 1`, sintaxis GNU/Linux) |
| **Comando `ping`** | Debe estar disponible en el `PATH` |
| **Dependencias Python** | `PyYAML`, `rich` (se instalan automáticamente) |

> NetWatch ejecuta `ping -c 1 <host>` por cada host en cada ciclo. En Windows o macOS la sintaxis de `ping` es distinta; la versión actual está pensada para entornos Linux.

---

## Instalación

### 1. Clonar el repositorio

```bash
git clone <url-del-repositorio>
cd NetWatch
```

### 2. Crear y activar un entorno virtual (recomendado)

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Instalar NetWatch en modo editable

```bash
pip install -e .
```

Esto registra el comando `netwatch` en tu entorno. Verifica la instalación:

```bash
netwatch --help
```

Salida esperada:

```
usage: netwatch [-h] {init,add,monitor,list} ...

Monitor de red simple

positional arguments:
  {init,add,monitor,list}
    init                Crea config.yaml, logs/ y state.json
    add                 Agrega un host a monitorear
    monitor             Inicia el monitoreo continuo
    list                Lista los hosts configurados

options:
  -h, --help            show this help message and exit
```

---

## Inicio rápido

Flujo típico desde cero:

```bash
# 1. Inicializar el proyecto en el directorio actual
netwatch init

# 2. Agregar hosts a monitorear
netwatch add 8.8.8.8
netwatch add google.com


# 3. Verificar la lista configurada
netwatch list

# 4. Iniciar el monitoreo continuo
netwatch monitor
```

Para detener el monitoreo, presiona **Ctrl+C**. La tabla final se conserva en pantalla y verás el mensaje `Netwatch detenido.`

---

## Comandos

### `netwatch init`

Crea la estructura inicial del proyecto en el **directorio actual**:

| Archivo / carpeta | Descripción |
|-------------------|-------------|
| `config.yaml` | Archivo de configuración principal |
| `logs/` | Carpeta para logs y estado persistente |
| `logs/state.json` | Estado previo de conectividad (vacío al inicio) |

**Comportamiento:**

- Si `config.yaml` **no existe**, lo crea con valores por defecto.
- Si `config.yaml` **ya existe**, **no lo sobrescribe** y muestra un aviso.

```bash
netwatch init
```

Ejemplo de salida (primera vez):

```
✓ Proyecto inicializado:
  - config.yaml
  - logs/
  - logs/state.json

Ahora agrega hosts con: netwatch add <host>
```

Ejemplo si ya existe configuración:

```
Ya existe un 'config.yaml' en este directorio. No se sobrescribió.
```

---

### `netwatch add <host>`

Agrega un host (IP o dominio) a la lista `network.hosts` en `config.yaml`.

```bash
netwatch add 1.1.1.1
netwatch add mi-servidor.local
```

**Validaciones:**

- Requiere que exista `config.yaml` (ejecuta `init` primero si falta).
- No duplica hosts ya presentes en la lista.

Ejemplo de salida:

```
✓ Host agregado: 1.1.1.1
Hosts actuales: ['8.8.8.8', '1.1.1.1']
```

---

### `netwatch list`

Muestra todos los hosts configurados en `config.yaml`.

```bash
netwatch list
```

Ejemplo de salida:

```
Hosts registrados:
8.8.8.8
1.1.1.1
google.com

```

---

### `netwatch monitor`

Inicia el bucle de monitoreo continuo. En cada ciclo:

1. Lee la configuración desde `config.yaml`.
2. Hace ping a cada host de la lista.
3. Parsea TTL, latencia y pérdida de paquetes.
4. Compara con el estado anterior (`logs/state.json`).
5. Actualiza la tabla en vivo y el panel de historial.
6. Espera el intervalo configurado (`network.interval`, por defecto 30 segundos).

```bash
netwatch monitor
```

**Detener:** `Ctrl+C`

Al detenerse:

- Se conserva la última tabla renderizada en pantalla.
- Aparece el mensaje `Netwatch detenido.`
- El estado final queda guardado en `logs/state.json`.

> **Nota:** Todos los comandos operan sobre el directorio desde el que los ejecutas. Asegúrate de estar en la carpeta que contiene tu `config.yaml`.

---

## Configuración (`config.yaml`)

El archivo se genera con `netwatch init`. Ejemplo completo:

```yaml
network:
  hosts: []
  interval: 30
  state_file: logs/state.json
logging:
  level: INFO
  file: logs/netwatch.log
```

Tras agregar hosts con `netwatch add`, puede verse así:

```yaml
network:
  hosts:
    - 8.8.8.8
    - 1.1.1.1
    - google.com
  interval: 30
  state_file: logs/state.json
logging:
  level: INFO
  file: logs/netwatch.log
```

### Referencia de opciones

#### Sección `network`

| Clave | Tipo | Default | Descripción |
|-------|------|---------|-------------|
| `hosts` | lista de strings | `[]` | IPs o dominios a monitorear |
| `interval` | entero (segundos) | `30` | Tiempo de espera entre ciclos de ping |
| `state_file` | string (ruta) | `logs/state.json` | Archivo JSON con el último estado conocido de cada host |

#### Sección `logging`

| Clave | Tipo | Default | Descripción |
|-------|------|---------|-------------|
| `level` | string | `INFO` | Nivel de log: `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `file` | string (ruta) | `logs/netwatch.log` | Archivo donde se escriben los registros |

### Edición manual

Puedes editar `config.yaml` directamente para:

- Agregar o quitar hosts en bloque.
- Cambiar el intervalo de monitoreo.
- Ajustar la ruta de logs o del archivo de estado.
- Subir el nivel a `DEBUG` para diagnóstico detallado.

Después de editar, no hace falta reinicializar: `netwatch monitor` leerá los cambios en el siguiente ciclo (o al reiniciar el comando).

---

## Interfaz de monitoreo

Durante `netwatch monitor` verás dos componentes:

### Tabla principal

| Columna | Descripción |
|---------|-------------|
| **Host** | IP o dominio monitoreado |
| **Estado** | `UP` (verde) si respondió al ping, `DOWN` (rojo) si no |
| **TTL** | Time To Live reportado por el ping |
| **Latencia (ms)** | Tiempo de respuesta en milisegundos |
| **Pérdida (%)** | Porcentaje de paquetes perdidos en la prueba |

Las filas con **cambio de estado en el ciclo actual** se resaltan con fondo amarillo.

### Panel de historial

Muestra hasta **8 eventos** de cambio de estado detectados durante la sesión activa de `monitor`, con formato:

```
14:32:01  google.com  UP → DOWN
14:33:31  google.com  DOWN → UP
```

Si no ha habido cambios aún:

```
Sin cambios de estado por ahora.
```

---

## Archivos generados en runtime

Estos archivos **no se versionan** en git (están en `.gitignore`):

```
.
├── config.yaml          # Configuración local del proyecto
└── logs/
    ├── netwatch.log     # Registro de eventos de la aplicación
    └── state.json       # Último estado UP/DOWN de cada host
```

| Archivo | Cuándo se crea | Para qué sirve |
|---------|----------------|----------------|
| `config.yaml` | `netwatch init` | Hosts, intervalo, rutas de logs |
| `logs/netwatch.log` | Primer `monitor` (o `init`) | Trazabilidad de pings, cambios y errores |
| `logs/state.json` | `netwatch init` | Persistir estado entre ejecuciones de `monitor` |

---

## Registro de eventos (logs)

Los logs se escriben en el archivo definido en `logging.file` (por defecto `logs/netwatch.log`).

**Formato de cada línea:**

```
2026-07-13 17:04:12,345 - INFO - Netwatch iniciado
2026-07-13 17:04:12,346 - INFO - Archivo de registro: logs/netwatch.log
2026-07-13 17:04:12,346 - INFO - Hosts a monitorear: ['8.8.8.8', '1.1.1.1']
2026-07-13 17:04:12,500 - WARNING - Cambio de estado: google.com pasó de UP a DOWN
```

**Qué se registra:**

- Inicio de NetWatch y hosts configurados.
- Resultado de cada ping (éxito o fallo).
- Cambios de estado detectados.
- Advertencias de parseo cuando el output de `ping` no coincide con el formato esperado.
- Detención manual con Ctrl+C.

Para más detalle, cambia `logging.level` a `DEBUG` en `config.yaml`.

---

## Seguimiento de estado

El módulo `StateTracker` mantiene en `logs/state.json` un mapa `{host: reachable}`:

```json
{
  "8.8.8.8": true,
  "google.com": true,
}
```

**Lógica de detección de cambios:**

1. En el **primer ciclo** de un host, se registra su estado inicial pero **no** se considera un "cambio" en el historial visual.
2. En ciclos posteriores, si `reachable` difiere del valor guardado, se genera un evento de cambio.
3. El estado se guarda en disco al final de cada ciclo.

Esto permite que, si reinicias `netwatch monitor`, la comparación continúe desde el último estado conocido y no desde cero.

---

## Estructura del proyecto

```
NetWatch/
├── .gitignore
├── README.md
├── pyproject.toml          # Metadatos, dependencias y entry point
├── config.yaml             # (local, no versionado) configuración del usuario
├── logs/                   # (local, no versionado) logs y estado
├── tests/                  # Carpeta reservada para pruebas
└── src/
    └── Netwatch/
        ├── __init__.py
        ├── cli.py              # Punto de entrada CLI (comandos init/add/list/monitor)
        ├── main.py               # Script legacy de monitoreo (no usado por el entry point)
        ├── core/
        │   ├── config.py         # Carga de config.yaml
        │   ├── log_config.py     # Configuración del logger en archivo
        │   └── exceptions.py     # Excepciones personalizadas (reservado)
        └── network/
            ├── monitor.py        # Orquestador: ping → parse → state
            ├── ping.py           # Ejecución de ping del sistema
            ├── parser.py         # Extracción de TTL, latencia y pérdida
            ├── state_tracker.py  # Persistencia y detección de cambios
            └── result.py         # Modelo de resultado (reservado)
```

---

## Arquitectura interna

Flujo de un ciclo de `netwatch monitor`:

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐     ┌───────────────┐
│  cli.py     │────▶│ NetworkMonitor│────▶│ PingNetwork │────▶│ ping -c 1     │
│  cmd_monitor│     │ check_connect.│     │  (por host) │     │  (subprocess) │
└─────────────┘     └──────┬───────┘     └─────────────┘     └───────────────┘
                           │
                           ▼
                    ┌──────────────┐     ┌───────────────┐     ┌──────────────┐
                    │ Parse_result │────▶│ StateTracker  │────▶│ state.json   │
                    │  (regex)     │     │  .update()    │     │  (persist.)  │
                    └──────────────┘     └───────────────┘     └──────────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │ Rich Live UI │
                    │ tabla + panel│
                    └──────────────┘
```

### Módulos clave

| Módulo | Responsabilidad |
|--------|-----------------|
| `cli.py` | Argumentos, subcomandos, interfaz Rich en vivo |
| `core/config.py` | Lee y expone opciones de `config.yaml` |
| `core/log_config.py` | Crea carpeta de logs si falta y configura `logging` |
| `network/ping.py` | Ejecuta `ping -c 1 <host>` vía `subprocess` |
| `network/parser.py` | Extrae TTL, latencia y pérdida con expresiones regulares (soporta salida en inglés y español) |
| `network/state_tracker.py` | Compara estados y persiste en JSON |
| `network/monitor.py` | Coordina ping, parseo y seguimiento de estado |

### Parseo del output de ping

`parser.py` reconoce patrones como:

- TTL: `ttl=118`, `ttl: 118`
- Latencia: `time=17.1 ms`, `tiempo=17.1 ms`
- Pérdida: `0% packet loss`, `0% pérdida`

Si un host responde pero el formato no coincide, igualmente se marca como `UP`, pero los campos no parseados aparecen como `-` en la tabla.

---

## Desarrollo

### Instalar en modo editable

```bash
pip install -e .
```

### Ejecutar sin instalar el entry point

```bash
python -m Netwatch.cli monitor
```

### Dependencias directas

Definidas en `pyproject.toml`:

- **PyYAML** — lectura y escritura de `config.yaml`
- **rich** — tablas, paneles e interfaz en vivo en terminal

### Qué se versiona en git

| Versionado | Ignorado (`.gitignore`) |
|------------|-------------------------|
| Código fuente (`src/`) | `.venv/` |
| `pyproject.toml` | `__pycache__/`, `*.egg-info/` |
| `.gitignore` | `config.yaml` |
| `README.md` | `logs/` |

---

## Solución de problemas

### `No existe config.yaml. Corre primero: netwatch init`

Estás en un directorio sin configuración. Ejecuta `netwatch init` en la carpeta donde quieras trabajar.

### `No existen hosts en config.yaml`

La configuración existe pero la lista `network.hosts` está vacía. Usa `netwatch add <host>`.

### La tabla muestra `-` en TTL o latencia

El ping respondió, pero el formato de salida no coincidió con los patrones esperados. Revisa `logs/netwatch.log` con nivel `DEBUG` o ejecuta manualmente:

```bash
ping -c 1 <host>
```

### Un host siempre aparece como DOWN

- Verifica conectividad manual: `ping -c 3 <host>`
- Comprueba resolución DNS si es un dominio.
- Algunos hosts bloquean ICMP; en ese caso NetWatch lo reportará como no alcanzable aunque el servicio web funcione.

### Permisos en `logs/`

Si NetWatch no puede escribir en `logs/`, revisa permisos del directorio o cambia las rutas en `config.yaml`.

### El comando `netwatch` no se encuentra

Activa el entorno virtual donde instalaste el paquete:

```bash
source .venv/bin/activate
pip install -e .
```

---

## Limitaciones conocidas

- **Solo Linux** en la versión actual (sintaxis `ping -c 1`).
- **Un ping por host por ciclo** — no hace estadísticas de múltiples paquetes en un solo ciclo (aunque parsea el `% packet loss` del output).
- **Sin subcomando `remove`** — para quitar un host, edítalo manualmente en `config.yaml`.
- **Sin notificaciones externas** — cambios visibles en terminal, logs y panel de historial; no envía email, Slack, etc.
- **`main.py` es legacy** — el entry point oficial es `Netwatch.cli:main` definido en `pyproject.toml`.

---

## Licencia y autor

- **Proyecto:** NetWatch v0.1.0
- **Autor:** DevmanL

---

## Resumen de comandos

| Comando | Descripción |
|---------|-------------|
| `netwatch init` | Crea `config.yaml`, `logs/` y `state.json` |
| `netwatch add <host>` | Agrega un host a la lista de monitoreo |
| `netwatch list` | Lista los hosts configurados |
| `netwatch monitor` | Inicia monitoreo continuo (Ctrl+C para detener) |
| `netwatch --help` | Muestra ayuda general |
| `netwatch <comando> --help` | Ayuda de un subcomando específico |
