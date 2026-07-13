import subprocess as sp
import logging

logger = logging.getLogger(__name__)


class PingNetwork:
    def __init__(self, host):
        self.host = host

    def ping(self):
        try:
            output = sp.check_output(
                ["ping", "-c", "1", self.host],
                stderr=sp.STDOUT,
                universal_newlines=True,
            )
            logger.info("Ping exitoso a %s", self.host)
            return True, output
        except sp.CalledProcessError as e:
            logger.warning("Ping fallido a %s: %s", self.host, e.output.strip())
            return False, e.output