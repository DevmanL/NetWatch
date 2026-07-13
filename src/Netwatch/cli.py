import argparse
import json
import os
import time
import logging
from collections import deque
from datetime import datetime

import yaml
from rich.table import Table
from rich.live import Live
from rich.console import Console, Group
from rich.panel import Panel

# Imports relativos: cli.py vive dentro del paquete Netwatch, junto a core/ y network/
from .core.config import Config
from .core.log_config import Logger
from .network.monitor import NetworkMonitor

console = Console()
logger_module = logging.getLogger(__name__)

# Plantilla usada por "netwatch init". El orden de las claves aquí
# es el orden en que se escribirán en el YAML (sort_keys=False al guardar).
DEFAULT_CONFIG = {
    "network": {
        "hosts": [],
        "interval": 30,
        "state_file": "logs/state.json",
    },
    "logging": {
        "level": "INFO",
        "file": "logs/netwatch.log",
    },
}


# ---------------------------------------------------------------------------
# netwatch init
# ---------------------------------------------------------------------------
def cmd_init(args):
    """Crea config.yaml, la carpeta logs/ y un state.json vacío."""

    if os.path.exists("config.yaml"):
        console.print("[yellow]Ya existe un 'config.yaml' en este directorio. No se sobrescribió.[/yellow]")
        return

    # dump: sort_keys=False respeta el orden que definimos arriba (network primero).
    # allow_unicode=True evita que acentos se escapen como \uXXXX.
    with open("config.yaml", "w") as f:
        yaml.dump(DEFAULT_CONFIG, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

    os.makedirs("logs", exist_ok=True)

    state_path = DEFAULT_CONFIG["network"]["state_file"]
    if not os.path.exists(state_path):
        with open(state_path, "w") as f:
            json.dump({}, f)

    console.print("[bold green]✓[/bold green] Proyecto inicializado:")
    console.print("  - config.yaml")
    console.print("  - logs/")
    console.print(f"  - {state_path}")
    console.print("\nAhora agrega hosts con: [cyan]netwatch add <host>[/cyan]")


# ---------------------------------------------------------------------------
# netwatch add <host>
# ---------------------------------------------------------------------------
def cmd_add(args):
    """Agrega un host a la lista network.hosts en config.yaml."""

    if not os.path.exists("config.yaml"):
        console.print("[red]No existe config.yaml. Corre primero: netwatch init[/red]")
        return

    with open("config.yaml", "r") as f:
        data = yaml.safe_load(f)

    hosts = data.setdefault("network", {}).setdefault("hosts", [])

    if args.host in hosts:
        console.print(f"[yellow]'{args.host}' ya está en la lista de hosts.[/yellow]")
        return

    hosts.append(args.host)

    with open("config.yaml", "w") as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

    console.print(f"[bold green]✓[/bold green] Host agregado: [cyan]{args.host}[/cyan]")
    console.print(f"Hosts actuales: {hosts}")

# ---------------------------------------------------------------------------
# netwatch list
# ---------------------------------------------------------------------------

def cmd_list(args):
    '''Lista los hosts que se encuentran en config.yaml'''
    if not os.path.exists("config.yaml"):
        console.print("[red]No existe config.yaml. Corre primero: netwatch init[/red]")
        return

    with open("config.yaml", "r") as f:
        data = yaml.safe_load(f)

    hosts = data.setdefault("network", {}).setdefault("hosts", [])

    if not hosts:
        console.print("[red]No existen hosts en config.yaml. Corre primero: netwatch add <host>[/red]")
        return

    console.print("[bold]Hosts registrados:[/bold]")
    for host in hosts:
        console.print(f"[green]{host}[/green]")




# ---------------------------------------------------------------------------
# netwatch monitor
# ---------------------------------------------------------------------------
historial_cambios = deque(maxlen=8)


def build_table(resultados, cambios):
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


def build_history_panel():
    if not historial_cambios:
        contenido = "[dim]Sin cambios de estado por ahora.[/dim]"
    else:
        lineas = []
        for evento in historial_cambios:
            color = "red" if evento["current"] == "DOWN" else "green"
            lineas.append(
                f"[dim]{evento['timestamp']}[/dim]  [bold]{evento['host']}[/bold]  "
                f"{evento['previous']} → [{color}]{evento['current']}[/{color}]"
            )
        contenido = "\n".join(lineas)
    return Panel(contenido, title="Historial de cambios", border_style="yellow")


def build_view(resultados, cambios):
    return Group(build_table(resultados, cambios), build_history_panel())


def cmd_monitor(args):
    """Corre el loop continuo de monitoreo con la interfaz de Rich."""

    cfg = Config()
    logger = Logger(cfg)
    monitor = NetworkMonitor(cfg, logger)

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


# ---------------------------------------------------------------------------
# Punto de entrada: define los subcomandos y despacha a la función correcta
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(prog="netwatch", description="Monitor de red simple")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_init = subparsers.add_parser("init", help="Crea config.yaml, logs/ y state.json")
    p_init.set_defaults(func=cmd_init)

    p_add = subparsers.add_parser("add", help="Agrega un host a monitorear")
    p_add.add_argument("host", help="IP o dominio, ej: google.com")
    p_add.set_defaults(func=cmd_add)

    p_monitor = subparsers.add_parser("monitor", help="Inicia el monitoreo continuo")
    p_monitor.set_defaults(func=cmd_monitor)

    p_list = subparsers.add_parser("list", help="Lista los hosts configurados")
    p_list.set_defaults(func=cmd_list)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()