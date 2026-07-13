import logging
from .ping import PingNetwork
from .parser import Parse_result
from .state_tracker import StateTracker

logger = logging.getLogger(__name__)

class NetworkMonitor:

    def __init__(self, cfg, logger):
        self.cfg = cfg
        self.logger = logger
        self.tracker = StateTracker(cfg.state_file)
    def check_connectivity(self):
    
        logger.info("NetworkMonitor initialized")
        results = {}
        for host in self.cfg.network_host:
            success, output = PingNetwork(host).ping()
            results[host] = Parse_result(success, output,host)
        logger.info("NetworkMonitor finished: %s", results)

        changes = self.tracker.update(results)
        if changes: 
            logger.warning("Se detectaron %d cambio(s) de estado", len(changes))

        return results, changes

    
