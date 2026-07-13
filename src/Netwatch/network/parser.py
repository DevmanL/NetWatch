import re
import logging

logger = logging.getLogger(__name__)

def Parse_result(success, output, host):

    result = {
        "host" : host,
        "reachable" : success, 
        "ttl" : None,
        "latency" : None,
        "packet_loss" : None,
        "raw_output" : output
    }        
    #busca "ttl = 118" o "ttl: 118"
    ttl_match = re.search(r"ttl\s*[:=]\s*(\d+)", output, re.IGNORECASE)
    if ttl_match:
        result["ttl"] = int(ttl_match.group(1))

    # Busca "time=17.1 ms" o "tiempo=17.1 ms"
    latency_match = re.search(r"(?:time|tiempo)\s*[:=]\s*(\d+\.?\d*)\s*ms", output, re.IGNORECASE)
    if latency_match:
        result["latency"] = float(latency_match.group(1))

    # Busca "0% packet loss" o "0% pérdida de paquetes"
    loss_match = re.search(r"([\d.]+)%\s*(?:packet loss|pérdida)", output, re.IGNORECASE)
    if loss_match:
        result["packet_loss"] = float(loss_match.group(1))
    
    if not success:
        logger.warning("Host %s no alcanzable", host)
    elif result["ttl"] is None or result["latency"] is None: 
        logger.warning("Host %s alcanzable pero no se pudo  parsear todo el output: %s", host, output)
    else:
        logger.debug("Parseado host %s: %s", host, result)
    return result