import os
import logging
import os.path as path

class  Logger():

    def __init__(self,cfg):
        self.cfg = cfg

        log_dir = path.dirname(self.cfg.logging_file)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)

        logging.basicConfig(
            level=self.cfg.logging_level,
            filename=self.cfg.logging_file,
            format="%(asctime)s - %(levelname)s - %(message)s",
        )
        log = logging.getLogger(__name__)
        log.info("Netwatch iniciado")
        log.info("Archivo de registro: %s", self.cfg.logging_file)
        log.info("Hosts a monitorear: %s", self.cfg.network_host)
    
        
    
#logger()