# Syslog and SNMP traps

The DashyNMS Server image doesn't include a syslog receiver or an SNMP trap receiver (`snmptrapd`), and the Compose templates don't open ports 514 or 162. Polling, discovery, alerting and the web UI all work without them.

If you add your own receiver that hands messages to LibreNMS, keep one thing in mind: LibreNMS matches syslog messages and traps to devices by their source IP address. Docker's port publishing can replace that address with the Docker host's own, especially for UDP and when the userland proxy is in use, so every message would appear to come from one place. To keep the devices' own addresses:

- run the receiver with host networking (`network_mode: host`), or directly on the host, rather than through a published port, and
- check a test message in LibreNMS shows the sending device, not the Docker host, before you rely on it.
