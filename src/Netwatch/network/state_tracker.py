import json
import logging
import os


logger = logging.getLogger(__name__)

class StateTracker: 

    def __init__(self, state_file):
        self.state_file = state_file
        self.previous_state = self._load()

    def _load(self):
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, "r") as f:
                    return json.load(f)
            except (json.JSONDecodeError, OSError) as e:
                logger.warning("No se pudo leer el estado previo (%s), se empieza de cero.", e)
                return {}
        return {}
    
    def _save(self):
        try:
            os.makedirs(os.path.dirname(self.state_file),exist_ok=True)
            with open(self.state_file, "w") as f: 
                json.dump(self.previous_state, f, indent=2)
        except OSError as e:
            logger.error("No se pudo guardar el estado: %s", e)

    def update(self, results):
        """
        results: dict {host: {"reachable": bool, ...}}
        Devuelve una lista de cambios detectados en este ciclo.
        """
        changes = []
        for host, data in results.items():
            reachable = data["reachable"]
            prev = self.previous_state.get(host)

            if prev is None:
                logger.info("Host %s visto por ultima vez: %s", host, "UP" if reachable else "DOWN")
            elif prev != reachable:
                nuevo_estado = "UP" if reachable else "DOWN"
                anterior_estado = "UP" if prev else "DOWN"
                logger.warning(
                    "Cambio de estado: %s pasó de %s a %s", host, anterior_estado, nuevo_estado
                )
                changes.append({
                    "host": host,
                    "previous": anterior_estado,
                    "current": nuevo_estado,
                })

            self.previous_state[host] = reachable

        self._save()
        return changes