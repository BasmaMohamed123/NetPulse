
import ipaddress
from icmplib import ping


def check_device(ip_address: str) -> dict:
    try:
        ipaddress.ip_address(ip_address)

        host = ping(
            ip_address,
            count=2,
            interval=0.2,
            timeout=2,
            privileged=False,
        )

        return {
            "ip_address": ip_address,
            "status": "Online" if host.is_alive else "Offline",
            "latency": round(host.avg_rtt, 2) if host.is_alive else None,
            "packet_loss": round(host.packet_loss, 2),
        }

    except ValueError:
        return {
            "ip_address": ip_address,
            "status": "Unknown",
            "latency": None,
            "packet_loss": None,
        }

    except Exception as error:
        return {
            "ip_address": ip_address,
            "status": "Unknown",
            "latency": None,
            "packet_loss": None,
            "error": str(error),
        }
