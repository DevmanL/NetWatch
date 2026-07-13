import time
import logging
from collections import deque
from datetime import datetime

from core.config import Config
from core.log_config import Logger
from network.monitor import NetworkMonitor

from rich.table import Table
from rich.live import Live
from rich.console import Console, Group   # Group: combina varios renderizables en uno solo
from rich.panel import Panel               # Panel: caja con borde y título, ideal para el historial

logger_module = logging.getLogger(__name__)
console = Console()

cfg = Config()
logger = Logger(cfg)
monitor = NetworkMonitor(cfg, logger)

# deque con maxlen: una lista que descarta automáticamente los elementos más
# viejos cuando se llena. Así el panel de historial no crece infinitamente.
historial_cambios = deque(maxlen=8)


def build_table(resultados: dict, cambios: list) -> Table:
    """Construye la tabla principal de estado, igual que antes."""
    tabla = Table(title="NetWatch - Estado de la red", expand=True)

    tabla.add_column("Host", style="cyan", no_wrap=True)
    tabla.add_column("Estado", justify="center")
    tabla.add_column("TTL", justify="right")
    tabla.add_column("Latencia (ms)", justify="right")
    tabla.add_column("Pérdida (%)", justify="right")

    for host, data in resultados.items():
        reachable = data["reachable"]
        estado = "[bold green]UP[/bold green]" if reachable else "[bold red]DOWN[/bold red]"

        hubo_cambio = any(c["host"] == host for c in cambios)
        estilo_fila = "on yellow" if hubo_cambio else None

        tabla.add_row(
            host,
            estado,
            str(data["ttl"]) if data["ttl"] is not None else "-",
            str(data["latency"]) if data["latency"] is not None else "-",
            str(data["packet_loss"]) if data["packet_loss"] is not None else "-",
            style=estilo_fila,
        )

    return tabla


def build_history_panel() -> Panel:
    """
    Construye un panel con los últimos cambios de estado registrados.
    Si no hay cambios todavía, muestra un mensaje neutro en vez de dejarlo vacío.
    """
    if not historial_cambios:
        contenido = "[dim]Sin cambios de estado por ahora.[/dim]"
    else:
        lineas = []
        for evento in historial_cambios:
            color = "red" if evento["current"] == "DOWN" else "green"
            lineas.append(
                f"[dim]{evento['timestamp']}[/dim]  "
                f"[bold]{evento['host']}[/bold]  "
                f"{evento['previous']} → [{color}]{evento['current']}[/{color}]"
            )
        contenido = "\n".join(lineas)

    return Panel(contenido, title="Historial de cambios", border_style="yellow")


def build_view(resultados: dict, cambios: list) -> Group:
    """
    Combina la tabla principal y el panel de historial en un solo
    renderizable. Live actualiza este Group completo en cada ciclo,
    así ambos elementos se mantienen sincronizados en la misma vista.
    """
    tabla = build_table(resultados, cambios)
    panel = build_history_panel()
    return Group(tabla, panel)


ultima_vista = None

try:
    with Live(
        console=console,
        refresh_per_second=4,
        screen=False,
        transient=True,
    ) as live:
        while True:
            resultados, cambios = monitor.check_connectivity()

            # Si hubo cambios, los agregamos al historial con su hora,
            # antes de construir la vista, para que aparezcan ya en este ciclo.
            for c in cambios:
                historial_cambios.append({
                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                    "host": c["host"],
                    "previous": c["previous"],
                    "current": c["current"],
                })

            ultima_vista = build_view(resultados, cambios)
            live.update(ultima_vista)

            time.sleep(cfg.interval)

except KeyboardInterrupt:
    logger_module.info("Netwatch detenido manualmente (Ctrl+C)")
    if ultima_vista is not None:
        console.print(ultima_vista)
    console.print("[bold red]Netwatch detenido.[/bold red]")